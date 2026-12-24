"""Retrieval stage handlers."""

from __future__ import annotations

import argparse
import json
import time
from datetime import datetime, timezone
from pathlib import Path

from ..artifacts import RunArtifact, save_artifact
from ..data import (
    dataset_fingerprints,
)
from ..metrics import evaluate
from ..observability import attach_execution_log, log_event
from ..query_formula import (
    OpenAIQueryReformulator,
    load_reformulations,
    reformulate_query_batches,
)
from ..retrieval import (
    compatible_doc_mapping,
    load_vector_store,
    retrieve,
    validate_bm25_index,
)
from .common import _output_dir, _save_json, _save_ranks


def _rag(args: argparse.Namespace) -> None:
    output = _output_dir(args.output_dir, force=args.force)
    attach_execution_log(output)
    log_event(
        "rag.index_validation.started", index_dir=args.index_dir,
        secondary_index_dir=args.secondary_index_dir, method=args.method,
    )
    store = load_vector_store(args.index_dir)
    secondary_store = load_vector_store(args.secondary_index_dir) if args.secondary_index_dir else None
    additional_stores = [load_vector_store(path) for path in (args.dense_index_dir or [])]
    if secondary_store is not None and additional_stores:
        raise ValueError("--secondary-index-dir conflicts with --dense-index-dir")
    if args.beta is not None and (additional_stores or args.dense_weight is not None):
        raise ValueError("legacy --beta conflicts with the new dense index/weight options")
    all_stores = [store, *(additional_stores or ([secondary_store] if secondary_store else []))]
    if args.method.startswith("multi-"):
        if len(all_stores) < 2:
            raise ValueError("multi-vector retrieval requires --secondary-index-dir or --dense-index-dir")
        for other in all_stores[1:]:
            compatible_doc_mapping(store, other)
    elif len(all_stores) != 1:
        raise ValueError("additional vector indexes are only valid for multi-vector methods")
    log_event(
        "rag.index_validation.succeeded",
        num_queries=len(store.dataset.questions), num_documents=len(store.dataset.contexts),
        primary_dimension=store.metadata.get("dimension"),
        dense_dimensions=[branch.metadata.get("dimension") for branch in all_stores],
    )
    bm25_prevalidated = False
    if args.method in {"bm25", "hybrid", "multi-hybrid"} and args.bm25_backend == "elasticsearch":
        configuration = dict(store.metadata.get("elasticsearch") or {})
        url = args.elasticsearch_url or configuration.get("url")
        index_name = configuration.get("index_name")
        if not url or not index_name:
            raise ValueError("this vector store has no Elasticsearch BM25 index; rebuild it with viet-rag index")
        if configuration.get("k1") is not None:
            log_event("rag.bm25_validation.started", index_name=index_name, url=url)
            validate_bm25_index(
                store.dataset, url=str(url), index_name=str(index_name), k1=args.bm25_k1, b=args.bm25_b,
                api_key_env=args.elasticsearch_api_key_env, env_file=args.env_file,
            )
            bm25_prevalidated = True
            log_event("rag.bm25_validation.succeeded", index_name=index_name)
    questions = store.dataset.questions
    dense_questions = None
    reformulations = None
    requested_mode = args.query_mode or (
        "reformulated" if args.reformulated_queries_file or args.reformulate_model else "original"
    )
    if requested_mode == "bilingual":
        requested_mode = "reformulated"
    if requested_mode == "original" and (args.reformulated_queries_file or args.reformulate_model):
        raise ValueError("original query mode cannot use query reformulation options")
    if requested_mode == "reformulated" and not (args.reformulated_queries_file or args.reformulate_model):
        raise ValueError(
            "reformulated query mode requires --reformulated-queries-file or --reformulate-model"
        )
    identity = dataset_fingerprints(store.dataset)
    reformulation_usage = {"current": {}, "reused": {}}
    if args.reformulated_queries_file:
        log_event("rag.reformulation_validation.started", path=args.reformulated_queries_file)
        reformulations = load_reformulations(
            args.reformulated_queries_file, questions, store.dataset.qids, dataset_identity=identity,
        )
        reformulation_usage["reused"] = dict(reformulations["metadata"].get("api_usage_current") or {})
        log_event("rag.reformulation_validation.succeeded", query_count=len(reformulations["queries"]))
    elif args.reformulate_model:
        log_event("rag.reformulation.started", model=args.reformulate_model, query_count=len(questions))
        rewriter = OpenAIQueryReformulator(
            model=args.reformulate_model, api_key_env=args.reformulate_api_key_env, env_file=args.env_file,
            timeout_seconds=args.reformulate_timeout_seconds, max_retries=args.reformulate_max_retries,
        )
        reformulations = reformulate_query_batches(
            questions, store.dataset.qids, rewriter.reformulate_batch, model=args.reformulate_model,
            batch_size=args.reformulate_batch_size,
            dataset_identity=identity, usage=rewriter.usage,
            on_progress=lambda completed, total, batch, batches: log_event(
                "rag.reformulation.batch_succeeded", completed=completed, total=total,
                batch=batch, batches=batches, usage=rewriter.usage,
            ),
        )
        reformulation_usage["current"] = dict(rewriter.usage)
        log_event("rag.reformulation.succeeded", usage=reformulation_usage["current"])
    if reformulations is not None:
        questions = [row["vietnamese_query"] for row in reformulations["queries"]]
        # Dense and BM25 intentionally consume the exact same normalized Vietnamese text.
        dense_questions = questions
        # Persist before retrieval, so a later retrieval failure does not lose paid rewrites.
        destination = Path(args.save_reformulations_file) if args.save_reformulations_file else output / "query_reformulations.json"
        _save_json(destination, reformulations)
    retrieval_usage: dict = {}
    log_event(
        "rag.retrieval.started", method=args.method, query_mode=requested_mode,
        candidate_k=args.candidate_k, alpha=args.alpha, beta=args.beta,
    )
    started = time.perf_counter()
    rankings, scores = retrieve(
        store, questions, method=args.method, candidate_k=args.candidate_k,
        batch_size=args.batch_size, query_prefix=args.query_prefix, bm25_k1=args.bm25_k1,
        bm25_b=args.bm25_b, alpha=args.alpha, device=args.device,
        bm25_backend=args.bm25_backend, elasticsearch_url=args.elasticsearch_url,
        elasticsearch_api_key_env=args.elasticsearch_api_key_env, env_file=args.env_file,
        openai_api_key_env=args.openai_api_key_env,
        dense_questions=dense_questions,
        secondary_store=secondary_store, secondary_query_prefix=args.secondary_query_prefix,
        beta=args.beta if args.beta is not None else 0.5,
        additional_stores=additional_stores or None, dense_weights=args.dense_weight,
        embedding_cache_dir=args.embedding_cache_dir,
        openai_max_input_tokens=args.openai_max_input_tokens,
        openai_max_batch_tokens=args.openai_max_batch_tokens,
        openai_max_retries=args.openai_max_retries, telemetry=retrieval_usage,
        openai_long_input_strategy=args.openai_long_input_strategy,
        verify_bm25=not bm25_prevalidated,
    )
    elapsed = time.perf_counter() - started
    log_event(
        "rag.retrieval.succeeded", duration_seconds=elapsed,
        query_count=len(rankings), candidate_depth=min(map(len, rankings), default=0),
        usage=retrieval_usage,
    )
    usage_payload = {
        "query_embeddings": retrieval_usage,
        "document_embedding_index_records": {
            "primary": dict(store.metadata.get("embedding_cache") or {}),
            "secondary": dict(secondary_store.metadata.get("embedding_cache") or {}) if secondary_store else {},
            "branches": [dict(branch.metadata.get("embedding_cache") or {}) for branch in all_stores],
        },
        "reformulation": reformulation_usage,
    }
    metrics = evaluate(rankings, store.dataset.gold_lists, ks=args.ks, num_docs=len(store.dataset.contexts))
    if "Precision@1" in metrics:
        metrics["P@1"] = metrics["Precision@1"]
    log_event("rag.evaluation.succeeded", metrics=metrics)
    artifact = RunArtifact(
        questions=questions, contexts=store.dataset.contexts,
        gold_lists=store.dataset.gold_lists, qids=store.dataset.qids, rankings=rankings, scores=scores,
        metadata={
            "stage": "rag", "index_dir": str(args.index_dir), "method": args.method,
            "dense_backend": store.metadata.get("dense_backend"), "dense_model": store.metadata.get("model_name"),
            "query_prefix": args.query_prefix,
            "secondary_index_dir": str(args.secondary_index_dir) if args.secondary_index_dir else None,
            "secondary_dense_backend": secondary_store.metadata.get("dense_backend") if secondary_store else None,
            "secondary_dense_model": secondary_store.metadata.get("model_name") if secondary_store else None,
            "secondary_query_prefix": args.secondary_query_prefix if secondary_store else None,
            "dense_branches": [
                {"index_dir": path, "backend": branch.metadata.get("dense_backend"),
                 "model": branch.metadata.get("model_name"),
                 "embedding_contract": branch.metadata.get("embedding_contract")}
                for path, branch in zip([args.index_dir, *(args.dense_index_dir or
                    ([args.secondary_index_dir] if args.secondary_index_dir else []))], all_stores)
            ],
            "dense_weights": retrieval_usage.get("normalized_dense_weights"),
            "alpha": args.alpha if args.method in {"hybrid", "multi-hybrid"} else None,
            "beta": ((args.beta if args.beta is not None else 0.5)
                     if secondary_store and args.method in {"multi-dense", "multi-hybrid"} else None),
            "bm25_backend": args.bm25_backend, "bm25_k1": args.bm25_k1, "bm25_b": args.bm25_b,
            "candidate_k": min(args.candidate_k, len(store.dataset.contexts)),
            "num_queries": len(store.dataset.questions), "num_documents": len(store.dataset.contexts),
            "query_reformulation": reformulations["metadata"] if reformulations is not None else None,
            "query_mode": requested_mode,
            "dataset_identity": identity,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "usage": usage_payload,
        },
        doc_ids=store.dataset.doc_ids,
        original_questions=store.dataset.questions if reformulations is not None else [],
        dense_questions=dense_questions if dense_questions is not None else [],
    )
    save_artifact(artifact, str(output / "artifact.json.gz"))
    _save_ranks(output / "ranks.json", artifact)
    _save_json(output / "metrics.json", metrics)
    _save_json(output / "timing.json", {
        "retrieval_seconds": elapsed,
        "milliseconds_per_query": elapsed * 1000 / len(store.dataset.questions),
        "measurement_kind": "batch-retrieval-wall-clock",
        "amortized_milliseconds_per_query": elapsed * 1000 / len(store.dataset.questions),
        "latency_distribution": None,
        "note": "milliseconds_per_query is a legacy alias for batch amortization, not measured request latency",
        "num_queries": len(store.dataset.questions),
    })
    _save_json(output / "usage.json", {
        **usage_payload,
        "note": "query/reformulation current is incurred by this run; index records and reused cache usage are not newly billed by retrieval",
    })
    log_event("rag.artifacts.succeeded", output_dir=str(output))
    print(json.dumps({"run": str(output), "metrics": metrics}, ensure_ascii=False, indent=2))

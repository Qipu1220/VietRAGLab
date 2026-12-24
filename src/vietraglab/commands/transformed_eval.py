"""Transformed eval stage handlers."""

from __future__ import annotations

import argparse
import json
import math
import time
from dataclasses import replace
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

from ..artifacts import RunArtifact, save_artifact
from ..data import (
    dataset_fingerprints,
    load_dataset,
    load_qa_corpus_dataset,
)
from ..metrics import evaluate
from ..observability import attach_execution_log, log_event
from ..query_formula import (
    OpenAIQueryReformulator,
    load_reformulations,
    reformulate_query_batches,
    reformulation_cache_key,
    reformulation_cache_path,
)
from ..retrieval import (
    bm25_scores,
    bm25_top_scores,
    contract_from_manifest,
    encode_texts,
    hybrid_scores,
)
from ..transformations import (
    TransformationIndex,
    combine_parent_channels,
    encode_mock,
    fuse_parent_score_rows,
    load_transformation_index,
    max_pool_parent_scores,
    qdrant_parent_scores,
    rank_parent_scores,
    retrieve_transformation,
)
from .common import _dotenv_value, _save_json, _save_ranks


def _validate_transformation_model_pairs(
    extraction_paths: list[str], anchor_paths: list[str], dataset, *, allow_partial: bool = False,
) -> list[tuple[TransformationIndex, TransformationIndex]]:
    if not extraction_paths or len(extraction_paths) != len(anchor_paths):
        raise ValueError("multi-vector transform evaluation requires one extraction and anchor index per model")
    pairs = [
        (load_transformation_index(extraction), load_transformation_index(anchor))
        for extraction, anchor in zip(extraction_paths, anchor_paths)
    ]
    reference_sources = None
    reference_serialization = None
    expected_parents = set(dataset.doc_ids)
    for position, (extraction, anchor) in enumerate(pairs):
        indexed_parents = set(extraction.sources)
        if allow_partial:
            if not indexed_parents:
                raise ValueError(f"transformation index {position} has no source parents")
            unexpected = sorted(indexed_parents - expected_parents)
            if unexpected:
                raise ValueError(
                    f"transformation index {position} contains parents outside the frozen corpus: "
                    f"{unexpected[:5]}"
                )
        elif not expected_parents.issubset(indexed_parents):
            missing = sorted(expected_parents - set(extraction.sources))
            raise ValueError(f"transformation index {position} is missing frozen source parents: {missing[:5]}")
        if set(extraction.sources) != set(anchor.sources):
            raise ValueError(f"transformation model branch {position} has mismatched extraction/anchor sources")
        source_identity = {
            parent: source.source_hash for parent, source in extraction.sources.items()
        }
        if source_identity != {parent: source.source_hash for parent, source in anchor.sources.items()}:
            raise ValueError(f"transformation model branch {position} maps parents to different content")
        if reference_sources is None:
            reference_sources = source_identity
        elif source_identity != reference_sources:
            raise ValueError("multi-vector transformation indexes do not describe the same immutable source corpus")
        for field in ("model_name", "dense_backend", "dimension", "embedding_contract", "query_prefix"):
            if extraction.metadata.get(field) != anchor.metadata.get(field):
                raise ValueError(f"transformation model branch {position} has incompatible {field}")
        serialization = tuple(extraction.metadata.get(field) for field in (
            "source_fingerprint", "transform_fingerprint", "embedding_tokenizer_model",
            "embedding_tokenizer_revision", "serialization_version", "normalization",
        ))
        anchor_serialization = tuple(anchor.metadata.get(field) for field in (
            "source_fingerprint", "transform_fingerprint", "embedding_tokenizer_model",
            "embedding_tokenizer_revision", "serialization_version", "normalization",
        ))
        if serialization != anchor_serialization:
            raise ValueError(f"transformation model branch {position} has incompatible serialization contract")
        if reference_serialization is None:
            reference_serialization = serialization
        elif serialization != reference_serialization:
            raise ValueError("multi-vector transformation indexes were not built from the same serialized records")
    return pairs


def _validate_mixed_transformation_branches(
    raw_paths: list[str], extraction_paths: list[str], anchor_paths: list[str], dataset,
) -> list[tuple[TransformationIndex, TransformationIndex, TransformationIndex]]:
    if not raw_paths or len(raw_paths) != len(extraction_paths) or len(raw_paths) != len(anchor_paths):
        raise ValueError("mixed transform evaluation requires one raw, extraction, and anchor index per model")
    branches = [
        (load_transformation_index(raw), load_transformation_index(extraction), load_transformation_index(anchor))
        for raw, extraction, anchor in zip(raw_paths, extraction_paths, anchor_paths)
    ]
    expected_parents = set(dataset.doc_ids)
    reference_raw_sources = None
    reference_transformed_sources = None
    reference_raw_serialization = None
    reference_transformed_serialization = None
    serialization_fields = (
        "source_fingerprint", "transform_fingerprint", "embedding_tokenizer_model",
        "embedding_tokenizer_revision", "serialization_version", "normalization",
    )
    for position, (raw, extraction, anchors) in enumerate(branches):
        raw_sources = {parent: source.source_hash for parent, source in raw.sources.items()}
        extraction_sources = {parent: source.source_hash for parent, source in extraction.sources.items()}
        anchor_sources = {parent: source.source_hash for parent, source in anchors.sources.items()}
        missing = sorted(expected_parents - set(raw_sources))
        if missing:
            raise ValueError(f"raw transformation index {position} is missing frozen source parents: {missing[:5]}")
        if extraction_sources != anchor_sources:
            raise ValueError(f"transformation model branch {position} has mismatched extraction/anchor sources")
        if not set(extraction_sources).issubset(raw_sources):
            raise ValueError(f"transformed sources in model branch {position} are not a subset of the raw corpus")
        if any(raw_sources[parent] != source_hash for parent, source_hash in extraction_sources.items()):
            raise ValueError(f"raw and transformed indexes in model branch {position} map parents to different content")
        for other in (extraction, anchors):
            for field in ("model_name", "dense_backend", "dimension", "embedding_contract", "query_prefix"):
                if raw.metadata.get(field) != other.metadata.get(field):
                    raise ValueError(f"mixed transformation model branch {position} has incompatible {field}")
        transformed_serialization = tuple(extraction.metadata.get(field) for field in serialization_fields)
        if transformed_serialization != tuple(anchors.metadata.get(field) for field in serialization_fields):
            raise ValueError(f"transformation model branch {position} has incompatible serialization contract")
        raw_serialization = tuple(raw.metadata.get(field) for field in serialization_fields)
        if reference_raw_sources is None:
            reference_raw_sources = raw_sources
            reference_transformed_sources = extraction_sources
            reference_raw_serialization = raw_serialization
            reference_transformed_serialization = transformed_serialization
        else:
            if raw_sources != reference_raw_sources:
                raise ValueError("mixed raw indexes do not describe the same immutable source corpus")
            if extraction_sources != reference_transformed_sources:
                raise ValueError("mixed transformed indexes do not describe the same immutable source subset")
            if raw_serialization != reference_raw_serialization:
                raise ValueError("mixed raw indexes were not built from the same serialized records")
            if transformed_serialization != reference_transformed_serialization:
                raise ValueError("mixed transformed indexes were not built from the same serialized records")
    return branches


def _prepare_transform_eval_queries(args: argparse.Namespace, dataset):
    """Apply the shared query-formula contract before transformed retrieval."""
    original_questions = list(dataset.questions)
    reformulation_file = getattr(args, "reformulated_queries_file", None)
    reformulate_model = getattr(args, "reformulate_model", None)
    saved_reformulations = getattr(args, "save_reformulations_file", None)
    if not reformulation_file and saved_reformulations and Path(saved_reformulations).exists():
        reformulation_file = saved_reformulations
    requested_mode = getattr(args, "query_mode", None) or (
        "reformulated" if reformulation_file or reformulate_model else "original"
    )
    if requested_mode == "bilingual":
        requested_mode = "reformulated"
    if requested_mode == "reformulated" and not (reformulation_file or reformulate_model):
        reformulate_model = _dotenv_value("OPENAI_LLM_MODEL", getattr(args, "env_file", ".env"))
    if requested_mode == "original" and (reformulation_file or reformulate_model):
        raise ValueError("original query mode cannot use query reformulation options")
    if requested_mode == "reformulated" and not (reformulation_file or reformulate_model):
        raise ValueError(
            "reformulated query mode requires --reformulated-queries-file, --reformulate-model, "
            "or OPENAI_LLM_MODEL in --env-file"
        )

    identity = dataset_fingerprints(dataset)
    reformulations = None
    reformulation_usage = {"current": {}, "reused": {}}
    if reformulation_file:
        reformulations = load_reformulations(
            reformulation_file, original_questions, dataset.qids, dataset_identity=identity,
        )
        reformulation_usage["reused"] = dict(
            reformulations["metadata"].get("api_usage_current") or {}
        )
    elif reformulate_model:
        cache_path = reformulation_cache_path(
            getattr(args, "reformulation_cache_dir", ".cache/vietraglab/query-reformulations"),
            identity,
            reformulate_model,
        )
        if cache_path.exists() and not getattr(args, "refresh_reformulation_cache", False):
            reformulations = load_reformulations(
                str(cache_path), original_questions, dataset.qids,
                dataset_identity=identity, expected_model=reformulate_model,
            )
            reformulation_usage["reused"] = dict(
                reformulations["metadata"].get("api_usage_current") or {}
            )
        else:
            rewriter = OpenAIQueryReformulator(
                model=reformulate_model,
                api_key_env=getattr(args, "reformulate_api_key_env", "OPENAI_API_KEY"),
                env_file=args.env_file,
                timeout_seconds=getattr(args, "reformulate_timeout_seconds", 120.0),
                max_retries=getattr(args, "reformulate_max_retries", 2),
            )
            reformulations = reformulate_query_batches(
                original_questions, dataset.qids, rewriter.reformulate_batch,
                model=reformulate_model,
                batch_size=getattr(args, "reformulate_batch_size", 50),
                dataset_identity=identity, usage=rewriter.usage,
                on_progress=lambda completed, total, batch, batches: log_event(
                    "transform_eval.reformulation.batch_succeeded",
                    completed=completed, total=total, batch=batch, batches=batches,
                    usage=rewriter.usage,
                ),
            )
            reformulations["metadata"]["cache_key"] = reformulation_cache_key(
                identity, reformulate_model,
            )
            _save_json(cache_path, reformulations)
            reformulation_usage["current"] = dict(rewriter.usage)

    if reformulations is not None:
        dataset = replace(
            dataset,
            questions=[row["vietnamese_query"] for row in reformulations["queries"]],
        )
        destination = getattr(args, "save_reformulations_file", None)
        if destination:
            _save_json(Path(destination), reformulations)

    args.query_mode = requested_mode
    args.original_questions = original_questions if reformulations is not None else []
    args.reformulation_metadata = (
        dict(reformulations["metadata"]) if reformulations is not None else None
    )
    args.reformulation_usage = reformulation_usage
    args.dataset_identity = identity
    return dataset


def _transform_multi_eval(
    args: argparse.Namespace, dataset, raw_paths: list[str], extraction_paths: list[str], anchor_paths: list[str],
) -> None:
    mixed = bool(raw_paths)
    raw_fallback_only = bool(getattr(args, "raw_fallback_only", False))
    if raw_fallback_only and not mixed:
        raise ValueError("--raw-fallback-only requires one --raw-index per model branch")
    if raw_fallback_only and args.vector_search_backend == "qdrant":
        raise ValueError("--raw-fallback-only currently requires --vector-search-backend numpy")
    if mixed:
        branches = _validate_mixed_transformation_branches(raw_paths, extraction_paths, anchor_paths, dataset)
    else:
        pairs = _validate_transformation_model_pairs(
            extraction_paths, anchor_paths, dataset,
            allow_partial=bool(getattr(args, "allow_partial_transform", False)),
        )
        branches = [(None, extraction, anchors) for extraction, anchors in pairs]
    weights = args.dense_weight or [1.0] * len(branches)
    if len(weights) != len(branches):
        raise ValueError("provide exactly one --dense-weight per transformation model pair")
    if any(not math.isfinite(weight) or weight < 0 for weight in weights) or sum(weights) <= 0:
        raise ValueError("dense weights must be finite, non-negative and have a positive sum")
    normalized_weights = [weight / sum(weights) for weight in weights]
    source_order = list((branches[0][0] or branches[0][1]).sources)
    representation_weights = {
        "raw": float(getattr(args, "raw_weight", 0.4)),
        "extraction": float(getattr(args, "extraction_weight", 0.3)),
        "anchors": float(getattr(args, "anchor_weight", 0.3)),
    }
    active_representation_weights = (
        {"raw": 1.0, "extraction": 0.5, "anchors": 0.5}
        if raw_fallback_only
        else representation_weights if mixed
        else {"extraction": 0.5, "anchors": 0.5}
    )
    if any(not math.isfinite(weight) or weight < 0 for weight in active_representation_weights.values()):
        raise ValueError("representation weights must be finite and non-negative")
    if sum(active_representation_weights.values()) <= 0:
        raise ValueError("representation weights must have a positive sum")
    channels: dict[str, tuple[list[str], np.ndarray]] = {}
    qdrant_model_channels: list[list[dict[str, float]]] = []
    branch_metadata: list[dict[str, object]] = []
    query_usage: list[dict[str, object]] = []
    started = time.perf_counter()
    for position, ((raw, extraction, anchors), weight) in enumerate(zip(branches, normalized_weights)):
        first = raw or extraction
        model = str(first.metadata.get("model_name") or "")
        backend = str(first.metadata.get("dense_backend") or "sentence-transformers")
        query_prefix = str(first.metadata.get("query_prefix") or "")
        branch_usage: dict[str, object] = {}
        if backend == "mock":
            vectors = encode_mock(
                [query_prefix + query for query in dataset.questions],
                dimension=int(first.metadata["dimension"]),
            )
        else:
            contract = contract_from_manifest(first.metadata)
            vectors = encode_texts(
                dataset.questions, model_name=model, batch_size=args.batch_size,
                backend=backend, prefix=query_prefix, device=args.device,
                cache_dir=args.embedding_cache_dir,
                openai_api_key_env=args.openai_api_key_env, env_file=args.env_file,
                dimension=int(first.metadata["dimension"]),
                max_input_tokens=args.openai_max_input_tokens,
                max_batch_tokens=args.openai_max_batch_tokens,
                max_retries=args.openai_max_retries, telemetry=branch_usage,
                contract=None if contract.preset == "legacy" else contract, role="query",
            )
        if args.vector_search_backend == "qdrant":
            representation_rows = []
            representation_row_weights = []
            transformed_parents = set(extraction.sources)
            for name, index in (("raw", raw), ("extraction", extraction), ("anchors", anchors)):
                if index is None or active_representation_weights.get(name, 0) <= 0:
                    continue
                rows = qdrant_parent_scores(
                    index, vectors,
                    url=args.qdrant_url, grpc_port=args.qdrant_grpc_port,
                    limit=max(args.candidate_k, args.qdrant_prefetch_k),
                    workers=args.qdrant_workers, hnsw_ef=args.qdrant_hnsw_ef,
                    exact=args.qdrant_exact, cache_dir=args.qdrant_cache_dir,
                )
                if raw_fallback_only and name == "raw":
                    rows = [
                        {parent: score for parent, score in row.items() if parent not in transformed_parents}
                        for row in rows
                    ]
                representation_rows.append(rows)
                representation_row_weights.append(active_representation_weights[name])
            qdrant_model_channels.append(fuse_parent_score_rows(
                representation_rows,
                weights=representation_row_weights,
                limit=max(args.candidate_k, args.qdrant_prefetch_k),
                parent_order=source_order,
            ))
        else:
            representation_channels: dict[str, tuple[list[str], np.ndarray]] = {}
            for name, index in (("raw", raw), ("extraction", extraction), ("anchors", anchors)):
                if index is None:
                    continue
                parents, parent_scores, _ = max_pool_parent_scores(
                    vectors @ index.embeddings.T, index.records, source_order=source_order,
                )
                if raw_fallback_only and name == "raw":
                    transformed_parents = set(extraction.sources)
                    transformed_positions = [
                        position for position, parent in enumerate(parents)
                        if parent in transformed_parents
                    ]
                    parent_scores[:, transformed_positions] = -np.inf
                representation_channels[name] = (parents, parent_scores)
            model_parents, scores = combine_parent_channels(
                representation_channels,
                weights=active_representation_weights,
                normalize_available_weights=mixed,
            )
            name = f"model-{position}"
            channels[name] = (model_parents, scores)
        query_usage.append(branch_usage)
        branch_metadata.append({
            "position": position, "model": model, "backend": backend,
            "dimension": int(first.metadata["dimension"]), "weight": weight,
            "raw_index": raw_paths[position] if mixed else None,
            "extraction_index": extraction_paths[position], "anchor_index": anchor_paths[position],
            "representation_weights": active_representation_weights,
            "raw_fallback_only": raw_fallback_only,
            "embedding_contract": first.metadata.get("embedding_contract"),
        })
    bm25_alpha = getattr(args, "bm25_alpha", None)
    position_by_parent = {doc_id: index for index, doc_id in enumerate(dataset.doc_ids)}
    rankings: list[list[int]] = []
    scores: list[list[float]] = []
    if args.vector_search_backend == "qdrant":
        fused_rows = fuse_parent_score_rows(
            qdrant_model_channels,
            weights=normalized_weights,
            limit=max(args.candidate_k, args.qdrant_prefetch_k),
            parent_order=source_order,
        )
        if bm25_alpha is not None:
            if not math.isfinite(bm25_alpha) or not 0 <= bm25_alpha <= 1:
                raise ValueError("--bm25-alpha must be finite and between 0 and 1")
            lexical_rows = bm25_top_scores(
                dataset.questions, dataset.contexts, dataset.doc_ids,
                limit=max(args.candidate_k, args.qdrant_prefetch_k),
                k1=args.bm25_k1, b=args.bm25_b,
            )
            fused_rows = fuse_parent_score_rows(
                [fused_rows, lexical_rows],
                weights=[bm25_alpha, 1 - bm25_alpha],
                limit=args.candidate_k,
                parent_order=source_order,
            )
        else:
            fused_rows = [dict(list(row.items())[:args.candidate_k]) for row in fused_rows]
        for row in fused_rows:
            kept = [(parent, score) for parent, score in row.items() if parent in position_by_parent]
            rankings.append([position_by_parent[parent] for parent, _ in kept])
            scores.append([float(score) for _, score in kept])
    else:
        parent_ids, fused = combine_parent_channels(
            channels,
            weights={f"model-{index}": weight for index, weight in enumerate(normalized_weights)},
        )
        if bm25_alpha is not None:
            if not math.isfinite(bm25_alpha) or not 0 <= bm25_alpha <= 1:
                raise ValueError("--bm25-alpha must be finite and between 0 and 1")
            dataset_positions = {doc_id: index for index, doc_id in enumerate(dataset.doc_ids)}
            kept_positions = [index for index, parent in enumerate(parent_ids) if parent in dataset_positions]
            parent_ids = [parent_ids[index] for index in kept_positions]
            fused = fused[:, kept_positions]
            lexical = bm25_scores(
                dataset.questions, dataset.contexts,
                k1=args.bm25_k1, b=args.bm25_b,
            )
            lexical = lexical[:, [dataset_positions[parent] for parent in parent_ids]]
            fused = hybrid_scores(fused, lexical, alpha=bm25_alpha)
        parent_rankings = rank_parent_scores(parent_ids, fused, args.candidate_k)
        for query_index, row in enumerate(parent_rankings):
            kept = [position for position in row if parent_ids[position] in position_by_parent]
            rankings.append([position_by_parent[parent_ids[position]] for position in kept])
            scores.append([float(fused[query_index, position]) for position in kept])
    elapsed = time.perf_counter() - started
    metrics = evaluate(rankings, dataset.gold_lists, ks=args.ks, num_docs=len(dataset.contexts))
    payload = {
        "dataset": args.dataset, "source_csv": args.csv, "qrels": args.qrels,
        "raw_indexes": raw_paths, "extraction_indexes": extraction_paths, "anchor_indexes": anchor_paths,
        "dense_branches": branch_metadata, "dense_weights": normalized_weights,
        "bm25_alpha": bm25_alpha,
        "raw_fallback_only": raw_fallback_only,
        "allow_partial_transform": bool(getattr(args, "allow_partial_transform", False)),
        "indexed_num_documents": len(source_order),
        "query_mode": args.query_mode,
        "query_reformulation": args.reformulation_metadata,
        "num_queries": len(dataset.questions), "num_documents": len(dataset.contexts),
        "qids": dataset.qids, "metrics": metrics,
        "ranks": {qid: [dataset.doc_ids[index] for index in ranking]
                  for qid, ranking in zip(dataset.qids, rankings)},
    }
    if args.output:
        _save_json(Path(args.output), payload)
    if args.run_dir:
        # _transform_eval already reserves the output and attaches its log.
        run_dir = Path(args.run_dir)
        artifact = RunArtifact(
            questions=dataset.questions, contexts=dataset.contexts,
            gold_lists=dataset.gold_lists, qids=dataset.qids,
            rankings=rankings, scores=scores, doc_ids=dataset.doc_ids,
            metadata={
                "stage": "transform-eval", "dataset": args.dataset,
                "source_csv": args.csv, "qrels": args.qrels,
                "method": (
                    "transformed-fallback-multi-hybrid" if raw_fallback_only and bm25_alpha is not None and len(branches) > 1
                    else "transformed-fallback-hybrid" if raw_fallback_only and bm25_alpha is not None
                    else "transformed-fallback-multi-dense" if raw_fallback_only and len(branches) > 1
                    else "transformed-fallback-dense" if raw_fallback_only
                    else "transformed-mixed-multi-hybrid" if mixed and bm25_alpha is not None and len(branches) > 1
                    else "transformed-mixed-hybrid" if mixed and bm25_alpha is not None
                    else "transformed-mixed-multi-dense" if mixed and len(branches) > 1
                    else "transformed-mixed-dense" if mixed
                    else "transformed-multi-hybrid" if bm25_alpha is not None and len(branches) > 1
                    else "transformed-hybrid" if bm25_alpha is not None
                    else "transformed-multi-dense" if len(branches) > 1
                    else "transformed-dense"
                ),
                "bm25_alpha": bm25_alpha,
                "raw_fallback_only": raw_fallback_only,
                "allow_partial_transform": bool(getattr(args, "allow_partial_transform", False)),
                "indexed_num_documents": len(source_order),
                "bm25_k1": args.bm25_k1 if bm25_alpha is not None else None,
                "bm25_b": args.bm25_b if bm25_alpha is not None else None,
                "vector_search_backend": args.vector_search_backend,
                "qdrant_prefetch_k": args.qdrant_prefetch_k if args.vector_search_backend == "qdrant" else None,
                "qdrant_hnsw_ef": args.qdrant_hnsw_ef if args.vector_search_backend == "qdrant" else None,
                "qdrant_exact": args.qdrant_exact if args.vector_search_backend == "qdrant" else None,
                "qdrant_cache_dir": args.qdrant_cache_dir if args.vector_search_backend == "qdrant" else None,
                "dense_branches": branch_metadata,
                "dense_weights": normalized_weights, "candidate_k": args.candidate_k,
                "num_queries": len(dataset.questions), "num_documents": len(dataset.contexts),
                "query_mode": args.query_mode,
                "query_reformulation": args.reformulation_metadata,
                "dataset_identity": args.dataset_identity,
                "created_at": datetime.now(timezone.utc).isoformat(),
            },
            original_questions=args.original_questions,
            dense_questions=dataset.questions if args.reformulation_metadata is not None else [],
        )
        save_artifact(artifact, str(run_dir / "artifact.json.gz"))
        _save_ranks(run_dir / "ranks.json", artifact)
        _save_json(run_dir / "metrics.json", metrics)
        _save_json(run_dir / "timing.json", {
            "retrieval_seconds": elapsed,
            "milliseconds_per_query": elapsed * 1000 / len(dataset.questions),
            "measurement_kind": "batch-retrieval-wall-clock",
            "amortized_milliseconds_per_query": elapsed * 1000 / len(dataset.questions),
            "latency_distribution": None,
            "note": "milliseconds_per_query is a legacy alias for batch amortization, not measured request latency",
            "num_queries": len(dataset.questions),
        })
        _save_json(run_dir / "usage.json", {
            "query_embeddings": query_usage,
            "document_embedding_index_records": [
                {
                    name: dict(index.metadata.get("embedding_cache") or {})
                    for name, index in (("raw", raw), ("extraction", extraction), ("anchors", anchors))
                    if index is not None
                }
                for raw, extraction, anchors in branches
            ],
            "reformulation": args.reformulation_usage,
        })
    print(json.dumps({
        "output": args.output, "run_dir": args.run_dir, "metrics": metrics,
        "dense_branches": branch_metadata, "dense_weights": normalized_weights,
        "num_queries": len(dataset.questions), "num_documents": len(dataset.contexts),
    }, ensure_ascii=False, indent=2))


def _transform_eval(args: argparse.Namespace) -> None:
    """Evaluate transformed indexes against the frozen dataset/qrels protocol."""
    if args.contexts_csv:
        if args.qrels:
            raise ValueError("--qrels cannot be combined with --contexts-csv")
        dataset = load_qa_corpus_dataset(
            args.csv, args.contexts_csv, qid_col=args.qid_col, question_col=args.question_col,
            gold_context_ids_col=args.gold_context_ids_col, context_id_col=args.context_id_col,
            context_text_col=args.context_text_col, context_title_col=args.context_title_col or None,
            max_queries=args.max_queries, prefer_unique_docs=args.prefer_unique_docs,
            sample_seed=args.sample_seed,
        )
    else:
        dataset = load_dataset(
            args.csv, qrels_path=args.qrels, qid_col=args.qid_col, docid_col=args.docid_col,
            rel_col=args.rel_col, qrels_qid_col=args.qrels_qid_col, qrels_docid_col=args.qrels_docid_col,
            qrels_rel_col=args.qrels_rel_col,
            max_queries=args.max_queries, prefer_unique_docs=args.prefer_unique_docs,
            sample_seed=args.sample_seed, retain_corpus=args.retain_corpus,
        )
    if args.run_dir and Path(args.run_dir).exists() and not args.force:
        raise FileExistsError(f"output directory already exists: {args.run_dir}; pass --force to replace it")
    if args.run_dir:
        attach_execution_log(Path(args.run_dir))
    dataset = _prepare_transform_eval_queries(args, dataset)
    extraction_paths = args.extraction_index or []
    anchor_paths = args.anchor_index or []
    raw_paths = getattr(args, "raw_index", None) or []
    # Keep direct callers that predate argparse's repeatable options working.
    extraction_paths = [extraction_paths] if isinstance(extraction_paths, str) else list(extraction_paths)
    anchor_paths = [anchor_paths] if isinstance(anchor_paths, str) else list(anchor_paths)
    raw_paths = [raw_paths] if isinstance(raw_paths, str) else list(raw_paths)
    if (
        raw_paths
        or len(extraction_paths) > 1
        or len(anchor_paths) > 1
        or args.bm25_alpha is not None
        or (args.run_dir and len(extraction_paths) == 1 and len(anchor_paths) == 1)
    ):
        _transform_multi_eval(args, dataset, raw_paths, extraction_paths, anchor_paths)
        return
    extraction_path = extraction_paths[0] if extraction_paths else None
    anchor_path = anchor_paths[0] if anchor_paths else None
    extraction = load_transformation_index(extraction_path) if extraction_path else None
    anchors = load_transformation_index(anchor_path) if anchor_path else None
    if extraction is None and anchors is None:
        raise ValueError("provide --extraction-index and/or --anchor-index")
    first = extraction or anchors
    expected_parents = set(dataset.doc_ids)
    indexed_parents = set(first.sources)
    if getattr(args, "allow_partial_transform", False):
        if not indexed_parents:
            raise ValueError("transformation index has no source parents")
        unexpected = sorted(indexed_parents - expected_parents)
        if unexpected:
            raise ValueError(
                f"transformation index contains parents outside the frozen corpus: {unexpected[:5]}"
            )
    elif not expected_parents.issubset(indexed_parents):
        missing = sorted(expected_parents - set(first.sources))
        raise ValueError(f"transformation index is missing frozen source parents: {missing[:5]}")
    if anchors is not None and set(anchors.sources) != set(first.sources):
        raise ValueError("extraction and anchor indexes do not cover the same source catalog")
    model = str(first.metadata.get("model_name") or args.model or "")
    backend = str(first.metadata.get("dense_backend") or args.dense_backend)
    query_prefix = str(first.metadata.get("query_prefix") or "")
    if backend == "mock":
        vectors = encode_mock([query_prefix + query for query in dataset.questions], dimension=int(first.metadata["dimension"]))
    else:
        contract = contract_from_manifest(first.metadata)
        vectors = encode_texts(
            dataset.questions, model_name=model, batch_size=args.batch_size, backend=backend, prefix=query_prefix,
            device=args.device, cache_dir=args.embedding_cache_dir, openai_api_key_env=args.openai_api_key_env,
            env_file=args.env_file, dimension=int(first.metadata["dimension"]),
            max_input_tokens=args.openai_max_input_tokens, max_batch_tokens=args.openai_max_batch_tokens,
            max_retries=args.openai_max_retries,
            contract=None if contract.preset == "legacy" else contract, role="query",
        )
    position_by_parent = {doc_id: index for index, doc_id in enumerate(dataset.doc_ids)}
    rankings: list[list[int]] = []
    scores: list[list[float]] = []
    if args.vector_search_backend == "qdrant":
        indexes = [index for index in (extraction, anchors) if index is not None]
        channels = [
            qdrant_parent_scores(
                index, vectors,
                url=args.qdrant_url, grpc_port=args.qdrant_grpc_port,
                limit=max(args.candidate_k, args.qdrant_prefetch_k),
                workers=args.qdrant_workers, hnsw_ef=args.qdrant_hnsw_ef,
                exact=args.qdrant_exact, cache_dir=args.qdrant_cache_dir,
            )
            for index in indexes
        ]
        transformed_rows = fuse_parent_score_rows(
            channels,
            weights=[1.0] * len(channels),
            limit=args.candidate_k,
            parent_order=first.sources,
        )
        for row in transformed_rows:
            kept = [(parent, score) for parent, score in row.items() if parent in position_by_parent]
            rankings.append([position_by_parent[parent] for parent, _ in kept])
            scores.append([float(score) for _, score in kept])
    else:
        transformed = retrieve_transformation(extraction, anchors, vectors, candidate_k=args.candidate_k)
        for row in transformed:
            kept = [item for item in row if item.parent_doc_id in position_by_parent]
            ranking = [position_by_parent[item.parent_doc_id] for item in kept]
            rankings.append(ranking)
            scores.append([float(item.score) for item in kept])
    metrics = evaluate(rankings, dataset.gold_lists, ks=args.ks, num_docs=len(dataset.contexts))
    payload = {
        "dataset": args.dataset, "source_csv": args.csv, "qrels": args.qrels,
        "extraction_index": extraction_path, "anchor_index": anchor_path,
        "query_mode": args.query_mode, "query_reformulation": args.reformulation_metadata,
        "num_queries": len(dataset.questions), "num_documents": len(dataset.contexts),
        "qids": dataset.qids, "metrics": metrics,
        "ranks": {qid: [dataset.doc_ids[index] for index in ranking] for qid, ranking in zip(dataset.qids, rankings)},
    }
    if args.output:
        _save_json(Path(args.output), payload)
    if args.run_dir:
        run_dir = Path(args.run_dir)
        artifact = RunArtifact(
            questions=dataset.questions, contexts=dataset.contexts,
            gold_lists=dataset.gold_lists, qids=dataset.qids,
            rankings=rankings, scores=scores, doc_ids=dataset.doc_ids,
            metadata={
                "stage": "transform-eval", "dataset": args.dataset,
                "source_csv": args.csv, "qrels": args.qrels,
                "extraction_index": extraction_path, "anchor_index": anchor_path,
                "dense_backend": backend, "dense_model": model,
                "vector_search_backend": args.vector_search_backend,
                "qdrant_prefetch_k": args.qdrant_prefetch_k if args.vector_search_backend == "qdrant" else None,
                "query_prefix": query_prefix, "candidate_k": args.candidate_k,
                "num_queries": len(dataset.questions), "num_documents": len(dataset.contexts),
                "query_mode": args.query_mode,
                "query_reformulation": args.reformulation_metadata,
                "dataset_identity": args.dataset_identity,
                "created_at": datetime.now(timezone.utc).isoformat(),
            },
            original_questions=args.original_questions,
            dense_questions=dataset.questions if args.reformulation_metadata is not None else [],
        )
        save_artifact(artifact, str(run_dir / "artifact.json.gz"))
        _save_ranks(run_dir / "ranks.json", artifact)
        _save_json(run_dir / "metrics.json", metrics)
    print(json.dumps({"output": args.output, "run_dir": args.run_dir, "metrics": metrics, "num_queries": len(dataset.questions), "num_documents": len(dataset.contexts)}, ensure_ascii=False, indent=2))

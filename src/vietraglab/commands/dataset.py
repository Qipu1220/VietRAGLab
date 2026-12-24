"""Dataset stage handlers."""

from __future__ import annotations

import argparse
import json
from dataclasses import replace
from pathlib import Path

from ..data import (
    dataset_fingerprints,
    load_dataset,
    load_prepared_dataset,
    load_qa_corpus_dataset,
    save_dataset,
)
from ..observability import attach_execution_log, log_event
from ..retrieval import (
    build_bm25_index,
    create_vector_store,
    resolve_embedding_contract,
    save_vector_store,
)
from .common import _output_dir, _save_json


def _prepare(args: argparse.Namespace) -> None:
    output = _output_dir(args.output_dir, force=args.force)
    attach_execution_log(output)
    log_event("prepare.load_dataset.started", source=args.csv, contexts=args.contexts_csv, qrels=args.qrels)
    if args.contexts_csv:
        if args.qrels:
            raise ValueError("--qrels cannot be combined with --contexts-csv; use --gold-context-ids-col")
        dataset = load_qa_corpus_dataset(
            args.csv, args.contexts_csv, qid_col=args.qid_col,
            question_col=args.question_col, gold_context_ids_col=args.gold_context_ids_col,
            context_id_col=args.context_id_col, context_text_col=args.context_text_col,
            context_title_col=args.context_title_col or None, normalize=args.normalize,
            max_queries=args.max_queries, prefer_unique_docs=args.prefer_unique_docs,
            sample_seed=args.sample_seed,
        )
        source_format = "qa_corpus_inline_qrels"
    else:
        dataset = load_dataset(
            args.csv, qrels_path=args.qrels, qid_col=args.qid_col, docid_col=args.docid_col,
            rel_col=args.rel_col, qrels_qid_col=args.qrels_qid_col,
            qrels_docid_col=args.qrels_docid_col, qrels_rel_col=args.qrels_rel_col,
            normalize=args.normalize, max_queries=args.max_queries,
            prefer_unique_docs=args.prefer_unique_docs, sample_seed=args.sample_seed,
            retain_corpus=args.retain_corpus,
        )
        source_format = "flat_pairs_or_external_qrels"
    metadata = {
        "source_csv": args.csv, "source_contexts_csv": args.contexts_csv,
        "source_qrels": args.qrels, "source_format": source_format, "normalize": args.normalize,
        "max_queries": args.max_queries, "prefer_unique_docs": args.prefer_unique_docs,
        "retain_corpus": args.retain_corpus,
        "sample_seed": args.sample_seed, "num_queries": len(dataset.questions),
        "num_documents": len(dataset.contexts),
        **dataset_fingerprints(dataset),
    }
    log_event(
        "prepare.load_dataset.succeeded",
        num_queries=len(dataset.questions), num_documents=len(dataset.contexts),
        dataset_sha256=metadata["dataset_sha256"],
    )
    save_dataset(dataset, str(output / "dataset.json.gz"), metadata=metadata)
    _save_json(output / "manifest.json", {"version": 1, **metadata})
    log_event("prepare.artifacts.succeeded", manifest=str(output / "manifest.json"))
    print(json.dumps({"prepared_dataset": str(output), **metadata}, ensure_ascii=False, indent=2))


def _index(args: argparse.Namespace) -> None:
    output = _output_dir(args.output_dir, force=args.force)
    attach_execution_log(output)
    log_event("index.dataset_validation.started", dataset_dir=args.dataset_dir)
    dataset, dataset_metadata = load_prepared_dataset(str(Path(args.dataset_dir) / "dataset.json.gz"))
    log_event(
        "index.dataset_validation.succeeded",
        num_queries=len(dataset.questions), num_documents=len(dataset.contexts),
    )
    # Validate/reuse BM25 before a potentially paid OpenAI document embedding call.
    log_event("index.bm25.started", index_name=args.elasticsearch_index, url=args.elasticsearch_url)
    elasticsearch = build_bm25_index(
        dataset,
        url=args.elasticsearch_url,
        index_name=args.elasticsearch_index,
        k1=args.bm25_k1,
        b=args.bm25_b,
        api_key_env=args.elasticsearch_api_key_env,
        env_file=args.env_file,
    )
    log_event("index.bm25.succeeded", index_name=args.elasticsearch_index)
    contract = resolve_embedding_contract(
        preset=args.embedding_preset, backend=args.dense_backend, model_id=args.model,
        revision=args.model_revision, code_revision=args.code_revision,
        dimension=args.embedding_dimension, max_length=args.embedding_max_length,
        long_input_strategy=(args.embedding_long_input_strategy or args.openai_long_input_strategy),
        document_prefix=args.document_prefix,
    )
    log_event(
        "index.embedding.started", backend=contract.backend, model=contract.model_id,
        num_documents=len(dataset.contexts),
    )
    store = create_vector_store(
        dataset, model_name=contract.model_id, batch_size=args.batch_size,
        document_prefix=contract.document_prefix, device=args.device, backend=contract.backend,
        openai_api_key_env=args.openai_api_key_env, env_file=args.env_file,
        cache_dir=args.embedding_cache_dir, dimension=args.embedding_dimension,
        max_input_tokens=args.openai_max_input_tokens,
        max_batch_tokens=args.openai_max_batch_tokens, max_retries=args.openai_max_retries,
        long_input_strategy=args.openai_long_input_strategy,
        contract=contract,
    )
    log_event(
        "index.embedding.succeeded", dimension=store.metadata.get("dimension"),
        cache=store.metadata.get("embedding_cache"),
    )
    store = replace(store, metadata={**store.metadata, "elasticsearch": elasticsearch})
    save_vector_store(store, str(output), dataset_metadata=dataset_metadata)
    log_event("index.artifacts.succeeded", manifest=str(output / "manifest.json"))
    print(json.dumps({"vector_store": str(output), **store.metadata}, ensure_ascii=False, indent=2))

"""Reformulation stage handlers."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from ..data import (
    dataset_fingerprints,
    load_prepared_dataset,
)
from ..observability import attach_execution_log, log_event
from ..query_formula import (
    OpenAIQueryReformulator,
    load_reformulations,
    reformulate_queries,
    reformulate_query_batches,
    reformulation_cache_key,
    reformulation_cache_path,
)
from .common import _save_json


def _reformulate(args: argparse.Namespace) -> None:
    if not args.query.strip():
        raise ValueError("query must not be empty")
    rewriter = OpenAIQueryReformulator(model=args.model, api_key_env=args.api_key_env, env_file=args.env_file)
    payload = reformulate_queries([args.query], ["q0"], rewriter.reformulate, model=args.model, usage=rewriter.usage)
    print(json.dumps(payload, ensure_ascii=False, indent=2))


def _reformulate_dataset(args: argparse.Namespace) -> None:
    dataset, _ = load_prepared_dataset(str(Path(args.dataset_dir) / "dataset.json.gz"))
    identity = dataset_fingerprints(dataset)
    destination = Path(args.output)
    cache_key = reformulation_cache_key(identity, args.model)
    cache_path = reformulation_cache_path(args.cache_dir, identity, args.model)
    attach_execution_log(destination.parent)
    if destination.exists() and not args.refresh_cache:
        log_event("reformulation.validation.started", path=str(destination))
        payload = load_reformulations(
            str(destination), dataset.questions, dataset.qids, dataset_identity=identity,
            expected_model=args.model,
        )
        cache_seeded = False
        if not cache_path.exists():
            _save_json(cache_path, payload)
            cache_seeded = True
        log_event(
            "reformulation.validation.succeeded", query_count=len(payload["queries"]),
            cache_key=cache_key, cache_path=str(cache_path), cache_seeded=cache_seeded,
            source="output",
        )
        print(json.dumps({
            "reused": str(destination), "cache_key": cache_key,
            "cache_seeded": cache_seeded, "metadata": payload["metadata"],
        }, ensure_ascii=False, indent=2))
        return
    if cache_path.exists() and not args.refresh_cache:
        log_event("reformulation.cache_validation.started", path=str(cache_path), cache_key=cache_key)
        payload = load_reformulations(
            str(cache_path), dataset.questions, dataset.qids, dataset_identity=identity,
            expected_model=args.model,
        )
        _save_json(destination, payload)
        log_event(
            "reformulation.cache_hit", path=str(cache_path), output=str(destination),
            cache_key=cache_key, query_count=len(payload["queries"]),
        )
        print(json.dumps({
            "reused_cache": str(cache_path), "output": str(destination),
            "cache_key": cache_key, "metadata": payload["metadata"],
        }, ensure_ascii=False, indent=2))
        return
    rewriter = OpenAIQueryReformulator(
        model=args.model, api_key_env=args.api_key_env, env_file=args.env_file,
        timeout_seconds=args.timeout_seconds, max_retries=args.max_retries,
    )
    log_event(
        "reformulation.generation.started", model=args.model, query_count=len(dataset.questions),
        batch_size=args.batch_size, timeout_seconds=args.timeout_seconds, max_retries=args.max_retries,
    )
    payload = reformulate_query_batches(
        dataset.questions, dataset.qids, rewriter.reformulate_batch, model=args.model,
        batch_size=args.batch_size,
        dataset_identity=identity, usage=rewriter.usage,
        on_progress=lambda completed, total, batch, batches: log_event(
            "reformulation.batch.succeeded", completed=completed, total=total,
            batch=batch, batches=batches, usage=rewriter.usage,
        ),
    )
    payload["metadata"]["cache_key"] = cache_key
    _save_json(cache_path, payload)
    _save_json(destination, payload)
    log_event(
        "reformulation.generation.succeeded", path=str(destination), cache_path=str(cache_path),
        cache_key=cache_key, usage=rewriter.usage,
    )
    print(json.dumps({
        "created": str(destination), "cached": str(cache_path),
        "cache_key": cache_key, "metadata": payload["metadata"],
    }, ensure_ascii=False, indent=2))

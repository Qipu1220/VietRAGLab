"""Rerank stage handlers."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import time
from pathlib import Path

from ..artifacts import RunArtifact, load_artifact, save_artifact
from ..metrics import evaluate, first_gold_rank, per_query_metric
from ..observability import attach_execution_log, log_event
from ..rerank import (
    DEFAULT_MODELS,
    EXPERIMENT_LABELS,
    RoundRobinCohereReranker,
    create_reranker,
    load_api_key,
    load_api_keys,
    release_model_resources,
    rerank_by_query,
)
from ..significance import paired_bootstrap
from .common import _output_dir, _save_json, _save_ranks


def _rerank(args: argparse.Namespace) -> None:
    source = Path(args.run_dir)
    source_artifact = source / "artifact.json.gz"
    artifact = load_artifact(str(source_artifact))
    if max(args.ks) > min(len(row) for row in artifact.rankings):
        raise ValueError("requested metric cutoff exceeds exported candidate depth")
    backend = getattr(args, "backend", "cohere")
    selected_model = args.model or DEFAULT_MODELS[backend]
    label = EXPERIMENT_LABELS[backend]
    default_label = selected_model.replace("/", "__") if backend == "cohere" else label
    default_name = f"{default_label}-top{args.top_k}"
    default_output = source / "rerank" / default_name
    output = _output_dir(args.output_dir or str(default_output), force=args.force)
    source_artifact_sha256 = hashlib.sha256(source_artifact.read_bytes()).hexdigest()
    checkpoint_path = output / "checkpoint.jsonl"
    checkpoint_header = {
        "version": 1, "source_artifact_sha256": source_artifact_sha256,
        "backend": backend, "model": selected_model, "top_k": args.top_k,
        "window_words": args.window_words, "window_overlap": args.window_overlap,
        "max_windows": args.max_windows,
    }
    resume_rankings: list[list[int]] = []
    resume_scores: list[list[float]] = []
    resume_window_count = 0
    checkpoint_rebound = False
    if checkpoint_path.exists():
        lines = checkpoint_path.read_text(encoding="utf-8").splitlines()
        stored_header = json.loads(lines[0]) if lines else None
        if stored_header != checkpoint_header:
            rebound_header = dict(stored_header or {})
            rebound_header["source_artifact_sha256"] = source_artifact_sha256
            if rebound_header != checkpoint_header:
                raise ValueError(f"rerank checkpoint configuration mismatch: {checkpoint_path}")
            # A retrieval artifact rewrite may change only byte-level provenance
            # (for example created_at/gzip metadata). Reuse paid rerank rows only
            # when every saved top-k candidate set and untouched tail exactly
            # matches the new source artifact.
            for index, line in enumerate(lines[1:]):
                try:
                    row = json.loads(line)
                except json.JSONDecodeError:
                    break
                if index >= len(artifact.qids) or row.get("query_index") != index or row.get("qid") != artifact.qids[index]:
                    raise ValueError(f"rerank checkpoint cannot be rebound at query {index}")
                ranking = [int(value) for value in row.get("ranking") or []]
                source_ranking = artifact.rankings[index]
                top_k = min(args.top_k, len(source_ranking))
                if (
                    len(ranking) != len(source_ranking)
                    or set(ranking[:top_k]) != set(source_ranking[:top_k])
                    or ranking[top_k:] != source_ranking[top_k:]
                ):
                    raise ValueError(
                        f"rerank checkpoint candidate set/order changed at query {index}; refusing paid-result reuse"
                    )
            checkpoint_path.write_text(
                "\n".join([
                    json.dumps(checkpoint_header, ensure_ascii=False, sort_keys=True),
                    *lines[1:],
                ]) + "\n",
                encoding="utf-8",
            )
            checkpoint_rebound = True
        for line in lines[1:]:
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                break
            index = len(resume_rankings)
            if index >= len(artifact.qids) or row.get("query_index") != index or row.get("qid") != artifact.qids[index]:
                raise ValueError(f"non-contiguous rerank checkpoint at query {index}")
            ranking = [int(value) for value in row["ranking"]]
            row_scores = [float(value) for value in row["scores"]]
            if len(ranking) != len(artifact.rankings[index]) or len(row_scores) != len(ranking):
                raise ValueError(f"invalid rerank checkpoint row at query {index}")
            resume_rankings.append(ranking)
            resume_scores.append(row_scores)
            resume_window_count += int(row.get("candidate_windows", 0))
    else:
        checkpoint_path.write_text(
            json.dumps(checkpoint_header, ensure_ascii=False, sort_keys=True) + "\n",
            encoding="utf-8",
        )
    attach_execution_log(output)
    if checkpoint_rebound:
        log_event(
            "rerank.checkpoint_rebound",
            source_artifact_sha256=source_artifact_sha256,
            reused_rows=len(resume_rankings),
            validation="same qids, top-k candidate sets, and untouched ranking tails",
        )
    log_event(
        "rerank.input_validation.succeeded", run_dir=str(source),
        num_queries=len(artifact.questions), candidate_depth=min(map(len, artifact.rankings), default=0),
    )

    def log_key_event(event: str, fields: dict[str, object]) -> None:
        log_event(f"rerank.key.{event}", backend=backend, model=selected_model, **fields)

    retry_options = {
        "max_rate_limit_retries": getattr(args, "max_rate_limit_retries", 12),
        "rate_limit_backoff_seconds": getattr(args, "rate_limit_backoff_seconds", 2.0),
        "rate_limit_max_backoff_seconds": getattr(args, "rate_limit_max_backoff_seconds", 60.0),
    }
    loading = time.perf_counter()
    if backend == "cohere":
        api_key_env = getattr(args, "api_key_env", None)
        if api_key_env:
            keys = [load_api_key(env_name=api_key_env, env_file=getattr(args, "env_file", ".env"))]
        else:
            keys = load_api_keys(getattr(args, "api_keys_file", "secrets/cohere.txt"))
        scorer = RoundRobinCohereReranker(
            api_keys=keys, model=selected_model, on_event=log_key_event,
            max_transient_retries=getattr(args, "max_transient_retries", 8),
            **retry_options,
        )
        reranker_metadata = {
            "backend": backend, "name": label, "model": selected_model,
            "key_count": len(keys),
            "key_strategy": "single_key" if len(keys) == 1 else "round_robin_per_query",
            "max_length": None, "truncation": "Cohere API/window policy",
        }
    else:
        scorer, reranker_metadata = create_reranker(
            backend=backend, model=selected_model, revision=getattr(args, "revision", None),
            device=getattr(args, "device", None), dtype=getattr(args, "dtype", "auto"),
            batch_size=getattr(args, "batch_size", 8), max_length=getattr(args, "max_length", 8192),
            instruction=getattr(args, "instruction", None),
        )
    key_count = int(reranker_metadata.get("key_count", 0))
    key_strategy = str(reranker_metadata.get("key_strategy", "local_batches"))
    load_seconds = time.perf_counter() - loading
    log_event("rerank.model.succeeded", duration_seconds=load_seconds, backend=backend, model=selected_model)

    started = time.perf_counter()
    log_event("rerank.scoring.started", top_k=args.top_k, backend=backend, model=selected_model)
    rerank_query_counts = {
        "succeeded": len(resume_rankings),
        "ranking_changed": sum(
            int(saved[:args.top_k] != original[:args.top_k])
            for saved, original in zip(resume_rankings, artifact.rankings)
        ),
    }
    if resume_rankings:
        print(
            f"rerank: resuming {len(resume_rankings)}/{len(artifact.questions)} completed queries",
            flush=True,
        )

    def log_rerank_query(phase: str, fields: dict) -> None:
        if phase == "started":
            fields = {
                **fields,
                "key_count": key_count,
                "key_strategy": key_strategy,
            }
        log_event(f"rerank.query.{phase}", backend=backend, model=selected_model, **fields)
        if phase == "succeeded":
            rerank_query_counts["succeeded"] += 1
            rerank_query_counts["ranking_changed"] += int(fields["ranking_changed"])
            completed = rerank_query_counts["succeeded"]
            if completed == len(artifact.questions) or completed % 10 == 0:
                print(
                    f"rerank: {completed}/{len(artifact.questions)} queries; "
                    f"reordered={rerank_query_counts['ranking_changed']}",
                    flush=True,
                )

    checkpoint_stream = checkpoint_path.open("a", encoding="utf-8")

    def save_rerank_query(
        query_index: int, qid: str, ranking: list[int], row_scores: list[float],
        candidate_windows: int,
    ) -> None:
        checkpoint_stream.write(json.dumps({
            "query_index": query_index, "qid": qid, "ranking": ranking,
            "scores": row_scores, "candidate_windows": candidate_windows,
        }, ensure_ascii=False, separators=(",", ":")) + "\n")
        checkpoint_stream.flush()

    try:
        rankings, scores, pair_count = rerank_by_query(
            artifact, scorer.score_documents, top_k=args.top_k, window_words=args.window_words,
            window_overlap=args.window_overlap, max_windows=args.max_windows,
            on_query_event=log_rerank_query,
            on_query_result=save_rerank_query,
            resume_rankings=resume_rankings, resume_scores=resume_scores,
            resume_window_count=resume_window_count,
        )
    finally:
        checkpoint_stream.close()
        release_model_resources(scorer)
    elapsed = time.perf_counter() - started
    log_event(
        "rerank.scoring.succeeded", duration_seconds=elapsed,
        candidate_windows=pair_count,
        queries_reranked=rerank_query_counts["succeeded"],
        queries_reordered=rerank_query_counts["ranking_changed"],
    )
    metrics = evaluate(rankings, artifact.gold_lists, ks=args.ks, num_docs=len(artifact.contexts))
    reranked = RunArtifact(
        questions=artifact.questions, contexts=artifact.contexts, gold_lists=artifact.gold_lists,
        qids=artifact.qids, rankings=rankings, scores=scores,
        metadata={**artifact.metadata, "reranker_name": label, "reranker_backend": backend,
                  "reranker_model": selected_model, "reranker_top_k": args.top_k,
                  "reranker_window_words": args.window_words,
                  "reranker_window_overlap": args.window_overlap,
                  "reranker_max_windows": args.max_windows,
                  "reranker": reranker_metadata,
                  "source_artifact": str(source_artifact.resolve()),
                  "source_artifact_sha256": source_artifact_sha256},
        doc_ids=artifact.doc_ids,
        original_questions=artifact.original_questions,
        dense_questions=artifact.dense_questions,
    )
    save_artifact(reranked, str(output / "artifact.json.gz"))
    _save_ranks(output / "ranks.json", reranked)
    _save_json(output / "metrics.json", metrics)
    comparisons = {}
    for metric in ("MRR@10", "nDCG@10", "Recall@10", "Recall@20"):
        if int(metric.rsplit("@", 1)[1]) <= min(len(row) for row in artifact.rankings):
            comparisons[metric] = paired_bootstrap(
                per_query_metric(artifact.rankings, artifact.gold_lists, metric, num_docs=len(artifact.contexts)),
                per_query_metric(rankings, artifact.gold_lists, metric, num_docs=len(artifact.contexts)),
                samples=args.bootstrap_samples, seed=args.seed,
            )
    _save_json(output / "comparison.json", comparisons)
    _save_json(output / "timing.json", {
        "model_load_seconds": load_seconds, "rerank_seconds": elapsed,
        "milliseconds_per_query": elapsed * 1000 / len(artifact.questions),
        "candidate_windows": pair_count, "candidate_windows_per_second": pair_count / elapsed,
    })
    with (output / "rank_changes.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=("qid", "before", "after", "improvement"))
        writer.writeheader()
        for qid, before, after, gold in zip(artifact.qids, artifact.rankings, rankings, artifact.gold_lists):
            old, new = first_gold_rank(before, gold), first_gold_rank(after, gold)
            writer.writerow({"qid": qid, "before": old, "after": new, "improvement": old - new if old < float("inf") and new < float("inf") else 0})
    log_event("rerank.artifacts.succeeded", output_dir=str(output), metrics=metrics)
    print(json.dumps({"metrics": metrics, "comparison": comparisons, "output": str(output)}, ensure_ascii=False, indent=2))

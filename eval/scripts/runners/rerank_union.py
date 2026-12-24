#!/usr/bin/env python3
"""Rerank overlapping VlogQA method candidates once per query.

Cohere scores each query/document pair independently. Taking the union of the
top-k candidates across methods avoids paying for the same pair repeatedly; the
scores are then projected back to every source artifact with stable tie order.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import time
from dataclasses import replace
from pathlib import Path

from vietraglab.artifacts import RunArtifact, save_artifact
from vietraglab.evaluation.selection import select_winners, selected_run_paths
from vietraglab.evaluation.verification import verify_rerank, verify_retrieval
from vietraglab.metrics import evaluate, first_gold_rank, per_query_metric
from vietraglab.observability import ExecutionLogger
from vietraglab.rerank import RoundRobinCohereReranker, load_api_keys
from vietraglab.significance import paired_bootstrap

KS = (1, 3, 5, 10, 20, 50, 100)
RERANK_DIR = Path("rerank/rerank-v4.0-pro-top50")


def write_json(path: Path, payload: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def compatible(reference: RunArtifact, candidate: RunArtifact, path: Path) -> None:
    fields = (
        "questions", "contexts", "gold_lists", "qids", "doc_ids",
        "original_questions", "dense_questions",
    )
    for field in fields:
        if getattr(reference, field) != getattr(candidate, field):
            raise SystemExit(f"incompatible {field}: {path}")
    metadata = candidate.metadata
    if metadata.get("query_mode") != "reformulated" or candidate.dense_questions != candidate.questions:
        raise SystemExit(f"not a shared reformulated-query artifact: {path}")


def load_checkpoint(path: Path, header: dict, query_count: int) -> list[dict]:
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(header, sort_keys=True) + "\n", encoding="utf-8")
        return []
    lines = path.read_text(encoding="utf-8").splitlines()
    if not lines or json.loads(lines[0]) != header:
        raise SystemExit(f"union checkpoint configuration mismatch: {path}")
    rows = []
    for line in lines[1:]:
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            break
        if row.get("query_index") != len(rows) or len(rows) >= query_count:
            raise SystemExit(f"non-contiguous union checkpoint: {path}")
        if len(row.get("documents", [])) != len(row.get("scores", [])):
            raise SystemExit(f"invalid union checkpoint row: {path}")
        if any(not math.isfinite(float(score)) for score in row["scores"]):
            raise SystemExit(f"non-finite union checkpoint scores: {path}")
        rows.append(row)
    # Remove a torn final line before appending; otherwise the next row would
    # be concatenated to malformed JSON and paid scores could not be resumed.
    if len(rows) != len(lines) - 1 or not path.read_bytes().endswith(b"\n"):
        path.write_text("\n".join(lines[:len(rows) + 1]) + "\n", encoding="utf-8")
    return rows


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--runs-dir", type=Path, required=True)
    parser.add_argument("--selection", type=Path, help="Canonical persisted five-metric selection")
    parser.add_argument("--mode", choices=("selected", "all-hybrid"), default="selected")
    parser.add_argument("--api-keys-file", required=True)
    parser.add_argument("--checkpoint", type=Path, required=True)
    parser.add_argument("--model", default="rerank-v4.0-pro")
    parser.add_argument("--top-k", type=int, default=50)
    parser.add_argument("--bootstrap-samples", type=int, default=10_000)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    if args.top_k <= 0:
        raise SystemExit("top-k must be positive")
    if args.mode == "selected":
        if args.selection is None:
            raise SystemExit("selected mode requires --selection")
        selection = json.loads(args.selection.read_text())
        if select_winners(args.runs_dir) != selection:
            raise SystemExit("selection does not match the complete current retrieval matrix")
        run_dirs = selected_run_paths(selection)
    else:
        run_dirs = sorted(args.runs_dir.glob("*hybrid-reformulated"))
        if len(run_dirs) != 15:
            raise SystemExit(f"custom all-hybrid mode requires 15 hybrid methods, found {len(run_dirs)}")
    output_label = Path("rerank") / f"{args.model.replace('/', '__')}-top{args.top_k}"
    pending_dirs = []
    for path in run_dirs:
        if (path / output_label / "artifact.json.gz").exists():
            verify_rerank(path / output_label, path, model=args.model, top_k=args.top_k)
        else:
            pending_dirs.append(path)
    if not pending_dirs:
        print("all selected reranks already verified", flush=True)
        return

    # Keep all selected sources in the checkpoint identity, including completed
    # outputs, so restarting after exporting one method reuses the paid scores.
    sources = {path: verify_retrieval(path) for path in run_dirs}
    reference = next(iter(sources.values()))
    for path, artifact in sources.items():
        compatible(reference, artifact, path)
        if min(map(len, artifact.rankings), default=0) < args.top_k:
            raise SystemExit(f"candidate depth below top-k: {path}")
    source_hashes = {
        path.name: hashlib.sha256((path / "artifact.json.gz").read_bytes()).hexdigest()
        for path in run_dirs
    }
    started = time.perf_counter()
    header = {
        "version": 1,
        "mode": args.mode,
        "model": args.model,
        "top_k": args.top_k,
        "source_hashes": source_hashes,
        "scoring": "shared-query-document-union-v1",
    }
    checkpoint_rows = load_checkpoint(args.checkpoint, header, len(reference.questions))
    keys = []
    scorer = None
    if len(checkpoint_rows) < len(reference.questions):
        keys = load_api_keys(args.api_keys_file)
        scorer = RoundRobinCohereReranker(
            api_keys=keys,
            model=args.model,
            max_rate_limit_retries=60,
            max_transient_retries=8,
            rate_limit_backoff_seconds=30,
            rate_limit_max_backoff_seconds=300,
        )

    with args.checkpoint.open("a", encoding="utf-8") as stream:
        for query_index in range(len(checkpoint_rows), len(reference.questions)):
            documents = list(dict.fromkeys(
                document
                for artifact in sources.values()
                for document in artifact.rankings[query_index][:args.top_k]
            ))
            texts = [reference.contexts[index] for index in documents]
            scores = scorer.score_documents(reference.questions[query_index], texts)
            if len(scores) != len(documents) or any(not math.isfinite(float(score)) for score in scores):
                raise ValueError("union scorer must return one finite score per document")
            row = {"query_index": query_index, "documents": documents, "scores": scores}
            stream.write(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n")
            stream.flush()
            checkpoint_rows.append(row)
            completed = query_index + 1
            if completed % 10 == 0 or completed == len(reference.questions):
                print(
                    f"union rerank: {completed}/{len(reference.questions)} queries; "
                    f"latest_union={len(documents)}",
                    flush=True,
                )

    score_maps = [
        {int(document): float(score) for document, score in zip(row["documents"], row["scores"])}
        for row in checkpoint_rows
    ]
    for run_dir in pending_dirs:
        artifact = sources[run_dir]
        rankings = []
        scores = []
        for query_index, original in enumerate(artifact.rankings):
            head = original[:args.top_k]
            score_map = score_maps[query_index]
            if any(document not in score_map for document in head):
                raise SystemExit(f"union score missing for {run_dir} query {query_index}")
            order = sorted(range(len(head)), key=lambda index: -score_map[head[index]])
            rankings.append([head[index] for index in order] + original[args.top_k:])
            scores.append([score_map[head[index]] for index in order] + artifact.scores[query_index][args.top_k:])

        source_path = run_dir / "artifact.json.gz"
        source_hash = hashlib.sha256(source_path.read_bytes()).hexdigest()
        if source_hash != source_hashes[run_dir.name]:
            raise ValueError(f"source changed during union scoring: {run_dir}; preserve the checkpoint")
        output = run_dir / output_label
        output.mkdir(parents=True, exist_ok=True)
        reranked = replace(
            artifact,
            rankings=rankings,
            scores=scores,
            metadata={
                **artifact.metadata,
                "reranker_name": "cohere",
                "reranker_backend": "cohere",
                "reranker_model": args.model,
                "reranker_top_k": args.top_k,
                "reranker_window_words": 0,
                "reranker_window_overlap": 64,
                "reranker_max_windows": 8,
                "reranker": {
                    "backend": "cohere",
                    "name": "cohere",
                    "model": args.model,
                    "key_count": len(keys) if keys else None,
                    "key_strategy": "round_robin_per_query",
                    "max_length": None,
                    "truncation": "Cohere API/window policy",
                    "shared_union_scoring": True,
                    "shared_union_method_count": len(sources),
                },
                "rerank_selection_mode": args.mode,
                "rerank_selection_manifest": str(args.selection.resolve()) if args.selection else None,
                "source_artifact": str(source_path.resolve()),
                "source_artifact_sha256": source_hash,
            },
        )
        save_artifact(reranked, str(output / "artifact.json.gz"))
        metrics = evaluate(rankings, artifact.gold_lists, ks=KS, num_docs=len(artifact.contexts))
        write_json(output / "metrics.json", metrics)
        doc_ids = artifact.doc_ids or [str(index) for index in range(len(artifact.contexts))]
        write_json(output / "ranks.json", {
            qid: [doc_ids[index] for index in ranking]
            for qid, ranking in zip(artifact.qids, rankings)
        })
        comparisons = {}
        for metric in ("MRR@10", "nDCG@10", "Recall@10", "Recall@20"):
            comparisons[metric] = paired_bootstrap(
                per_query_metric(artifact.rankings, artifact.gold_lists, metric, num_docs=len(artifact.contexts)),
                per_query_metric(rankings, artifact.gold_lists, metric, num_docs=len(artifact.contexts)),
                samples=args.bootstrap_samples,
                seed=args.seed,
            )
        write_json(output / "comparison.json", comparisons)
        with (output / "rank_changes.csv").open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=("qid", "before", "after", "improvement"))
            writer.writeheader()
            for qid, before, after, gold in zip(artifact.qids, artifact.rankings, rankings, artifact.gold_lists):
                old, new = first_gold_rank(before, gold), first_gold_rank(after, gold)
                writer.writerow({
                    "qid": qid,
                    "before": old,
                    "after": new,
                    "improvement": old - new if old < float("inf") and new < float("inf") else 0,
                })
        write_json(output / "timing.json", {
            "union_session_seconds": time.perf_counter() - started,
            "union_checkpoint": str(args.checkpoint),
            "num_queries": len(reference.questions),
            "note": "Current session includes shared scoring or checkpoint reuse; not historical API latency.",
        })
        logger = ExecutionLogger()
        logger.reset("rerank-union")
        logger.attach(output)
        logger.event("rerank.union.exported", source_artifact_sha256=source_hash,
                     selection_mode=args.mode, query_count=len(rankings))
        logger.finish("SUCCEEDED")
        verify_rerank(output, run_dir, model=args.model, top_k=args.top_k)
        print(f"wrote rerank artifacts: {output}", flush=True)


if __name__ == "__main__":
    main()

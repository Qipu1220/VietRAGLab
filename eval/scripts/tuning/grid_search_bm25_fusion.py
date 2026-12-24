#!/usr/bin/env python3
"""Targeted BM25+dense grid for top-50 rerank candidate generation."""

from __future__ import annotations

import argparse
import csv
import json
import time
from itertools import product
from pathlib import Path

import numpy as np

from grid_search_transform_fusion import (
    KS,
    MODEL_NAMES,
    channel_scores,
    fuse_scores,
    metrics_from_top,
    normalize_rows,
    top_k,
)
from vietraglab.artifacts import RunArtifact, save_artifact
from vietraglab.data import load_qa_corpus_dataset
from vietraglab.metrics import evaluate
from vietraglab.retrieval.bm25 import bm25_scores

OBJECTIVES = ("HitRate@50", "Precision@50", "Recall@50")


def config_key(row):
    return tuple(float(row[name]) for name in (
        "raw_weight", "extraction_weight", "anchor_weight",
        "e5_weight", "openai_weight", "aiteamvn_weight", "jina_weight",
    ))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", required=True)
    parser.add_argument("--qa", required=True)
    parser.add_argument("--contexts", required=True)
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--query-cache-dir", default="/app/.cache/vietraglab/embeddings")
    parser.add_argument("--top-dense-per-objective", type=int, default=20)
    parser.add_argument("--fixed-bm25-equal-dense", action="store_true")
    args = parser.parse_args()
    root, output = Path(args.root), Path(args.output_dir)
    output.mkdir(parents=True, exist_ok=True)
    dataset = load_qa_corpus_dataset(
        args.qa, args.contexts, qid_col="id", question_col="question",
        gold_context_ids_col="gold_context_ids", context_id_col="context_id",
        context_text_col="text", context_title_col="title",
    )
    candidates = {}
    if args.fixed_bm25_equal_dense:
        for enabled in product((0, 1), repeat=len(MODEL_NAMES)):
            count = sum(enabled)
            if not count:
                continue
            key = (0.4, 0.3, 0.3, *(value / count for value in enabled))
            candidates[key] = {}
    else:
        dense_rows = []
        for relative in ("grid-search/grid_results.csv", "grid-search-baseline/grid_results.csv"):
            with (root / relative).open(encoding="utf-8") as stream:
                dense_rows.extend(csv.DictReader(stream))
        for objective in OBJECTIVES:
            ranked = sorted(dense_rows, key=lambda row: float(row[objective]), reverse=True)
            for row in ranked[:args.top_dense_per_objective]:
                candidates.setdefault(config_key(row), row)
    print(f"bm25-grid: selected {len(candidates)} unique dense configurations", flush=True)

    usage = json.loads((root / "runs/all-models-mixed-dense/usage.json").read_text())
    query_vectors = {}
    for model, telemetry in zip(MODEL_NAMES, usage["query_embeddings"]):
        path = Path(args.query_cache_dir) / f"{telemetry['cache_key']}.npy"
        if not path.exists():
            raise FileNotFoundError(f"missing cached query embeddings: {path}")
        query_vectors[model] = np.asarray(np.load(path), dtype=np.float32)
    channels_by_model = {}
    transformed_positions = None
    for model in MODEL_NAMES:
        print(f"bm25-grid: computing parent channels for {model}", flush=True)
        channels, positions = channel_scores(root, model, query_vectors[model], dataset.doc_ids)
        channels_by_model[model] = channels
        if transformed_positions is None:
            transformed_positions = positions
        elif not np.array_equal(transformed_positions, positions):
            raise ValueError("models do not share the same transformed source subset")

    print("bm25-grid: computing local BM25 matrix", flush=True)
    lexical = np.asarray(bm25_scores(dataset.questions, dataset.contexts), dtype=np.float32)
    lexical = normalize_rows(lexical)
    gold_mask = np.zeros((len(dataset.questions), len(dataset.contexts)), dtype=bool)
    for query_index, gold in enumerate(dataset.gold_lists):
        gold_mask[query_index, gold] = True
    gold_counts = gold_mask.sum(axis=1)
    alpha_grid = (0.7,) if args.fixed_bm25_equal_dense else tuple(value / 10 for value in range(11))
    rows = []
    best = {}
    best_scores = {}
    started = time.perf_counter()
    total = len(candidates) * len(alpha_grid)
    completed = 0
    for key, source_row in candidates.items():
        representation, model_weights = key[:3], key[3:]
        dense = normalize_rows(fuse_scores(
            channels_by_model, transformed_positions, len(dataset.contexts),
            representation, model_weights,
        ))
        for alpha in alpha_grid:
            fused = alpha * dense + (1.0 - alpha) * lexical
            ranking_matrix = top_k(fused, max(KS))
            metrics = metrics_from_top(ranking_matrix, gold_mask, gold_counts)
            row = {
                "alpha": alpha, **{name: value for name, value in zip((
                    "raw_weight", "extraction_weight", "anchor_weight",
                    "e5_weight", "openai_weight", "aiteamvn_weight", "jina_weight",
                ), key)}, **metrics,
            }
            rows.append(row)
            for objective in OBJECTIVES:
                if objective not in best or metrics[objective] > best[objective]["value"]:
                    best[objective] = {"value": metrics[objective], **row}
                    best_scores[objective] = (fused.copy(), ranking_matrix.copy())
            completed += 1
            if completed % 25 == 0 or completed == total:
                print(f"bm25-grid: {completed}/{total}", flush=True)

    with (output / "grid_results.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    payload = {
        "num_dense_candidates": len(candidates), "num_configurations": total,
        "alpha_grid": alpha_grid, "best_by_candidate_objective": best,
        "elapsed_seconds": time.perf_counter() - started,
    }
    (output / "best_by_candidate_objective.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8",
    )
    for objective, selected in best.items():
        fused, ranking_matrix = best_scores[objective]
        rankings = ranking_matrix.tolist()
        scores = np.take_along_axis(fused, ranking_matrix, axis=1).astype(float).tolist()
        label = objective.lower().replace("@", "")
        run_dir = root / "runs" / f"grid-best-bm25-{label}-candidates"
        run_dir.mkdir(parents=True, exist_ok=True)
        artifact = RunArtifact(
            questions=dataset.questions, contexts=dataset.contexts, gold_lists=dataset.gold_lists,
            qids=dataset.qids, rankings=rankings, scores=scores, doc_ids=dataset.doc_ids,
            original_questions=dataset.questions, dense_questions=dataset.questions,
            metadata={
                "stage": "bm25-grid-export", "dataset": "VixSTORY",
                "candidate_objective": objective, "candidate_k": max(KS),
                "bm25_alpha": selected["alpha"],
                "representation_weights": {name: selected[f"{name}_weight"] for name in ("raw", "extraction", "anchor")},
                "model_weights": {name: selected[f"{name}_weight"] for name in MODEL_NAMES},
            },
        )
        save_artifact(artifact, str(run_dir / "artifact.json.gz"))
        metrics = evaluate(rankings, dataset.gold_lists, ks=KS, num_docs=len(dataset.contexts))
        (run_dir / "metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
        print(f"bm25-grid: exported {objective} to {run_dir}", flush=True)
    print(json.dumps(payload, ensure_ascii=False, indent=2), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

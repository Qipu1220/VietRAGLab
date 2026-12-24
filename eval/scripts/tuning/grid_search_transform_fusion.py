#!/usr/bin/env python3
"""Grid-search mixed transformed-retrieval fusion without re-embedding queries."""

from __future__ import annotations

import argparse
import csv
import json
import math
import time
from itertools import product
from pathlib import Path

import numpy as np

from vietraglab.artifacts import RunArtifact, save_artifact
from vietraglab.data import load_qa_corpus_dataset
from vietraglab.metrics import evaluate
from vietraglab.transformations import load_transformation_index

MODEL_NAMES = ("e5", "openai", "aiteamvn", "jina")
KS = (1, 3, 5, 10, 20, 50, 100)


def simplex_grid(parts: int, units: int, *, first_positive: bool = False) -> list[tuple[float, ...]]:
    values = []
    for raw in product(range(units + 1), repeat=parts):
        if sum(raw) != units or (first_positive and raw[0] == 0):
            continue
        values.append(tuple(value / units for value in raw))
    return values


def normalize_rows(scores: np.ndarray) -> np.ndarray:
    lower = scores.min(axis=1, keepdims=True)
    upper = scores.max(axis=1, keepdims=True)
    span = upper - lower
    return np.divide(
        scores - lower, span, out=np.zeros_like(scores, dtype=np.float32), where=span > 0,
    )


def normalize_finite_rows(scores: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    available = np.isfinite(scores)
    masked = np.where(available, scores, np.nan)
    lower = np.nanmin(masked, axis=1, keepdims=True)
    upper = np.nanmax(masked, axis=1, keepdims=True)
    span = upper - lower
    normalized = np.divide(
        masked - lower, span, out=np.zeros_like(scores, dtype=np.float32), where=span > 0,
    )
    return np.nan_to_num(normalized, nan=0.0), available.any(axis=0)


def pool_records(
    unit_scores: np.ndarray, records, parent_positions: dict[str, int], num_parents: int,
) -> np.ndarray:
    pooled = np.full((unit_scores.shape[0], num_parents), -np.inf, dtype=np.float32)
    for record_index, record in enumerate(records):
        position = parent_positions[record.parent_doc_id]
        np.maximum(pooled[:, position], unit_scores[:, record_index], out=pooled[:, position])
    return pooled


def channel_scores(root: Path, model: str, queries: np.ndarray, doc_ids: list[str]):
    indexes = {
        arm: load_transformation_index(root / "indexes" / f"{model}-{arm}")
        for arm in ("raw", "extraction", "anchors")
    }
    doc_position = {doc_id: index for index, doc_id in enumerate(doc_ids)}
    raw = indexes["raw"]
    raw_units = np.asarray(queries @ raw.embeddings.T, dtype=np.float32)
    raw_scores = np.full((len(queries), len(doc_ids)), -np.inf, dtype=np.float32)
    for record_index, record in enumerate(raw.records):
        position = doc_position[record.parent_doc_id]
        np.maximum(raw_scores[:, position], raw_units[:, record_index], out=raw_scores[:, position])
    del raw_units
    if not np.isfinite(raw_scores).all():
        raise ValueError(f"{model} raw index does not cover the complete corpus")
    transformed_ids = [parent for parent in doc_ids if parent in indexes["extraction"].sources]
    transformed_position = {parent: index for index, parent in enumerate(transformed_ids)}
    transformed_doc_positions = np.asarray([doc_position[parent] for parent in transformed_ids])
    channels = {"raw": (normalize_rows(raw_scores), np.ones(len(doc_ids), dtype=bool))}
    del raw_scores
    for arm in ("extraction", "anchors"):
        index = indexes[arm]
        units = np.asarray(queries @ index.embeddings.T, dtype=np.float32)
        pooled = pool_records(units, index.records, transformed_position, len(transformed_ids))
        del units
        channels[arm] = normalize_finite_rows(pooled)
    return channels, transformed_doc_positions


def top_k(scores: np.ndarray, k: int) -> np.ndarray:
    candidates = np.argpartition(scores, scores.shape[1] - k, axis=1)[:, -k:]
    candidate_scores = np.take_along_axis(scores, candidates, axis=1)
    order = np.lexsort((candidates, -candidate_scores), axis=1)
    return np.take_along_axis(candidates, order, axis=1)


def metrics_from_top(top: np.ndarray, gold_mask: np.ndarray, gold_counts: np.ndarray) -> dict[str, float]:
    hits = gold_mask[np.arange(len(top))[:, None], top]
    cumulative_hits = np.cumsum(hits, axis=1)
    positions = np.arange(1, top.shape[1] + 1, dtype=np.float64)
    discounts = 1.0 / np.log2(positions + 1.0)
    cumulative_dcg = np.cumsum(hits * discounts, axis=1)
    cumulative_ap = np.cumsum((cumulative_hits / positions) * hits, axis=1)
    first_positions = np.where(hits, positions, np.inf)
    result: dict[str, float] = {}
    for k in KS:
        column = k - 1
        counts = cumulative_hits[:, column]
        result[f"HitRate@{k}"] = float(np.mean(counts > 0))
        result[f"Precision@{k}"] = float(np.mean(counts / k))
        result[f"Recall@{k}"] = float(np.mean(counts / gold_counts))
        first = first_positions[:, :k].min(axis=1)
        result[f"MRR@{k}"] = float(np.mean(np.where(np.isfinite(first), 1.0 / first, 0.0)))
        ideal_counts = np.minimum(gold_counts, k)
        ideals = np.asarray([discounts[:count].sum() for count in ideal_counts])
        result[f"nDCG@{k}"] = float(np.mean(cumulative_dcg[:, column] / ideals))
        result[f"MAP@{k}"] = float(np.mean(cumulative_ap[:, column] / ideal_counts))
    return result


def representation_model_scores(
    channel_by_model, transformed_positions, num_documents, representation_weights,
):
    raw_weight, extraction_weight, anchor_weight = representation_weights
    model_scores = []
    for model in MODEL_NAMES:
        channels = channel_by_model[model]
        raw_scores, _ = channels["raw"]
        combined = raw_weight * raw_scores
        available_weight = np.full(num_documents, raw_weight, dtype=np.float32)
        for arm, weight in (("extraction", extraction_weight), ("anchors", anchor_weight)):
            if not weight:
                continue
            arm_scores, arm_available = channels[arm]
            positions = transformed_positions[arm_available]
            combined[:, positions] += weight * arm_scores[:, arm_available]
            available_weight[positions] += weight
        combined /= available_weight
        model_scores.append(normalize_rows(combined))
    return model_scores


def fuse_model_scores(model_scores, model_weights):
    fused = np.zeros_like(model_scores[0])
    for weight, scores in zip(model_weights, model_scores):
        if weight:
            fused += weight * scores
    return fused


def fuse_scores(channel_by_model, transformed_positions, num_documents, representation_weights, model_weights):
    model_scores = representation_model_scores(
        channel_by_model, transformed_positions, num_documents, representation_weights,
    )
    return fuse_model_scores(model_scores, model_weights)


def export_rerank_candidates(root, output, dataset, channel_by_model, transformed_positions):
    selections = json.loads((root / "grid-search-best-by-metric.json").read_text())["best_by_metric"]
    for metric in ("HitRate@50", "Precision@50", "Recall@50"):
        selected = selections[metric]
        representation = tuple(selected["representation"][name] for name in ("raw", "extraction", "anchor"))
        model_weights = tuple(selected["models"][name] for name in MODEL_NAMES)
        fused = fuse_scores(
            channel_by_model, transformed_positions, len(dataset.contexts), representation, model_weights,
        )
        ranking_matrix = top_k(fused, max(KS))
        rankings = ranking_matrix.tolist()
        scores = np.take_along_axis(fused, ranking_matrix, axis=1).astype(float).tolist()
        metrics = evaluate(rankings, dataset.gold_lists, ks=KS, num_docs=len(dataset.contexts))
        label = metric.lower().replace("@", "")
        run_dir = output / f"grid-best-{label}-candidates"
        run_dir.mkdir(parents=True, exist_ok=True)
        artifact = RunArtifact(
            questions=dataset.questions, contexts=dataset.contexts, gold_lists=dataset.gold_lists,
            qids=dataset.qids, rankings=rankings, scores=scores, doc_ids=dataset.doc_ids,
            original_questions=dataset.questions, dense_questions=dataset.questions,
            metadata={
                "stage": "grid-search-export", "dataset": "VixSTORY",
                "candidate_objective": metric, "candidate_k": max(KS),
                "representation_weights": dict(zip(("raw", "extraction", "anchor"), representation)),
                "model_weights": dict(zip(MODEL_NAMES, model_weights)),
                "source_grid": str(root / "grid-search-best-by-metric.json"),
            },
        )
        save_artifact(artifact, str(run_dir / "artifact.json.gz"))
        (run_dir / "metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
        print(f"grid: exported {metric} candidates to {run_dir}", flush=True)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", required=True)
    parser.add_argument("--qa", required=True)
    parser.add_argument("--contexts", required=True)
    parser.add_argument("--query-cache-dir", default="/app/.cache/vietraglab/embeddings")
    parser.add_argument("--output-dir", required=True)
    parser.add_argument(
        "--representation-only", default=None,
        help="Optional raw,extraction,anchor weights for a focused validation run",
    )
    parser.add_argument("--export-rerank-candidates", action="store_true")
    args = parser.parse_args()
    root, output = Path(args.root), Path(args.output_dir)
    output.mkdir(parents=True, exist_ok=True)
    dataset = load_qa_corpus_dataset(
        args.qa, args.contexts, qid_col="id", question_col="question",
        gold_context_ids_col="gold_context_ids", context_id_col="context_id",
        context_text_col="text", context_title_col="title",
    )
    usage = json.loads((root / "runs" / "all-models-mixed-dense" / "usage.json").read_text())
    query_cache = Path(args.query_cache_dir)
    query_vectors = {}
    for model, telemetry in zip(MODEL_NAMES, usage["query_embeddings"]):
        cache_key = telemetry.get("cache_key")
        path = query_cache / f"{cache_key}.npy"
        if not cache_key or not path.exists():
            raise FileNotFoundError(f"missing cached query embeddings for {model}: {path}")
        query_vectors[model] = np.asarray(np.load(path), dtype=np.float32)

    gold_mask = np.zeros((len(dataset.questions), len(dataset.contexts)), dtype=bool)
    for query_index, gold in enumerate(dataset.gold_lists):
        gold_mask[query_index, gold] = True
    gold_counts = gold_mask.sum(axis=1)
    if args.representation_only:
        selected = tuple(float(value) for value in args.representation_only.split(","))
        if len(selected) != 3 or selected[0] <= 0 or any(value < 0 for value in selected) \
                or not math.isclose(sum(selected), 1.0):
            raise ValueError("--representation-only requires three non-negative weights summing to one")
        representation_grid = [selected]
    else:
        representation_grid = simplex_grid(3, 5, first_positive=True)
    model_grid = simplex_grid(4, 4)
    rows = []
    best: dict[str, dict] = {}
    started = time.perf_counter()
    channel_by_model = {}
    transformed_positions = None
    for model in MODEL_NAMES:
        print(f"grid: computing parent channels for {model}", flush=True)
        channels, positions = channel_scores(root, model, query_vectors[model], dataset.doc_ids)
        channel_by_model[model] = channels
        if transformed_positions is None:
            transformed_positions = positions
        elif not np.array_equal(transformed_positions, positions):
            raise ValueError("models do not share the same transformed source subset")

    if args.export_rerank_candidates:
        export_rerank_candidates(root, output, dataset, channel_by_model, transformed_positions)
        return 0

    total = len(representation_grid) * len(model_grid)
    completed = 0
    for representation_weights in representation_grid:
        raw_weight, extraction_weight, anchor_weight = representation_weights
        model_scores = representation_model_scores(
            channel_by_model, transformed_positions, len(dataset.contexts), representation_weights,
        )
        for model_weights in model_grid:
            fused = fuse_model_scores(model_scores, model_weights)
            metrics = metrics_from_top(top_k(fused, max(KS)), gold_mask, gold_counts)
            config = {
                "raw_weight": raw_weight,
                "extraction_weight": extraction_weight,
                "anchor_weight": anchor_weight,
                **{f"{name}_weight": weight for name, weight in zip(MODEL_NAMES, model_weights)},
                "active_models": "+".join(name for name, weight in zip(MODEL_NAMES, model_weights) if weight),
            }
            row = {**config, **metrics}
            rows.append(row)
            for metric, value in metrics.items():
                candidate = {"metric": metric, "value": value, **config}
                current = best.get(metric)
                if current is None or value > current["value"] + 1e-15:
                    best[metric] = candidate
            completed += 1
            if completed % 25 == 0 or completed == total:
                elapsed = time.perf_counter() - started
                print(f"grid: {completed}/{total} configurations ({elapsed:.1f}s)", flush=True)

    fieldnames = list(rows[0])
    with (output / "grid_results.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
    payload = {
        "dataset": "VixSTORY", "num_queries": len(dataset.questions),
        "num_documents": len(dataset.contexts), "num_configurations": total,
        "representation_step": 0.2, "model_step": 0.25,
        "constraints": {"raw_weight_min": 0.2, "weights_sum": 1.0},
        "best_by_metric": best,
        "elapsed_seconds": time.perf_counter() - started,
    }
    (output / "best_by_metric.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8",
    )
    print(json.dumps(payload, ensure_ascii=False, indent=2), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

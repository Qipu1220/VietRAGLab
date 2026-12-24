"""Retrieval metrics from ranked document IDs, including multi-gold qrels."""

from __future__ import annotations

from typing import Dict, Iterable, Sequence

import numpy as np


def _validate_query_counts(rankings: Sequence[Sequence[int]], gold_lists: Sequence[Sequence[int]]) -> None:
    if len(rankings) != len(gold_lists):
        raise ValueError("rankings and gold_lists must have the same query count")
    if not len(rankings):
        raise ValueError("evaluation requires at least one query")


def per_query_metric(
    rankings: Sequence[Sequence[int]],
    gold_lists: Sequence[Sequence[int]],
    name: str,
    *,
    num_docs: int,
) -> np.ndarray:
    _validate_query_counts(rankings, gold_lists)
    family, raw_k = name.rsplit("@", 1)
    k = int(raw_k)
    values = np.zeros(len(rankings), dtype=np.float64)
    for index, (ranking, gold) in enumerate(zip(rankings, gold_lists)):
        positives = set(gold)
        hits = np.asarray([doc in positives for doc in ranking[:k]], dtype=np.float64)
        count = float(hits.sum())
        if family == "Precision":
            values[index] = count / min(k, num_docs)
        elif family == "Recall":
            values[index] = count / len(positives) if positives else 0.0
        elif family == "HitRate":
            values[index] = float(count > 0)
        elif family == "MRR":
            found = np.flatnonzero(hits)
            values[index] = 1.0 / (found[0] + 1) if found.size else 0.0
        elif family == "nDCG":
            discounts = 1.0 / np.log2(np.arange(2, len(hits) + 2))
            dcg = float((hits * discounts).sum())
            ideal_count = min(k, len(positives), num_docs)
            ideal = float((1.0 / np.log2(np.arange(2, ideal_count + 2))).sum())
            values[index] = dcg / ideal if ideal else 0.0
        elif family == "MAP":
            running = np.cumsum(hits)
            positions = np.arange(1, len(hits) + 1)
            values[index] = float(((running / positions) * hits).sum()) / min(k, len(positives))
        else:
            raise ValueError(f"unsupported metric {name!r}")
    return values


def evaluate(
    rankings: Sequence[Sequence[int]],
    gold_lists: Sequence[Sequence[int]],
    *,
    ks: Iterable[int],
    num_docs: int,
) -> Dict[str, float]:
    _validate_query_counts(rankings, gold_lists)
    result: Dict[str, float] = {}
    for k in sorted({int(value) for value in ks if int(value) > 0}):
        for family in ("HitRate", "Precision", "Recall", "MRR", "nDCG", "MAP"):
            name = f"{family}@{k}"
            result[name] = float(per_query_metric(rankings, gold_lists, name, num_docs=num_docs).mean())
    return result


def first_gold_rank(ranking: Sequence[int], gold: Sequence[int]) -> float:
    positives = set(gold)
    for position, doc_id in enumerate(ranking, 1):
        if doc_id in positives:
            return float(position)
    return float("inf")

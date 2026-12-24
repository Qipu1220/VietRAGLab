"""Comparable rank-score fusion across independent retrieval spaces."""

import math

import numpy as np


def minmax_rows(scores: np.ndarray) -> np.ndarray:
    if scores.ndim != 2 or scores.shape[1] == 0:
        raise ValueError("scores must have shape (queries, non-empty corpus)")
    lower, upper = scores.min(axis=1, keepdims=True), scores.max(axis=1, keepdims=True)
    result = np.zeros_like(scores, dtype=np.float64)
    np.divide(scores - lower, upper - lower, out=result, where=(upper - lower) > 0)
    return result


def hybrid_scores(dense: np.ndarray, bm25: np.ndarray, *, alpha: float) -> np.ndarray:
    if dense.shape != bm25.shape:
        raise ValueError("dense and BM25 matrices must have the same shape")
    if not 0 <= alpha <= 1:
        raise ValueError("alpha must be between 0 and 1")
    return alpha * minmax_rows(dense) + (1 - alpha) * minmax_rows(bm25)


def multi_dense_scores(e5: np.ndarray, openai: np.ndarray, *, beta: float) -> np.ndarray:
    if e5.shape != openai.shape:
        raise ValueError("E5 and OpenAI matrices must have the same shape after doc_id alignment")
    if not 0 <= beta <= 1:
        raise ValueError("beta must be between 0 and 1")
    return beta * minmax_rows(e5) + (1 - beta) * minmax_rows(openai)


def weighted_multi_dense_scores(
    branches: list[np.ndarray], *, weights: list[float]
) -> np.ndarray:
    """Fuse any number of aligned score spaces after per-branch normalization."""
    if len(branches) < 2:
        raise ValueError("multi-vector retrieval requires at least two dense branches")
    if len(branches) != len(weights):
        raise ValueError("dense branch and weight counts must match")
    if any(not math.isfinite(weight) or weight < 0 for weight in weights):
        raise ValueError("dense weights must be finite and non-negative")
    total = sum(weights)
    if total <= 0:
        raise ValueError("dense weights must have a positive sum")
    shape = branches[0].shape
    if any(branch.shape != shape for branch in branches):
        raise ValueError("dense matrices must have the same shape after doc_id alignment")
    normalized_weights = [weight / total for weight in weights]
    result = np.zeros(shape, dtype=np.float64)
    for weight, branch in zip(normalized_weights, branches):
        result += weight * minmax_rows(branch)
    return result


def weighted_multi_hybrid_scores(
    branches: list[np.ndarray], bm25: np.ndarray, *, weights: list[float], alpha: float
) -> np.ndarray:
    dense = weighted_multi_dense_scores(branches, weights=weights)
    if dense.shape != bm25.shape:
        raise ValueError("multi-dense and BM25 matrices must have the same shape")
    if not math.isfinite(alpha) or not 0 <= alpha <= 1:
        raise ValueError("alpha must be finite and between 0 and 1")
    # Deliberately do not normalize the already-fused dense score again.
    return alpha * dense + (1 - alpha) * minmax_rows(bm25)


def multi_hybrid_scores(e5: np.ndarray, openai: np.ndarray, bm25: np.ndarray, *,
                        alpha: float, beta: float) -> np.ndarray:
    return weighted_multi_hybrid_scores(
        [e5, openai], bm25, weights=[beta, 1 - beta], alpha=alpha,
    )

"""Stable top-k extraction from score matrices."""

from typing import List

import numpy as np


def rankings_from_scores(scores: np.ndarray, top_k: int) -> tuple[List[List[int]], List[List[float]]]:
    if scores.ndim != 2 or scores.shape[1] == 0:
        raise ValueError("scores must have shape (queries, non-empty corpus)")
    k = min(max(top_k, 1), scores.shape[1])
    ids = np.argsort(-scores, axis=1, kind="mergesort")[:, :k]
    rows = np.arange(scores.shape[0])[:, None]
    return ids.astype(int).tolist(), scores[rows, ids].astype(float).tolist()

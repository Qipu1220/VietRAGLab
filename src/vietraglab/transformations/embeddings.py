"""Deterministic offline embedding backend for smoke tests only."""

from __future__ import annotations

import hashlib

import numpy as np


def encode_mock(texts: list[str], *, dimension: int = 32) -> np.ndarray:
    if dimension <= 0 or not texts or any(not text.strip() for text in texts):
        raise ValueError("mock embedding requires non-empty texts and a positive dimension")
    vectors = np.zeros((len(texts), dimension), dtype=np.float32)
    for row, text in enumerate(texts):
        for token in text.lower().split():
            digest = hashlib.sha256(token.encode("utf-8")).digest()
            index = int.from_bytes(digest[:4], "big") % dimension
            sign = 1.0 if digest[4] & 1 else -1.0
            vectors[row, index] += sign
        norm = float(np.linalg.norm(vectors[row]))
        if norm == 0:
            vectors[row, 0] = 1.0
        else:
            vectors[row] /= norm
    return vectors


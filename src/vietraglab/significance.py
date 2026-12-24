"""Paired bootstrap comparison for retrieval experiments."""

from __future__ import annotations

from typing import Dict, Sequence

import numpy as np


def paired_bootstrap(
    baseline: Sequence[float], treatment: Sequence[float], *, samples: int, seed: int
) -> Dict[str, float | int]:
    before, after = np.asarray(baseline, dtype=float), np.asarray(treatment, dtype=float)
    if before.shape != after.shape or before.ndim != 1 or not len(before):
        raise ValueError("paired bootstrap needs two equal, non-empty 1-D arrays")
    if samples <= 0:
        raise ValueError("samples must be positive")
    delta = after - before
    rng = np.random.default_rng(seed)
    draws = np.empty(samples, dtype=float)
    batch = max(1, min(samples, 1_000_000 // len(delta)))
    for start in range(0, samples, batch):
        end = min(samples, start + batch)
        indices = rng.integers(0, len(delta), size=(end - start, len(delta)))
        draws[start:end] = delta[indices].mean(axis=1)
    p_left = (np.count_nonzero(draws <= 0) + 1) / (samples + 1)
    p_right = (np.count_nonzero(draws >= 0) + 1) / (samples + 1)
    return {
        "n_queries": int(len(delta)),
        "baseline": float(before.mean()),
        "treatment": float(after.mean()),
        "delta": float(delta.mean()),
        "ci95_low": float(np.quantile(draws, 0.025)),
        "ci95_high": float(np.quantile(draws, 0.975)),
        "p_value_two_sided": float(min(1.0, 2 * min(p_left, p_right))),
        "bootstrap_samples": samples,
        "seed": seed,
    }

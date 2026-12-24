"""Vectorized fusion when every channel already has identical unique parents."""

import numpy as np


def aligned_parent_channels(channels, weights, normalize_available_weights, normalize):
    """Return None for the general alignment path, preserving its full contract."""
    parents, first = next(iter(channels.values()))
    if len(set(parents)) != len(parents) or first.ndim != 2:
        return None
    shape = (first.shape[0], len(parents))
    if any(ids != parents or values.ndim != 2 or values.shape != shape
           for ids, values in channels.values()):
        return None
    result = np.full(shape, -np.inf, dtype=np.float64)
    totals = np.zeros(shape, dtype=np.float64)
    weights = dict(weights or {})
    for name, (_, raw) in channels.items():
        weight = float(weights.get(name, 1.0))
        if weight < 0:
            raise ValueError("channel weights cannot be negative")
        if weight == 0:
            continue
        normalized = normalize(raw)
        available = np.isfinite(normalized)
        values = normalized * weight
        result = np.where(available, np.where(np.isfinite(result), result + values, values), result)
        totals[available] += weight
    if normalize_available_weights:
        available = totals > 0
        result[available] /= totals[available]
    return list(parents), result

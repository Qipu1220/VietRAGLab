"""Immutable exhaustive parent scores for quality-only fusion sweeps."""

import hashlib
import json
import os
import tempfile
from pathlib import Path

import numpy as np

from .campaign_progress import WriterLock, atomic_json


def digest(path):
    value = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            value.update(block)
    return value.hexdigest()


class ScoreCache:
    """Cache complete score rows, never only top-k candidates.

    Callers must supply ordered query/parent identity and exact source hashes.
    This cache is not permitted in search-latency measurements.
    """

    def __init__(self, directory):
        self.directory = Path(directory)
        self.directory.mkdir(parents=True, exist_ok=True)

    def get_or_build(self, identity, shape, compute, progress=lambda done, total: None):
        identity = {"schema_version": 1, **identity, "shape": list(shape)}
        key = hashlib.sha256(json.dumps(identity, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
        folder = self.directory / key
        folder.mkdir(exist_ok=True)
        with WriterLock(folder):
            array, header = folder / "scores.npy", folder / "metadata.json"
            if header.exists():
                metadata = json.loads(header.read_text())
                if metadata["identity"] != identity or metadata["array_sha256"] != digest(array):
                    raise ValueError("score cache identity/hash mismatch; preserve invalid evidence")
                scores = np.load(array, mmap_mode="r", allow_pickle=False)
                if scores.shape != tuple(shape) or str(scores.dtype) != metadata["dtype"]:
                    raise ValueError("score cache shape/dtype mismatch")
                return scores, {"key": key, "cache_hit": True, "path": str(array),
                                "array_sha256": metadata["array_sha256"]}
            first = np.asarray(compute(0)).reshape(-1)
            if first.shape != (shape[1],) or np.isnan(first).any() or np.isposinf(first).any():
                raise ValueError("invalid parent score row")
            with tempfile.NamedTemporaryFile(dir=folder, suffix=".npy", delete=False) as stream:
                temporary = Path(stream.name)
            try:
                scores = np.lib.format.open_memmap(temporary, mode="w+", dtype=first.dtype, shape=tuple(shape))
                scores[0] = first
                progress(1, shape[0])
                for i in range(1, shape[0]):
                    row = np.asarray(compute(i)).reshape(-1)
                    if row.shape != first.shape or row.dtype != first.dtype or np.isnan(row).any() or np.isposinf(row).any():
                        raise ValueError("invalid parent score row")
                    scores[i] = row
                    progress(i + 1, shape[0])
                scores.flush()
                del scores
                with temporary.open("rb") as stream:
                    os.fsync(stream.fileno())
                temporary.replace(array)
                metadata = {"identity": identity, "dtype": str(first.dtype), "array_sha256": digest(array)}
                atomic_json(header, metadata)
            finally:
                temporary.unlink(missing_ok=True)
            return np.load(array, mmap_mode="r", allow_pickle=False), {
                "key": key, "cache_hit": False, "path": str(array), "array_sha256": metadata["array_sha256"]}

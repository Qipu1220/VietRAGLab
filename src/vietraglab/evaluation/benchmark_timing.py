"""Measured query distributions; batch amortization is never called latency."""

import math
import os
import platform
import time
from collections.abc import Callable, Sequence

import numpy as np


def environment() -> dict:
    return {"platform": platform.platform(), "processor": platform.processor(),
            "machine": platform.machine(), "logical_cpu_count": os.cpu_count(),
            "python": platform.python_version(), "numpy": np.__version__,
            "thread_environment": {k: os.environ.get(k) for k in (
                "OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS")}}


def benchmark_queries(
    search: Callable[[int], object], qids: Sequence[str], *,
    repeats: int = 3, warmup_queries: int = 10, seed: int = 42,
    synchronize: Callable[[], None] = lambda: None,
    checkpoint=None, progress: Callable[[int, int], None] = lambda done, total: None,
) -> tuple[list, dict, list[dict]]:
    """Time real sequential calls; the caller defines and records the boundary.

    Cached-vector search callers exclude inference. Live callers must include
    query encoding/reformulation and supply device synchronization when needed.
    No result cache is permitted in the callback. Warmup is outside measurements.
    """
    if not qids or repeats <= 0 or warmup_queries < 0:
        raise ValueError("non-empty queries, positive repeats and non-negative warmup required")
    saved = checkpoint.load() if checkpoint is not None else []
    reused_samples = len(saved)
    total = repeats * len(qids)
    if len(saved) > total:
        raise ValueError("checkpoint contains more samples than the protocol")
    progress(len(saved), total)
    # Re-warm each resumed process, but never redo a completed measurement.
    if len(saved) < total:
        for i in range(warmup_queries):
            search(i % len(qids))
    synchronize()
    rng = np.random.default_rng(seed)
    results = [None] * len(qids)
    samples = []
    started = time.perf_counter()
    for repeat in range(repeats):
        for index in rng.permutation(len(qids)):
            index = int(index)
            active_started = time.perf_counter()
            if len(samples) < len(saved):
                record = saved[len(samples)]
                if record["index"] != index or record["repeat"] != repeat or record["qid"] != str(qids[index]):
                    raise ValueError("checkpoint query order does not match the protocol")
                result = tuple(record["result"])
                seconds = record["seconds"]
                if not math.isfinite(record["active_seconds"]) or record["active_seconds"] < seconds:
                    raise ValueError("checkpoint has invalid active duration")
            else:
                synchronize()
                before = time.perf_counter()
                result = search(index)
                synchronize()
                seconds = time.perf_counter() - before
            if not math.isfinite(seconds) or seconds <= 0:
                raise ValueError("query timer returned an invalid duration")
            if repeat == 0:
                results[index] = result
            elif result != results[index]:
                raise ValueError("repeated cached search changed its ranking or scores")
            if len(samples) >= len(saved) and checkpoint is not None:
                record = {"index": index, "qid": str(qids[index]), "repeat": repeat,
                          "seconds": seconds, "active_seconds": time.perf_counter() - active_started,
                          "result": result}
                # Persistence/progress overhead stays outside the query timer.
                checkpoint.append(len(samples), record)
                saved.append(record)
            samples.append({"qid": str(qids[index]), "repeat": repeat,
                            "seconds": seconds})
            if len(samples) > reused_samples:
                progress(len(samples), total)
    wall = time.perf_counter() - started
    if checkpoint is not None:
        wall = sum(row["active_seconds"] for row in saved)
    durations = np.asarray([s["seconds"] for s in samples])
    return results, {
        "schema_version": 2, "num_queries": len(qids), "sample_count": len(samples),
        "repeats": repeats, "warmup_queries": warmup_queries, "seed": seed,
        "concurrency": 1, "request_batch_size": 1, "measured_wall_seconds": wall,
        "query_time_sum_seconds": float(durations.sum()),
        "latency_ms_mean": float(durations.mean() * 1000),
        **{f"latency_ms_p{p}": float(np.percentile(durations, p) * 1000) for p in (50, 95, 99)},
        "throughput_queries_per_second": len(samples) / wall,
        "environment": environment(),
        "resumed_sample_count": reused_samples,
        "wall_time_boundary": "sum of active query iterations; excludes checkpoint/progress IO, warmup and interruption gaps" if checkpoint is not None else "uninterrupted query loop",
    }, samples

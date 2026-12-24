"""Qdrant-backed parent-group retrieval for transformed corpus units."""

from __future__ import annotations

import hashlib
import heapq
import json
import os
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Iterable, Mapping, Sequence

import numpy as np

from .retrieval import TransformationIndex

ParentScoreRows = list[dict[str, float]]


def _qdrant_imports():
    try:
        from qdrant_client import QdrantClient, models
    except ImportError as exc:  # pragma: no cover - depends on optional install
        raise RuntimeError("Qdrant retrieval requires: uv sync --extra qdrant") from exc
    return QdrantClient, models


def _client(url: str, grpc_port: int, *, timeout: int = 120):
    QdrantClient, _ = _qdrant_imports()
    return QdrantClient(
        url=url,
        grpc_port=grpc_port,
        prefer_grpc=True,
        timeout=timeout,
        pool_size=64,
    )


def transformation_collection_name(index: TransformationIndex, *, prefix: str = "vietraglab") -> str:
    identity = {
        "dataset": index.metadata.get("dataset"),
        "arm": index.metadata.get("arm"),
        "model": index.metadata.get("model_name"),
        "source": index.metadata.get("source_fingerprint"),
        "transform": index.metadata.get("transform_fingerprint"),
        "dimension": int(index.embeddings.shape[1]),
        "records": len(index.records),
    }
    digest = hashlib.sha256(
        json.dumps(identity, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()[:20]
    dataset = str(identity["dataset"] or "dataset").lower().replace("_", "-")
    arm = str(identity["arm"] or "units").lower().replace("_", "-")
    return f"{prefix}-{dataset}-{arm}-{digest}"


def ensure_qdrant_collection(
    index: TransformationIndex,
    *,
    url: str,
    grpc_port: int,
    collection_prefix: str = "vietraglab",
    upload_batch_size: int = 256,
    upload_parallel: int = 1,
    require_hnsw_index: bool = True,
) -> str:
    """Create or validate a Qdrant collection for one immutable transform index."""
    _, models = _qdrant_imports()
    client = _client(url, grpc_port)
    name = transformation_collection_name(index, prefix=collection_prefix)
    expected = len(index.records)
    if client.collection_exists(name):
        info = client.get_collection(name)
        if int(info.points_count or 0) == expected:
            if require_hnsw_index:
                _wait_until_indexed(client, name, expected)
            return name
        # A deterministic collection with the wrong count is an interrupted
        # upload, not a different corpus. Recreate it before retrying.
        client.delete_collection(name, timeout=120)

    client.create_collection(
        collection_name=name,
        vectors_config=models.VectorParams(
            size=int(index.embeddings.shape[1]),
            distance=models.Distance.COSINE,
            on_disk=False,
        ),
        hnsw_config=models.HnswConfigDiff(m=16, ef_construct=128),
        optimizers_config=models.OptimizersConfigDiff(indexing_threshold=1000),
        on_disk_payload=True,
        metadata={
            "source_fingerprint": str(index.metadata.get("source_fingerprint") or ""),
            "transform_fingerprint": str(index.metadata.get("transform_fingerprint") or ""),
            "model_name": str(index.metadata.get("model_name") or ""),
            "arm": str(index.metadata.get("arm") or ""),
        },
    )
    client.create_payload_index(
        collection_name=name,
        field_name="parent_doc_id",
        field_schema=models.PayloadSchemaType.KEYWORD,
        wait=True,
    )
    payload = (
        {"parent_doc_id": record.parent_doc_id, "record_index": position}
        for position, record in enumerate(index.records)
    )
    client.upload_collection(
        collection_name=name,
        vectors=np.asarray(index.embeddings, dtype=np.float32),
        payload=payload,
        ids=range(expected),
        batch_size=upload_batch_size,
        parallel=upload_parallel,
        wait=True,
    )
    info = client.get_collection(name)
    if int(info.points_count or 0) != expected:
        raise RuntimeError(f"Qdrant upload for {name!r} is incomplete: {info.points_count}/{expected}")
    if require_hnsw_index:
        _wait_until_indexed(client, name, expected)
    return name


def _wait_until_indexed(client, collection_name: str, expected: int, timeout: int = 1800) -> None:
    """Avoid accidentally full-scanning a collection while HNSW is still building."""
    if expected < 1000:
        return
    deadline = time.monotonic() + timeout
    while True:
        info = client.get_collection(collection_name)
        indexed = int(info.indexed_vectors_count or 0)
        if indexed >= int(expected * 0.95):
            return
        if time.monotonic() >= deadline:
            raise TimeoutError(
                f"Qdrant HNSW index {collection_name!r} did not become ready: {indexed}/{expected} vectors"
            )
        time.sleep(2)


def _cache_key(collection: str, vectors: np.ndarray, *, limit: int, exact: bool, hnsw_ef: int) -> str:
    digest = hashlib.sha256()
    digest.update(collection.encode("utf-8"))
    digest.update(np.ascontiguousarray(vectors, dtype=np.float32).view(np.uint8))
    digest.update(f"{limit}:{int(exact)}:{hnsw_ef}:v1".encode("ascii"))
    return digest.hexdigest()


def _load_cached_rows(path: Path, parent_ids: Sequence[str]) -> ParentScoreRows:
    parent_by_position = list(parent_ids)
    with np.load(path) as cached:
        positions = cached["positions"]
        scores = cached["scores"]
    rows: ParentScoreRows = []
    for position_row, score_row in zip(positions, scores):
        rows.append({
            parent_by_position[int(position)]: float(score)
            for position, score in zip(position_row, score_row)
            if int(position) >= 0
        })
    return rows


def _save_cached_rows(path: Path, rows: ParentScoreRows, parent_ids: Sequence[str], limit: int) -> None:
    positions = np.full((len(rows), limit), -1, dtype=np.int32)
    scores = np.full((len(rows), limit), -np.inf, dtype=np.float32)
    parent_position = {parent: position for position, parent in enumerate(parent_ids)}
    for row_index, row in enumerate(rows):
        for column, (parent, score) in enumerate(row.items()):
            if column >= limit:
                break
            positions[row_index, column] = parent_position[parent]
            scores[row_index, column] = score
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, suffix=".npz", delete=False) as stream:
        temporary = Path(stream.name)
    try:
        np.savez(temporary, positions=positions, scores=scores)
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def qdrant_parent_scores(
    index: TransformationIndex,
    query_vectors: np.ndarray,
    *,
    url: str,
    grpc_port: int,
    limit: int,
    workers: int = 16,
    hnsw_ef: int = 128,
    exact: bool = False,
    cache_dir: str | Path | None = None,
    collection_prefix: str = "vietraglab",
) -> ParentScoreRows:
    """Retrieve top parent groups; each group score is its best transform unit."""
    if limit <= 0 or workers <= 0 or hnsw_ef <= 0:
        raise ValueError("Qdrant limit, workers and hnsw_ef must be positive")
    vectors = np.asarray(query_vectors, dtype=np.float32)
    collection = ensure_qdrant_collection(
        index,
        url=url,
        grpc_port=grpc_port,
        collection_prefix=collection_prefix,
        require_hnsw_index=not exact,
    )
    parent_ids = list(index.sources)
    cache_path = None
    if cache_dir:
        cache_path = Path(cache_dir) / f"{_cache_key(collection, vectors, limit=limit, exact=exact, hnsw_ef=hnsw_ef)}.npz"
        if cache_path.exists():
            return _load_cached_rows(cache_path, parent_ids)

    _, models = _qdrant_imports()
    thread_local: dict[int, object] = {}

    def search(item: tuple[int, np.ndarray]) -> tuple[int, dict[str, float]]:
        import threading

        thread_id = threading.get_ident()
        client = thread_local.get(thread_id)
        if client is None:
            client = _client(url, grpc_port)
            thread_local[thread_id] = client
        query_index, vector = item
        result = client.query_points_groups(
            collection_name=collection,
            query=vector,
            group_by="parent_doc_id",
            limit=min(limit, len(parent_ids)),
            group_size=1,
            with_payload=False,
            with_vectors=False,
            search_params=models.SearchParams(hnsw_ef=hnsw_ef, exact=exact),
        )
        row = {
            str(group.id): float(group.hits[0].score)
            for group in result.groups
            if group.hits
        }
        return query_index, row

    rows: ParentScoreRows = [{} for _ in range(len(vectors))]
    with ThreadPoolExecutor(max_workers=workers) as executor:
        for query_index, row in executor.map(search, enumerate(vectors), chunksize=1):
            rows[query_index] = row
    if cache_path is not None:
        _save_cached_rows(cache_path, rows, parent_ids, limit)
    return rows


def _normalized(row: Mapping[str, float]) -> dict[str, float]:
    if not row:
        return {}
    lower, upper = min(row.values()), max(row.values())
    if upper == lower:
        return {parent: 0.0 for parent in row}
    scale = upper - lower
    return {parent: (score - lower) / scale for parent, score in row.items()}


def fuse_parent_score_rows(
    channels: Sequence[ParentScoreRows],
    *,
    weights: Sequence[float],
    limit: int,
    parent_order: Iterable[str],
) -> ParentScoreRows:
    """Min-max normalize and fuse bounded parent candidate rows."""
    if not channels or len(channels) != len(weights):
        raise ValueError("Qdrant channels and weights must have the same non-zero length")
    if any(weight < 0 or not np.isfinite(weight) for weight in weights) or sum(weights) <= 0:
        raise ValueError("Qdrant fusion weights must be finite, non-negative and sum above zero")
    query_count = len(channels[0])
    if any(len(channel) != query_count for channel in channels):
        raise ValueError("Qdrant channels must contain the same query count")
    normalized_weights = [weight / sum(weights) for weight in weights]
    order = {parent: position for position, parent in enumerate(parent_order)}
    output: ParentScoreRows = []
    for query_index in range(query_count):
        fused: dict[str, float] = {}
        for channel, weight in zip(channels, normalized_weights):
            if weight == 0:
                continue
            for parent, score in _normalized(channel[query_index]).items():
                fused[parent] = fused.get(parent, 0.0) + weight * score
        best = heapq.nsmallest(
            min(limit, len(fused)),
            fused.items(),
            key=lambda item: (-item[1], order.get(item[0], len(order))),
        )
        output.append(dict(best))
    return output

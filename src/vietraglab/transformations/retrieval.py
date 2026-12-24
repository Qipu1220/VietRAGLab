"""Parent-aware retrieval for extraction and anchor records."""

from __future__ import annotations

import gzip
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable, Mapping

import numpy as np

from .models import IndexRecord, SourceDocument, SourceReference


@dataclass(frozen=True)
class TransformationIndex:
    records: tuple[IndexRecord, ...]
    embeddings: np.ndarray
    sources: Mapping[str, SourceDocument]
    metadata: Mapping[str, Any]

    def __post_init__(self) -> None:
        if self.embeddings.ndim != 2 or self.embeddings.shape[0] != len(self.records):
            raise ValueError("transformation index embeddings do not match index records")
        if not np.isfinite(self.embeddings).all():
            raise ValueError("transformation index contains non-finite embeddings")
        for record in self.records:
            if record.parent_doc_id not in self.sources:
                raise ValueError(f"index record points to unknown parent {record.parent_doc_id!r}")
            if record.source_hash != self.sources[record.parent_doc_id].source_hash:
                raise ValueError("index record source hash does not match source catalog")
            for ref in record.evidence_refs:
                ref.validate(self.sources[record.parent_doc_id])


@dataclass(frozen=True)
class ParentResult:
    parent_doc_id: str
    score: float
    channels: tuple[str, ...]
    records: tuple[IndexRecord, ...]
    evidence: tuple[tuple[SourceReference, str], ...]


def _parent_order(records: Iterable[IndexRecord], source_order: Iterable[str] | None = None) -> list[str]:
    seen: set[str] = set()
    ordered: list[str] = []
    for parent in source_order or ():
        if parent not in seen:
            seen.add(parent)
            ordered.append(parent)
    for record in records:
        if record.parent_doc_id not in seen:
            seen.add(record.parent_doc_id)
            ordered.append(record.parent_doc_id)
    return ordered


def max_pool_parent_scores(
    unit_scores: np.ndarray,
    records: Iterable[IndexRecord],
    *,
    source_order: Iterable[str] | None = None,
) -> tuple[list[str], np.ndarray, dict[str, list[int]]]:
    """Max-pool every unit to its parent before top-k/fusion.

    The initial score is ``-inf`` so negative cosine scores remain negative;
    using zero would incorrectly make a missing parent look better.
    """
    scores = np.asarray(unit_scores, dtype=np.float64)
    record_list = list(records)
    if scores.ndim != 2 or scores.shape[1] != len(record_list):
        raise ValueError("unit scores must have shape (queries, number of index records)")
    parents = _parent_order(record_list, source_order)
    positions = {parent: index for index, parent in enumerate(parents)}
    pooled = np.full((scores.shape[0], len(parents)), -np.inf, dtype=np.float64)
    record_positions: dict[str, list[int]] = {parent: [] for parent in parents}
    for record_index, record in enumerate(record_list):
        parent_index = positions[record.parent_doc_id]
        pooled[:, parent_index] = np.maximum(pooled[:, parent_index], scores[:, record_index])
        record_positions[record.parent_doc_id].append(record_index)
    return parents, pooled, record_positions


def _normalize_finite(scores: np.ndarray) -> np.ndarray:
    result = np.full_like(scores, -np.inf, dtype=np.float64)
    for row_index, row in enumerate(scores):
        finite = np.isfinite(row)
        if not finite.any():
            continue
        values = row[finite]
        lower, upper = values.min(), values.max()
        result[row_index, finite] = 0.0 if upper == lower else (values - lower) / (upper - lower)
    return result


def combine_parent_channels(
    channel_scores: Mapping[str, tuple[list[str], np.ndarray]],
    *,
    weights: Mapping[str, float] | None = None,
    normalize_available_weights: bool = False,
) -> tuple[list[str], np.ndarray]:
    """Combine already parent-pooled channels, retaining missing branches.

    Scores are normalized within each channel after parent aggregation.  A
    parent present in only one branch is still eligible and receives that
    branch's weighted score; there is no synthetic zero unit and no
    unit-level deduplication.
    """
    if not channel_scores:
        raise ValueError("at least one retrieval channel is required")
    from .aligned_fusion import aligned_parent_channels

    aligned = aligned_parent_channels(channel_scores, weights, normalize_available_weights, _normalize_finite)
    if aligned is not None:
        return aligned
    parent_order: list[str] = []
    for parents, _ in channel_scores.values():
        for parent in parents:
            if parent not in parent_order:
                parent_order.append(parent)
    shape = (next(iter(channel_scores.values()))[1].shape[0], len(parent_order))
    result = np.full(shape, -np.inf, dtype=np.float64)
    weight_totals = np.zeros(shape, dtype=np.float64)
    weights = dict(weights or {})
    for name, (parents, raw_scores) in channel_scores.items():
        if raw_scores.ndim != 2:
            raise ValueError("channel scores must be matrices")
        weight = float(weights.get(name, 1.0))
        if weight < 0:
            raise ValueError("channel weights cannot be negative")
        if weight == 0:
            continue
        normalized = _normalize_finite(raw_scores)
        parent_positions = {parent: index for index, parent in enumerate(parents)}
        for output_index, parent in enumerate(parent_order):
            input_index = parent_positions.get(parent)
            if input_index is not None and np.isfinite(normalized[:, input_index]).any():
                values = normalized[:, input_index] * weight
                current = result[:, output_index]
                available = np.isfinite(normalized[:, input_index])
                result[:, output_index] = np.where(
                    available,
                    np.where(np.isfinite(current), current + values, values),
                    current,
                )
                weight_totals[available, output_index] += weight
    if normalize_available_weights:
        available = weight_totals > 0
        result[available] /= weight_totals[available]
    return parent_order, result


def rank_parent_scores(parent_ids: list[str], scores: np.ndarray, candidate_k: int) -> list[list[int]]:
    if candidate_k <= 0:
        raise ValueError("candidate_k must be positive")
    if scores.ndim != 2 or scores.shape[1] != len(parent_ids):
        raise ValueError("parent scores do not match parent IDs")
    rankings: list[list[int]] = []
    for row in scores:
        # Stable mergesort preserves frozen source order for ties and naturally
        # places -inf parents at the end.
        ordered = np.argsort(-row, kind="mergesort")
        finite = [index for index in ordered if np.isfinite(row[index])]
        rankings.append(finite[: min(candidate_k, len(finite))])
    return rankings


def _snippet(source: SourceDocument, ref: SourceReference) -> str:
    ref.validate(source)
    return source.field_text(ref.field)[ref.start_char : ref.end_char]


def resolve_evidence(records: Iterable[IndexRecord], sources: Mapping[str, SourceDocument]) -> dict[str, tuple[tuple[SourceReference, str], ...]]:
    resolved: dict[str, list[tuple[SourceReference, str]]] = {}
    seen: set[tuple[str, str, int, int]] = set()
    for record in records:
        source = sources[record.parent_doc_id]
        for ref in record.evidence_refs:
            key = (record.parent_doc_id, ref.field, ref.start_char, ref.end_char)
            if key not in seen:
                seen.add(key)
                resolved.setdefault(record.parent_doc_id, []).append((ref, _snippet(source, ref)))
    return {parent: tuple(values) for parent, values in resolved.items()}


def retrieve_transformation(
    extraction_index: TransformationIndex | None,
    anchor_index: TransformationIndex | None,
    query_embedding: np.ndarray,
    *,
    candidate_k: int,
    extraction_weight: float = 0.5,
    anchor_weight: float = 0.5,
) -> list[list[ParentResult]]:
    """Search both branches and return source evidence grouped by parent."""
    if extraction_index is None and anchor_index is None:
        raise ValueError("at least one transformation index is required")
    query = np.asarray(query_embedding, dtype=np.float64)
    if query.ndim != 2:
        raise ValueError("query_embedding must have shape (queries, dimensions)")
    channels: dict[str, tuple[list[str], np.ndarray]] = {}
    source_order: list[str] = []
    indexes: dict[str, TransformationIndex] = {}
    for name, index in (("extraction", extraction_index), ("anchors", anchor_index)):
        if index is None:
            continue
        if index.embeddings.shape[1] != query.shape[1]:
            raise ValueError(f"{name} query dimension does not match index")
        if not source_order:
            source_order = list(index.sources)
        elif set(source_order) != set(index.sources):
            raise ValueError("transformation indexes do not cover the same source catalog")
        elif any(index.sources[parent].source_hash != next(iter(indexes.values())).sources[parent].source_hash for parent in source_order):
            raise ValueError("transformation indexes do not describe the same immutable source content")
        if indexes:
            previous = next(iter(indexes.values())).metadata
            # Dimensions alone do not establish a shared vector space.  Keep
            # this list in sync with the persisted serialization contract.
            for field in ("source_fingerprint", "transform_fingerprint", "model_name", "dense_backend", "dimension",
                          "embedding_tokenizer_model", "embedding_tokenizer_revision", "normalization", "query_prefix",
                          "embedding_prefix", "serialization_version"):
                if previous.get(field) != index.metadata.get(field):
                    raise ValueError(f"transformation indexes are incompatible: {field} differs")
        unit_scores = query @ index.embeddings.T
        parents, pooled, _ = max_pool_parent_scores(unit_scores, index.records, source_order=source_order)
        channels[name] = (parents, pooled)
        indexes[name] = index
    parent_ids, combined = combine_parent_channels(channels, weights={"extraction": extraction_weight, "anchors": anchor_weight})
    rankings = rank_parent_scores(parent_ids, combined, candidate_k)
    output: list[list[ParentResult]] = []
    for query_index, ranking in enumerate(rankings):
        values: list[ParentResult] = []
        for parent_position in ranking:
            parent = parent_ids[parent_position]
            matched: list[IndexRecord] = []
            active_channels: list[str] = []
            # Preserve exactly the argmax record(s) that fed this query's
            # parent score.  Never attach unrelated sibling evidence.
            for channel, index in indexes.items():
                if (channel == "extraction" and extraction_weight <= 0) or (channel == "anchors" and anchor_weight <= 0):
                    continue
                positions = [i for i, record in enumerate(index.records) if record.parent_doc_id == parent]
                if not positions:
                    continue
                scores = query[query_index] @ index.embeddings[positions].T
                best = positions[int(np.argmax(scores))]
                matched.append(index.records[best])
                active_channels.append("anchor" if channel == "anchors" else channel)
            evidence = resolve_evidence(matched, next(iter(indexes.values())).sources).get(parent, ())
            values.append(ParentResult(parent, float(combined[query_index, parent_position]), tuple(sorted(active_channels)), tuple(matched), evidence))
        output.append(values)
    return output


def save_transformation_index(index: TransformationIndex, output_dir: str | Path) -> None:
    destination = Path(output_dir)
    destination.mkdir(parents=True, exist_ok=True)
    (destination / "manifest.json").write_text(json.dumps(dict(index.metadata), ensure_ascii=False, indent=2), encoding="utf-8")
    np.save(destination / "embeddings.npy", index.embeddings)
    (destination / "sources.json.gz").parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(destination / "sources.json.gz", "wt", encoding="utf-8") as stream:
        json.dump([source.to_dict() for source in index.sources.values()], stream, ensure_ascii=False)
    records_path = destination / "records.jsonl"
    records_path.write_text("".join(json.dumps(record.to_dict(), ensure_ascii=False) + "\n" for record in index.records), encoding="utf-8")


def load_transformation_index(index_dir: str | Path) -> TransformationIndex:
    source = Path(index_dir)
    metadata = json.loads((source / "manifest.json").read_text(encoding="utf-8"))
    with gzip.open(source / "sources.json.gz", "rt", encoding="utf-8") as stream:
        source_values = json.load(stream)
    sources = {value["parent_doc_id"]: SourceDocument(**value) for value in source_values}
    records: list[IndexRecord] = []
    for line in (source / "records.jsonl").read_text(encoding="utf-8").splitlines():
        value = json.loads(line)
        refs = tuple(SourceReference(**ref) for ref in value.pop("evidence_refs"))
        records.append(IndexRecord(evidence_refs=refs, **value))
    embeddings = np.asarray(np.load(source / "embeddings.npy"), dtype=np.float32)
    return TransformationIndex(tuple(records), embeddings, sources, metadata)

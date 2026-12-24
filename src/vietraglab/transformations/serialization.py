"""Build embedding records and immutable versioned transformation artifacts."""

from __future__ import annotations

import gzip
import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .models import (
    ExtractionUnit,
    IndexRecord,
    SourceDocument,
    SourceReference,
    TransformationResult,
    stable_hash,
)
from .tokenizer import TokenCounter, split_text_with_context

ARMS = ("raw", "extraction", "anchors", "extraction-anchors")


def _record_id(parent: str, channel: str, text: str, ordinal: int, source_hash: str, identity: object | None = None) -> str:
    return f"record-{stable_hash({'parent': parent, 'channel': channel, 'text': text, 'ordinal': ordinal, 'source_hash': source_hash, 'identity': identity})[:24]}"


def _source_context(source: SourceDocument, context: str = "") -> str:
    values = [value.strip() for value in (source.title or "", context) if value and value.strip()]
    return "\n".join(dict.fromkeys(values))


def build_raw_records(sources: list[SourceDocument]) -> list[IndexRecord]:
    records: list[IndexRecord] = []
    for ordinal, source in enumerate(sources):
        context = _source_context(source)
        embedding_text = f"{context}\n{source.text}" if context else source.text
        ref = SourceReference(source.parent_doc_id, "text", 0, len(source.text), hashlib.sha256(source.text.encode("utf-8")).hexdigest(), source.source_hash)
        records.append(IndexRecord(_record_id(source.parent_doc_id, "raw", embedding_text, ordinal, source.source_hash), source.parent_doc_id, "raw", embedding_text, source.text, (ref,), None, source.source_hash, {"ordinal": ordinal}))
    return records


def build_index_records(
    result: TransformationResult,
    *,
    arm: str,
    counter: TokenCounter,
    max_tokens: int = 512,
    embedding_prefix: str = "",
) -> dict[str, list[IndexRecord]]:
    if arm not in ARMS:
        raise ValueError(f"arm must be one of {ARMS}")
    records: dict[str, list[IndexRecord]] = {"raw": build_raw_records(result.sources)}
    identity = result.manifest or {"serialization_version": "serialization-v1"}
    extraction_records: list[IndexRecord] = []
    source_by_id = {source.parent_doc_id: source for source in result.sources}

    def segment_refs(unit: ExtractionUnit, piece: str) -> tuple[SourceReference, ...]:
        """Return the narrowest safe evidence available for a serialized piece.

        Prefer a reference containing the piece verbatim.  Extraction units
        may, however, be supported by several adjacent evidence spans (for
        example one span per legal clause), while an embedding-sized piece can
        cross several of those spans.  In that case the unit's complete,
        already-validated evidence set is the conservative provenance for the
        derived piece.  Evidence references are citations, not an assertion
        that their text must equal the paraphrased retrieval text.
        """
        source = source_by_id[unit.parent_doc_id]
        candidates: list[SourceReference] = []
        for ref in unit.source_refs:
            value = source.field_text(ref.field)[ref.start_char:ref.end_char]
            starts = [match.start() for match in __import__("re").finditer(__import__("re").escape(piece), value)]
            if len(starts) == 1:
                start = ref.start_char + starts[0]
                candidates.append(SourceReference(ref.parent_doc_id, ref.field, start, start + len(piece),
                                                  hashlib.sha256(piece.encode("utf-8")).hexdigest(), ref.source_hash))
        return tuple(candidates) if candidates else unit.source_refs

    for unit_ordinal, unit in enumerate(result.extractions):
        context = _source_context(next(source for source in result.sources if source.parent_doc_id == unit.parent_doc_id), unit.context)
        pieces = split_text_with_context(unit.text, context, prefix=embedding_prefix, counter=counter, max_tokens=max_tokens)
        total = len(pieces)
        for segment_ordinal, piece in enumerate(pieces):
            embedding_text = f"{embedding_prefix}{context}\n{piece}" if context else f"{embedding_prefix}{piece}"
            record_id = _record_id(unit.parent_doc_id, "extraction", embedding_text, unit_ordinal * 100_000 + segment_ordinal, unit.source_refs[0].source_hash, identity)
            refs = unit.source_refs if total == 1 else segment_refs(unit, piece)
            extraction_records.append(IndexRecord(
                record_id, unit.parent_doc_id, "extraction", embedding_text, piece, refs,
                unit.retrieval_unit_id, unit.source_refs[0].source_hash,
                {**dict(unit.metadata), "segment_ordinal": segment_ordinal, "segment_count": total, "original_unit_id": unit.retrieval_unit_id},
            ))
    anchor_records: list[IndexRecord] = []
    for ordinal, anchor in enumerate(result.anchors):
        context = _source_context(next(source for source in result.sources if source.parent_doc_id == anchor.parent_doc_id), anchor.context)
        embedding_text = f"{embedding_prefix}{context}\nQuestion: {anchor.text}" if context else f"{embedding_prefix}{anchor.text}"
        # Anchor questions are indivisible.  Refuse an overlong question rather
        # than making a lossy synthetic query.
        if counter.count(embedding_text, add_special_tokens=True) > max_tokens:
            raise ValueError(f"anchor {anchor.anchor_id} exceeds embedding token limit; refusing truncation")
        anchor_records.append(IndexRecord(
            _record_id(anchor.parent_doc_id, "anchor", embedding_text, ordinal, anchor.source_refs[0].source_hash, identity),
            anchor.parent_doc_id, "anchor", embedding_text, anchor.text, anchor.source_refs, anchor.retrieval_unit_id,
            anchor.source_refs[0].source_hash, {"intent": anchor.intent, "anchor_id": anchor.anchor_id},
        ))
    records["extraction"] = extraction_records
    records["anchors"] = anchor_records
    records["extraction-anchors"] = extraction_records + anchor_records
    result.records = dict(records)
    return dict(records)


def _write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    with temporary.open("w", encoding="utf-8") as stream:
        for row in rows:
            stream.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")
        stream.flush()
        os.fsync(stream.fileno())
    temporary.replace(path)


def _write_gzip_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    with gzip.open(temporary, "wt", encoding="utf-8") as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2, sort_keys=True)
    temporary.replace(path)


def write_transformation_artifacts(
    result: TransformationResult,
    output_dir: str | Path,
    *,
    dataset: str,
    transform_version: str,
    profile_version: str,
    schema_version: str,
    model: str,
    model_settings: dict[str, Any],
    tokenizer_revision: str,
    source_metadata: dict[str, Any] | None = None,
    force: bool = False,
) -> Path:
    destination = Path(output_dir)
    # A resumable run may deliberately keep its SQLite checkpoint/cache next
    # to an otherwise not-yet-created artifact.  Those operational files do
    # not make an artifact complete and must not turn a paid first run into a
    # writer failure.  Any artifact file (in particular manifest.json) still
    # blocks accidental overwrite.
    transient = {"checkpoint.sqlite", "checkpoint.sqlite-wal", "checkpoint.sqlite-shm", "cache", ".cache",
                 "execution.log.jsonl", "execution.status.json"}
    entries = list(destination.iterdir()) if destination.exists() else []
    material = [entry for entry in entries if entry.name not in transient]
    if material and not force:
        raise ValueError(f"transformation output {destination} is not empty; use a new version or --force")
    destination.mkdir(parents=True, exist_ok=True)
    source_fingerprint = stable_hash([source.to_dict() for source in result.sources])
    transform_fingerprint = stable_hash({
        "dataset": dataset, "source_fingerprint": source_fingerprint,
        "transform_version": transform_version, "profile_version": profile_version,
        "schema_version": schema_version, "model": model, "model_settings": model_settings,
        "tokenizer_revision": tokenizer_revision,
    })
    manifest = {
        "version": 2,
        "dataset": dataset,
        "source_fingerprint": source_fingerprint,
        "transform_fingerprint": transform_fingerprint,
        "transform_version": transform_version,
        "prompt_version": profile_version,
        "schema_version": schema_version,
        "model": model,
        "model_settings": model_settings,
        "tokenizer_revision": tokenizer_revision,
        "embedding_limit": result.manifest.get("embedding_limit"),
        "embedding_prefix": result.manifest.get("embedding_prefix", ""),
        "query_prefix": result.manifest.get("query_prefix", ""),
        "embedding_tokenizer_model": result.manifest.get("embedding_tokenizer_model"),
        "embedding_tokenizer_revision": tokenizer_revision,
        "llm_tokenizer_model": result.manifest.get("llm_tokenizer_model"),
        "llm_tokenizer_revision": result.manifest.get("llm_tokenizer_revision"),
        "llm_context_limit": result.manifest.get("llm_context_limit"),
        "llm_mode": result.manifest.get("llm_mode", "realtime"),
        "workers": result.manifest.get("workers", 1),
        "serialization_version": "serialization-v2",
        "normalization": result.manifest.get("normalization", "none"),
        "created_at": datetime.now(timezone.utc).isoformat(),
        "source_metadata": source_metadata or {},
        "serialization_identity": result.manifest or {"serialization_version": "serialization-v1"},
        "num_sources": len(result.sources), "num_extractions": len(result.extractions),
        "num_anchors": len(result.anchors), "failures": result.failures,
        "usage": result.usage,
    }
    (destination / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True), encoding="utf-8")
    _write_gzip_json(destination / "source_catalog.json.gz", [source.to_dict() for source in result.sources])
    _write_jsonl(destination / "units.jsonl", [unit.to_dict() for unit in result.extractions])
    _write_jsonl(destination / "anchors.jsonl", [anchor.to_dict() for anchor in result.anchors])
    _write_jsonl(destination / "failures.jsonl", result.failures)
    _write_jsonl(destination / "requests.jsonl", result.request_log)
    (destination / "usage.json").write_text(json.dumps(result.usage, ensure_ascii=False, indent=2), encoding="utf-8")
    (destination / "validation.json").write_text(json.dumps({
        "passed": not result.failures,
        "num_sources": len(result.sources), "num_extractions": len(result.extractions),
        "num_anchors": len(result.anchors), "failures": result.failures,
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    for arm, records in result.records.items():
        _write_jsonl(destination / "representations" / "serialization-v2" / arm / "records.jsonl", [record.to_dict() for record in records])
    return destination

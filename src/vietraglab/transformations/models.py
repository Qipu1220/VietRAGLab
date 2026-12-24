"""Canonical records used by the corpus transformation pipeline.

The transformation pipeline deliberately has a small canonical data model.  A
dataset profile may keep a domain-specific payload, but downstream indexing,
validation and retrieval only consume these records.  In particular,
``parent_doc_id`` is the evaluation/source document ID and is never replaced
with a synthetic document key.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass, field
from typing import Any, Mapping


def stable_hash(value: object) -> str:
    return hashlib.sha256(
        json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()


def text_hash(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class SourceDocument:
    dataset: str
    parent_doc_id: str
    text: str
    native_document_id: str | None = None
    title: str | None = None
    metadata: Mapping[str, Any] = field(default_factory=dict)
    source_file: str = ""
    source_record: str = ""
    source_hash: str = ""

    def __post_init__(self) -> None:
        if not self.dataset or not self.parent_doc_id:
            raise ValueError("source documents require dataset and parent_doc_id")
        if not isinstance(self.text, str) or not self.text.strip():
            raise ValueError("source document text must be non-empty")
        if not self.source_hash:
            object.__setattr__(self, "source_hash", text_hash(self.text))

    def field_text(self, field_name: str = "text") -> str:
        if field_name == "text":
            return self.text
        if field_name == "title":
            return self.title or ""
        value = self.metadata.get(field_name, "")
        return value if isinstance(value, str) else str(value)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class SourceReference:
    parent_doc_id: str
    field: str
    start_char: int
    end_char: int
    quote_hash: str
    source_hash: str

    def validate(self, source: SourceDocument) -> None:
        if self.parent_doc_id != source.parent_doc_id:
            raise ValueError("source reference points to a different parent document")
        if self.source_hash != source.source_hash:
            raise ValueError("source reference source hash does not match source document")
        value = source.field_text(self.field)
        if self.start_char < 0 or self.end_char <= self.start_char or self.end_char > len(value):
            raise ValueError("source reference offsets are outside the source field")
        if text_hash(value[self.start_char : self.end_char]) != self.quote_hash:
            raise ValueError("source reference quote hash does not match the source span")

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class ExtractionUnit:
    retrieval_unit_id: str
    parent_doc_id: str
    text: str
    context: str
    source_refs: tuple[SourceReference, ...]
    metadata: Mapping[str, Any] = field(default_factory=dict)
    original_unit_id: str | None = None
    segment_ordinal: int = 0
    segment_count: int = 1

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["source_refs"] = [ref.to_dict() for ref in self.source_refs]
        return data


@dataclass(frozen=True)
class GroundedAnchor:
    anchor_id: str
    parent_doc_id: str
    retrieval_unit_id: str
    text: str
    intent: str
    source_refs: tuple[SourceReference, ...]
    context: str = ""

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["source_refs"] = [ref.to_dict() for ref in self.source_refs]
        return data


@dataclass(frozen=True)
class IndexRecord:
    index_record_id: str
    parent_doc_id: str
    channel: str
    embedding_text: str
    lexical_text: str
    evidence_refs: tuple[SourceReference, ...]
    retrieval_unit_id: str | None
    source_hash: str
    metadata: Mapping[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["evidence_refs"] = [ref.to_dict() for ref in self.evidence_refs]
        return data


@dataclass
class TransformationResult:
    sources: list[SourceDocument]
    extractions: list[ExtractionUnit]
    anchors: list[GroundedAnchor]
    records: dict[str, list[IndexRecord]]
    failures: list[dict[str, Any]] = field(default_factory=list)
    usage: dict[str, Any] = field(default_factory=dict)
    manifest: dict[str, Any] = field(default_factory=dict)
    request_log: list[dict[str, Any]] = field(default_factory=list)

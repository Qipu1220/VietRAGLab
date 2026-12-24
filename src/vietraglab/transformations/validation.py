"""Validation and canonicalization of model responses."""

from __future__ import annotations

import re
from typing import Any

from .factuality import PARENT_NUMERIC_POLICY, VALIDATION_VERSION, validate_facts, validate_numeric_coverage
from .models import ExtractionUnit, GroundedAnchor, SourceDocument, SourceReference, stable_hash, text_hash
from .profiles import DatasetProfile


def _normalise(value: str) -> str:
    return " ".join(re.sub(r"[^\w\s]", " ", value.lower()).split())


def evidence_span_catalog(text: str) -> list[dict[str, Any]]:
    """Build exact semantic source spans that an LLM can cite without counting.

    Spans end at paragraph, sentence, semicolon or legal-list boundaries.  No
    source content is normalized or rewritten; offsets always slice ``text``.
    """
    boundaries = {0, len(text)}
    for match in re.finditer(r"(?:\r?\n)+|(?<=[.!?;:])\s+", text):
        boundaries.add(match.start())
        boundaries.add(match.end())
    ordered = sorted(boundaries)
    spans: list[dict[str, Any]] = []
    for left, right in zip(ordered, ordered[1:]):
        start, end = left, right
        while start < end and text[start].isspace():
            start += 1
        while end > start and text[end - 1].isspace():
            end -= 1
        if start < end:
            spans.append({"start": start, "end": end, "text": text[start:end]})
    return spans


def _find_quote(source: SourceDocument, quote: str, field: str = "text") -> SourceReference:
    value = source.field_text(field)
    start = value.find(quote)
    if start < 0:
        raise ValueError(f"evidence quote was not found verbatim in source field {field!r}")
    if value.find(quote, start + len(quote)) >= 0:
        raise ValueError("ambiguous evidence quote; provide explicit source offsets")
    return SourceReference(source.parent_doc_id, field, start, start + len(quote), text_hash(quote), source.source_hash)


def _find_whitespace_tolerant_quote(source: SourceDocument, quote: str, field: str = "text") -> SourceReference | None:
    """Recover a unique source span when a model changed only whitespace.

    Some responses count a newline as a space when producing offsets.  We do
    not trust those offsets; this helper searches the immutable source using
    the model's copied unit text, allowing only whitespace differences.  A
    unique match is converted to fresh absolute character offsets and remains
    fully validated by ``SourceReference``.
    """
    if not isinstance(quote, str) or not quote.strip():
        return None
    value = source.field_text(field)
    pieces = [piece for piece in re.split(r"\s+", quote.strip()) if piece]
    if not pieces:
        return None
    pattern = r"\s+".join(re.escape(piece) for piece in pieces)
    matches = list(re.finditer(pattern, value))
    if len(matches) != 1:
        return None
    match = matches[0]
    actual = value[match.start() : match.end()]
    return SourceReference(source.parent_doc_id, field, match.start(), match.end(), text_hash(actual), source.source_hash)


def _reference(value: Any, source: SourceDocument) -> SourceReference:
    if not isinstance(value, dict):
        raise ValueError("evidence must be a canonical object with field/start/end")
    if set(value) != {"field", "start", "end"}:
        raise ValueError("evidence has unsupported properties")
    field = value.get("field")
    start = value.get("start")
    end = value.get("end")
    if field != "text":
        raise ValueError("only immutable source.text evidence is permitted")
    if start is None or end is None:
        raise ValueError("evidence object needs start/end offsets")
    if type(start) is not int or type(end) is not int:
        raise ValueError("evidence offsets must be JSON integers")
    start_int, end_int = start, end
    value_text = source.field_text(field)
    if start_int < 0 or end_int <= start_int or end_int > len(value_text):
        raise ValueError("evidence offsets are outside the source field")
    actual = value_text[start_int:end_int]
    ref = SourceReference(source.parent_doc_id, field, start_int, end_int, text_hash(actual), source.source_hash)
    ref.validate(source)
    return ref


def _evidence_values(item: dict[str, Any], key: str = "evidence") -> list[Any]:
    value = item.get(key)
    if not isinstance(value, list):
        raise ValueError(f"{key} must be an array")
    return value


def _anchor_items(item: dict[str, Any]) -> list[tuple[str, list[Any]]]:
    raw_anchors = item.get("anchors", [])
    if not isinstance(raw_anchors, list):
        raise ValueError("anchors must be a list")
    parsed: list[tuple[str, list[Any]]] = []
    for anchor in raw_anchors:
        if not isinstance(anchor, dict):
            raise ValueError("each anchor must be a canonical object")
        if set(anchor) != {"text", "evidence"}:
            raise ValueError("anchor has unsupported or missing properties")
        text = anchor.get("text")
        if not isinstance(text, str) or not text.strip():
            raise ValueError("anchor object needs a non-empty text/question")
        evidence = _evidence_values(anchor)
        if not evidence:
            raise ValueError("anchor evidence cannot be empty")
        parsed.append((text, evidence))
    return parsed


def _unit_text(item: dict[str, Any]) -> str:
    text = item.get("text")
    if not isinstance(text, str) or not text.strip():
        raise ValueError("extraction unit text must be non-empty")
    return text.strip()


def _unit_items(payload: dict[str, Any]) -> list[dict[str, Any]]:
    value = payload.get("units")
    if not isinstance(value, list):
        raise ValueError("units must be an array")
    if any(not isinstance(item, dict) for item in value):
        raise ValueError("each unit must be an object")
    return value


def validate_payload_shape(payload: Any, profile: DatasetProfile) -> None:
    if not isinstance(payload, dict):
        raise ValueError("LLM response must be a JSON object")
    if set(payload) != {"source_id", "units"}:
        raise ValueError("LLM response must use exactly the canonical source_id/units schema")
    if not isinstance(payload.get("source_id"), str) or not payload["source_id"]:
        raise ValueError("source_id is required")
    items = _unit_items(payload)
    if not items:
        raise ValueError("LLM response has no extraction units; incomplete JSON is not success")
    for item in items:
        required = {"text", "context", "evidence", "context_evidence", "anchors"}
        if set(item) != required:
            raise ValueError("unit has unsupported or missing canonical properties")
        text = _unit_text(item)
        if not text:
            raise ValueError("extraction unit text must be non-empty")
        refs = _evidence_values(item)
        if not refs:
            raise ValueError("extraction unit evidence cannot be empty")
        _anchor_items(item)
        context = item.get("context", "")
        if not isinstance(context, str):
            raise ValueError("unit context must be a string")
        context_evidence = _evidence_values(item, "context_evidence")
        if context.strip() and not context_evidence:
            raise ValueError("non-empty context requires context_evidence")
        if not context.strip() and context_evidence:
            raise ValueError("empty context requires an empty context_evidence array")


MODEL_OUTPUT_POLICY = "model-output-observational-v1"


def canonicalize_payload(payload: Any, source: SourceDocument, profile: DatasetProfile, *, auditor=None, coverage_scope=None) -> tuple[list[ExtractionUnit], list[GroundedAnchor]]:
    validate_payload_shape(payload, profile)
    source_id = payload.get("source_id")
    if source_id is not None and str(source_id) != source.parent_doc_id:
        raise ValueError(f"LLM source_id {source_id!r} does not match {source.parent_doc_id!r}")

    raw_units = _unit_items(payload)
    observational = profile.validation_rules.get("corpus_output_policy") == MODEL_OUTPUT_POLICY
    parent_coverage = observational or profile.validation_rules.get("numeric_coverage_policy") == PARENT_NUMERIC_POLICY
    if parent_coverage and auditor is None and not observational:
        raise ValueError("parent numeric coverage requires a semantic auditor")
    units: list[ExtractionUnit] = []
    anchors: list[GroundedAnchor] = []
    seen_anchor_intents: set[str] = set()
    for ordinal, item in enumerate(raw_units):
        warnings = []

        def check_quality(check, *args, **kwargs):
            try:
                check(*args, **kwargs)
            except ValueError as exc:
                if not observational:
                    raise
                warnings.append(str(exc))

        unit_seed = {
            "parent": source.parent_doc_id,
            "ordinal": ordinal,
            "text": _unit_text(item),
            "evidence": item["evidence"],
        }
        unit_id = f"unit-{stable_hash(unit_seed)[:20]}"
        refs = tuple(_reference(value, source) for value in _evidence_values(item))
        context = str(item.get("context") or "").strip()
        context_refs = tuple(_reference(value, source) for value in _evidence_values(item, "context_evidence")) if context else ()
        check_quality(validate_facts, _unit_text(item), " ".join(source.text[r.start_char:r.end_char] for r in refs),
                       check_qualifiers=auditor is None, check_evidence_coverage=not parent_coverage,
                       normalize_quantity_spacing=parent_coverage)
        if context and " ".join(context.split()) != " ".join(" ".join(source.text[r.start_char:r.end_char] for r in context_refs).split()):
            if not observational:
                raise ValueError("context must copy its cited source spans; only whitespace changes are permitted")
            warnings.append("context differs from its cited source spans")
        metadata = {"validation_version": VALIDATION_VERSION,
                    "qualifier_validation": "semantic-audit" if auditor is not None else "conservative-lexical-guard",
                    "context_refs": [ref.to_dict() for ref in context_refs]}
        if parent_coverage:
            metadata["numeric_coverage_policy"] = PARENT_NUMERIC_POLICY
        if observational:
            metadata.update(corpus_output_policy=MODEL_OUTPUT_POLICY, quality_warnings=warnings,
                            qualifier_validation="diagnostic-only", semantic_audit="NOT_RUN")
        unit = ExtractionUnit(unit_id, source.parent_doc_id, _unit_text(item), context, refs, metadata)
        for ref in refs:
            ref.validate(source)
        units.append(unit)
        for anchor_ordinal, (anchor_text, anchor_evidence) in enumerate(_anchor_items(item)):
            normalized = _normalise(anchor_text)
            normalized_tokens = set(normalized.split())
            near_duplicate = any(
                normalized_tokens and existing_tokens and
                len(normalized_tokens & existing_tokens) / len(normalized_tokens | existing_tokens) >= 0.92
                for existing_tokens in (set(value.split()) for value in seen_anchor_intents)
            )
            if not normalized or normalized in seen_anchor_intents or near_duplicate:
                continue
            seen_anchor_intents.add(normalized)
            anchor_id = f"anchor-{stable_hash({'unit': unit_id, 'ordinal': anchor_ordinal, 'text': normalized})[:20]}"
            anchor_refs = tuple(_reference(value, source) for value in anchor_evidence)
            for ref in anchor_refs:
                ref.validate(source)
            check_quality(validate_facts, anchor_text, " ".join(source.text[r.start_char:r.end_char] for r in anchor_refs),
                           question=True, normalize_quantity_spacing=parent_coverage)
            anchors.append(GroundedAnchor(anchor_id, source.parent_doc_id, unit_id, anchor_text.strip(), str(item.get("intent", "grounded_lookup")), anchor_refs, context))
    if not units:
        raise ValueError("LLM response produced no valid units")
    if profile.validation_rules.get("require_parent_anchor") and not anchors:
        raise ValueError("required anchor representation is empty for this parent; provide a grounded answerable question")
    if parent_coverage:
        try:
            validate_numeric_coverage(" ".join(u.text for u in units),
                                      source.text if coverage_scope is None else coverage_scope)
        except ValueError as exc:
            if not observational:
                raise
            for unit in units:
                unit.metadata["parent_quality_warnings"] = [str(exc)]
    if auditor is not None and not observational:
        auditor.validate(source, payload, coverage_scope=coverage_scope)
    return units, anchors

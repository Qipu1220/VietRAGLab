"""Frozen benchmark protocol helpers.

Transformation artifacts may add retrieval records, but they must not rewrite
the benchmark's query IDs, parent IDs or qrels.  These helpers make that
boundary explicit when a caller connects synthetic indexes to evaluation.
"""

from __future__ import annotations

from typing import Iterable

from ..data import RetrievalDataset
from .models import SourceDocument


def sources_from_retrieval_dataset(dataset: RetrievalDataset, *, dataset_name: str) -> list[SourceDocument]:
    return [
        SourceDocument(dataset_name, doc_id, text, source_record=str(index))
        for index, (doc_id, text) in enumerate(zip(dataset.doc_ids, dataset.contexts))
    ]


def qrels_identity(dataset: RetrievalDataset) -> tuple[tuple[str, str, tuple[str, ...]], ...]:
    return tuple(
        (qid, question, tuple(sorted(dataset.doc_ids[index] for index in gold)))
        for qid, question, gold in zip(dataset.qids, dataset.questions, dataset.gold_lists)
    )


def assert_qrels_unchanged(before: RetrievalDataset, after: RetrievalDataset) -> None:
    if qrels_identity(before) != qrels_identity(after):
        raise ValueError("transformation changed query IDs, query text, parent IDs or qrels")
    if before.doc_ids != after.doc_ids or before.contexts != after.contexts:
        raise ValueError("transformation changed the frozen raw corpus")


def validate_parent_coverage(parent_ids: Iterable[str], dataset: RetrievalDataset) -> None:
    expected = set(dataset.doc_ids)
    actual = set(parent_ids)
    missing = expected - actual
    unknown = actual - expected
    if missing:
        raise ValueError(f"transformation omitted source parents: {sorted(missing)[:5]}")
    if unknown:
        raise ValueError(f"transformation introduced unknown source parents: {sorted(unknown)[:5]}")


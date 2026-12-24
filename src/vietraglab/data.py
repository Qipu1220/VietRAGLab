"""Dataset loading for flat Vietnamese query-document collections."""

from __future__ import annotations

import csv
import gzip
import hashlib
import json
import random
import unicodedata
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Tuple


@dataclass(frozen=True)
class RetrievalDataset:
    questions: List[str]
    contexts: List[str]
    gold_lists: List[List[int]]
    qids: List[str]
    doc_ids: List[str]


def _stable_hash(value: object) -> str:
    encoded = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def dataset_fingerprints(dataset: RetrievalDataset) -> Dict[str, str]:
    """Return order-independent corpus and query/qrels identities.

    Document order is intentionally excluded: independently built indexes may
    use a different row order, and multi-vector retrieval aligns them by
    ``doc_id``. Text, qrels and query identity must still match exactly.
    """
    documents = sorted(zip(dataset.doc_ids, dataset.contexts), key=lambda row: row[0])
    qrels = [
        {
            "qid": qid,
            "query": query,
            "gold_doc_ids": sorted(dataset.doc_ids[position] for position in gold),
        }
        for qid, query, gold in zip(dataset.qids, dataset.questions, dataset.gold_lists)
    ]
    qrels.sort(key=lambda row: row["qid"])
    return {
        "corpus_sha256": _stable_hash(documents),
        "dataset_sha256": _stable_hash({"documents": documents, "queries": qrels}),
    }


def normalize_text(text: str) -> str:
    """Conservative text normalization, opt-in because it changes a protocol."""
    return " ".join(unicodedata.normalize("NFKC", text).lower().split())


def _read_rows(path: str) -> Iterable[Dict[str, str]]:
    source = Path(path)
    if source.suffix.lower() == ".jsonl":
        with source.open("r", encoding="utf-8") as stream:
            for line in stream:
                if line.strip():
                    yield {str(k): str(v) for k, v in json.loads(line).items()}
        return

    # Transcript-style corpora regularly exceed the stdlib CSV default (128 KiB).
    csv.field_size_limit(16 * 1024 * 1024)
    with source.open("r", encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream):
            yield {str(k): "" if v is None else str(v) for k, v in row.items()}


def _column(row: Dict[str, str], name: str) -> str:
    lower = {key.strip().lower().lstrip("\ufeff"): value for key, value in row.items()}
    return lower.get(name.strip().lower(), "")


def _read_qrels(
    path: str, *, qid_col: str, docid_col: str, rel_col: str
) -> Dict[str, List[str]]:
    grouped: Dict[str, List[str]] = {}
    for row in _read_rows(path):
        try:
            relevant = float(_column(row, rel_col)) > 0
        except ValueError:
            relevant = False
        if not relevant:
            continue
        qid, docid = _column(row, qid_col).strip(), _column(row, docid_col).strip()
        if qid and docid:
            grouped.setdefault(qid, []).append(docid)
    return grouped


def load_dataset(
    csv_path: str,
    *,
    qrels_path: Optional[str] = None,
    qid_col: str = "qid",
    docid_col: str = "doc_id",
    rel_col: str = "rel",
    qrels_qid_col: Optional[str] = None,
    qrels_docid_col: Optional[str] = None,
    qrels_rel_col: Optional[str] = None,
    normalize: bool = False,
    max_queries: Optional[int] = None,
    prefer_unique_docs: bool = False,
    sample_seed: int = 42,
    retain_corpus: bool = False,
) -> RetrievalDataset:
    """Load a CSV/JSONL with question/context, optionally using external qrels.

    Contexts are deduplicated by their supplied document ID, or by exact text
    when no document ID exists. Duplicate query IDs naturally support multi-gold
    relevance labels.
    """
    questions_by_qid: Dict[str, str] = {}
    query_order: List[str] = []
    docs_by_id: Dict[str, int] = {}
    contexts: List[str] = []
    doc_ids: List[str] = []
    inline_gold: Dict[str, List[str]] = {}

    for row_number, row in enumerate(_read_rows(csv_path)):
        question = _column(row, "question").strip()
        context = _column(row, "context").strip()
        if not question or not context:
            continue
        if normalize:
            question, context = normalize_text(question), normalize_text(context)

        qid = _column(row, qid_col).strip() or str(row_number)
        supplied_docid = _column(row, docid_col).strip()
        doc_key = supplied_docid or context
        if doc_key not in docs_by_id:
            docs_by_id[doc_key] = len(contexts)
            contexts.append(context)
            # Flat datasets usually do not expose a document ID.  Keep a small,
            # stable generated ID in exported ranks instead of repeating an
            # entire context string as the identifier.
            doc_ids.append(supplied_docid or f"doc-{len(contexts) - 1:06d}")
        if qid not in questions_by_qid:
            questions_by_qid[qid] = question
            query_order.append(qid)
        inline_gold.setdefault(qid, []).append(doc_key)

    if not query_order:
        raise ValueError("dataset did not contain any non-empty question/context pairs")

    external = (
        _read_qrels(
            qrels_path,
            qid_col=qrels_qid_col or qid_col,
            docid_col=qrels_docid_col or docid_col,
            rel_col=qrels_rel_col or rel_col,
        )
        if qrels_path
        else None
    )
    gold_lists: List[List[int]] = []
    for qid in query_order:
        doc_keys = external.get(qid, []) if external is not None else inline_gold[qid]
        gold = sorted({docs_by_id[key] for key in doc_keys if key in docs_by_id})
        if not gold:
            raise ValueError(f"query {qid!r} has no positive document in this corpus")
        gold_lists.append(gold)

    dataset = RetrievalDataset(
        questions=[questions_by_qid[qid] for qid in query_order],
        contexts=contexts,
        gold_lists=gold_lists,
        qids=query_order,
        doc_ids=doc_ids,
    )
    return sample_dataset(
        dataset,
        max_queries=max_queries,
        prefer_unique_docs=prefer_unique_docs,
        seed=sample_seed,
        retain_corpus=retain_corpus,
    )


def _gold_doc_ids(value: str, *, label: str) -> List[str]:
    """Read JSON-list or pipe-delimited positive context IDs from QA datasets."""
    try:
        parsed = json.loads(value)
    except json.JSONDecodeError:
        parsed = None
    if isinstance(parsed, list) and all(isinstance(item, (str, int)) for item in parsed):
        return [str(item).strip() for item in parsed if str(item).strip()]
    if "|" in value:
        return [item.strip() for item in value.split("|") if item.strip()]
    if value.strip():
        return [value.strip()]
    raise ValueError(f"{label} must contain one or more context IDs")


def load_qa_corpus_dataset(
    qa_path: str,
    contexts_path: str,
    *,
    qid_col: str = "id",
    question_col: str = "question",
    gold_context_ids_col: str = "gold_context_ids",
    context_id_col: str = "context_id",
    context_text_col: str = "text",
    context_title_col: str | None = "title",
    normalize: bool = False,
    max_queries: Optional[int] = None,
    prefer_unique_docs: bool = False,
    sample_seed: int = 42,
) -> RetrievalDataset:
    """Load separate QA, corpus and inline-qrels CSV files without shrinking corpus.

    This format is used by multi-hop datasets such as ViHERMES and VixSTORY.
    Limiting queries must not discard non-gold documents from the retrieval corpus,
    otherwise evaluation would become artificially easy.
    """
    docs_by_id: Dict[str, int] = {}
    contexts: List[str] = []
    doc_ids: List[str] = []
    for row_number, row in enumerate(_read_rows(contexts_path)):
        doc_id = _column(row, context_id_col).strip()
        text = _column(row, context_text_col).strip()
        title = _column(row, context_title_col).strip() if context_title_col else ""
        if not doc_id or not text:
            continue
        if doc_id in docs_by_id:
            raise ValueError(f"duplicate context ID {doc_id!r} at corpus row {row_number}")
        document = f"{title}\n\n{text}" if title else text
        if normalize:
            document = normalize_text(document)
        docs_by_id[doc_id] = len(contexts)
        doc_ids.append(doc_id)
        contexts.append(document)
    if not contexts:
        raise ValueError("contexts file did not contain any non-empty ID/text rows")

    questions_by_qid: Dict[str, str] = {}
    query_order: List[str] = []
    gold_by_qid: Dict[str, List[str]] = {}
    for row_number, row in enumerate(_read_rows(qa_path)):
        qid = _column(row, qid_col).strip() or str(row_number)
        question = _column(row, question_col).strip()
        raw_gold = _column(row, gold_context_ids_col).strip()
        if not question:
            continue
        if normalize:
            question = normalize_text(question)
        gold_ids = _gold_doc_ids(raw_gold, label=f"{gold_context_ids_col} for query {qid!r}")
        if not gold_ids:
            raise ValueError(f"query {qid!r} has no gold context IDs")
        if qid in questions_by_qid and questions_by_qid[qid] != question:
            raise ValueError(f"query ID {qid!r} is associated with multiple questions")
        if qid not in questions_by_qid:
            questions_by_qid[qid] = question
            query_order.append(qid)
            gold_by_qid[qid] = []
        gold_by_qid[qid].extend(gold_ids)
    if not query_order:
        raise ValueError("QA file did not contain any non-empty questions")

    gold_lists: List[List[int]] = []
    for qid in query_order:
        missing = sorted({doc_id for doc_id in gold_by_qid[qid] if doc_id not in docs_by_id})
        if missing:
            raise ValueError(f"query {qid!r} references missing context IDs: {', '.join(missing[:5])}")
        gold_lists.append(sorted({docs_by_id[doc_id] for doc_id in gold_by_qid[qid]}))
    dataset = RetrievalDataset(
        questions=[questions_by_qid[qid] for qid in query_order],
        contexts=contexts,
        gold_lists=gold_lists,
        qids=query_order,
        doc_ids=doc_ids,
    )
    return sample_dataset(
        dataset,
        max_queries=max_queries,
        prefer_unique_docs=prefer_unique_docs,
        seed=sample_seed,
        retain_corpus=True,
    )


def sample_dataset(
    dataset: RetrievalDataset,
    *,
    max_queries: Optional[int],
    prefer_unique_docs: bool,
    seed: int,
    retain_corpus: bool = False,
) -> RetrievalDataset:
    """Make a deterministic benchmark subset and remap its document IDs.

    Flat ViRE-style datasets describe positive query-document pairs.  When a
    subset is requested, keeping one query per previously unseen gold document
    first prevents a small set of duplicate contexts from dominating the test
    set.  All remaining queries are considered only when that preference is
    disabled.  The resulting corpus contains exactly the documents reachable
    from the selected qrels, so corpus size is explicit in the output manifest.
    """
    if max_queries is None:
        return dataset
    if max_queries <= 0:
        raise ValueError("max_queries must be positive")
    if len(dataset.questions) <= max_queries:
        return dataset

    order = list(range(len(dataset.questions)))
    random.Random(seed).shuffle(order)
    selected: List[int] = []
    used_docs: set[int] = set()
    for query_index in order:
        gold = set(dataset.gold_lists[query_index])
        if prefer_unique_docs and gold & used_docs:
            continue
        selected.append(query_index)
        used_docs.update(gold)
        if len(selected) == max_queries:
            break
    if len(selected) < max_queries:
        for query_index in order:
            if query_index not in selected:
                selected.append(query_index)
                if len(selected) == max_queries:
                    break

    selected.sort()
    if retain_corpus:
        return RetrievalDataset(
            questions=[dataset.questions[index] for index in selected],
            contexts=list(dataset.contexts),
            gold_lists=[list(dataset.gold_lists[index]) for index in selected],
            qids=[dataset.qids[index] for index in selected],
            doc_ids=list(dataset.doc_ids),
        )
    kept_docs = sorted({doc for query_index in selected for doc in dataset.gold_lists[query_index]})
    remap = {old: new for new, old in enumerate(kept_docs)}
    return RetrievalDataset(
        questions=[dataset.questions[index] for index in selected],
        contexts=[dataset.contexts[index] for index in kept_docs],
        gold_lists=[[remap[doc] for doc in dataset.gold_lists[index]] for index in selected],
        qids=[dataset.qids[index] for index in selected],
        doc_ids=[dataset.doc_ids[index] for index in kept_docs],
    )


def save_dataset(dataset: RetrievalDataset, path: str, *, metadata: Optional[Dict[str, object]] = None) -> None:
    """Persist the prepared benchmark input shared by indexing and evaluation."""
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    payload = {"version": 1, "dataset": asdict(dataset), "metadata": metadata or {}}
    with gzip.open(destination, "wt", encoding="utf-8") as stream:
        json.dump(payload, stream, ensure_ascii=False, separators=(",", ":"))


def load_prepared_dataset(path: str) -> Tuple[RetrievalDataset, Dict[str, object]]:
    source = Path(path)
    with gzip.open(source, "rt", encoding="utf-8") as stream:
        payload = json.load(stream)
    if payload.get("version") != 1:
        raise ValueError("unsupported prepared dataset version")
    raw = payload["dataset"]
    dataset = RetrievalDataset(
        questions=[str(value) for value in raw["questions"]],
        contexts=[str(value) for value in raw["contexts"]],
        gold_lists=[[int(value) for value in row] for row in raw["gold_lists"]],
        qids=[str(value) for value in raw["qids"]],
        doc_ids=[str(value) for value in raw["doc_ids"]],
    )
    _validate_dataset(dataset)
    return dataset, dict(payload.get("metadata") or {})


def _validate_dataset(dataset: RetrievalDataset) -> None:
    query_count = len(dataset.questions)
    if not query_count or len(dataset.qids) != query_count or len(dataset.gold_lists) != query_count:
        raise ValueError("prepared dataset has inconsistent query fields")
    if len(set(dataset.qids)) != len(dataset.qids):
        raise ValueError("prepared dataset has duplicate query IDs")
    if len(dataset.contexts) != len(dataset.doc_ids) or len(set(dataset.doc_ids)) != len(dataset.doc_ids):
        raise ValueError("prepared dataset has inconsistent document IDs")
    for gold in dataset.gold_lists:
        if not gold or any(doc < 0 or doc >= len(dataset.contexts) for doc in gold):
            raise ValueError("prepared dataset has invalid relevance labels")

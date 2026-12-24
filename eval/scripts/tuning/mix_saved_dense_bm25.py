#!/usr/bin/env python3
"""Late-fuse saved dense top-k artifacts with sparse local BM25 scores."""

from __future__ import annotations

import argparse
import json
import math
import re
from collections import Counter
from pathlib import Path

import numpy as np
from scipy.sparse import csr_matrix

from vietraglab.artifacts import RunArtifact, load_artifact, save_artifact
from vietraglab.metrics import evaluate

TOKEN_RE = re.compile(r"[0-9A-Za-zÀ-ỹ_]+", re.UNICODE)
KS = (1, 3, 5, 10, 20, 50, 100)


def tokenize(text: str) -> list[str]:
    return TOKEN_RE.findall(text.lower())


def sparse_bm25(questions: list[str], contexts: list[str], *, k1: float = 1.5, b: float = 0.75):
    counters = [Counter(tokenize(text)) for text in contexts]
    lengths = np.asarray([sum(row.values()) for row in counters], dtype=np.float32)
    average = float(lengths.mean())
    vocabulary: dict[str, int] = {}
    for row in counters:
        for term in row:
            vocabulary.setdefault(term, len(vocabulary))
    document_frequency = np.zeros(len(vocabulary), dtype=np.int32)
    for row in counters:
        for term in row:
            document_frequency[vocabulary[term]] += 1
    idf = np.log(1.0 + (len(contexts) - document_frequency + 0.5) / (document_frequency + 0.5))
    data, rows, columns = [], [], []
    for document_index, frequencies in enumerate(counters):
        norm = 1.0 - b + b * lengths[document_index] / max(average, 1e-12)
        for term, frequency in frequencies.items():
            term_index = vocabulary[term]
            value = idf[term_index] * frequency * (k1 + 1.0) / (frequency + k1 * norm)
            rows.append(document_index)
            columns.append(term_index)
            data.append(value)
    document_terms = csr_matrix(
        (np.asarray(data, dtype=np.float32), (rows, columns)),
        shape=(len(contexts), len(vocabulary)),
    )
    query_data, query_rows, query_columns = [], [], []
    for query_index, question in enumerate(questions):
        for term, frequency in Counter(tokenize(question)).items():
            if term in vocabulary:
                query_rows.append(query_index)
                query_columns.append(vocabulary[term])
                query_data.append(float(frequency))
    query_terms = csr_matrix(
        (np.asarray(query_data, dtype=np.float32), (query_rows, query_columns)),
        shape=(len(questions), len(vocabulary)),
    )
    scores = np.asarray((query_terms @ document_terms.T).toarray(), dtype=np.float32)
    lower, upper = scores.min(axis=1, keepdims=True), scores.max(axis=1, keepdims=True)
    return np.divide(scores - lower, upper - lower, out=np.zeros_like(scores), where=upper > lower)


def fuse_artifact(artifact: RunArtifact, bm25: np.ndarray, *, dense_weight: float, candidate_k: int):
    rankings, scores = [], []
    for query_index, (dense_docs, dense_values) in enumerate(zip(artifact.rankings, artifact.scores)):
        dense_docs = dense_docs[:candidate_k]
        dense_values = np.asarray(dense_values[:candidate_k], dtype=np.float32)
        dense_min, dense_max = float(dense_values.min()), float(dense_values.max())
        dense_normalized = (
            (dense_values - dense_min) / (dense_max - dense_min)
            if dense_max > dense_min else np.zeros_like(dense_values)
        )
        lexical_row = bm25[query_index]
        bm25_docs = np.argpartition(lexical_row, len(lexical_row) - candidate_k)[-candidate_k:]
        pool = list(dict.fromkeys([*dense_docs, *bm25_docs.tolist()]))
        dense_by_doc = dict(zip(dense_docs, dense_normalized.tolist()))
        fused = np.asarray([
            dense_weight * dense_by_doc.get(doc, 0.0) + (1.0 - dense_weight) * lexical_row[doc]
            for doc in pool
        ])
        order = np.lexsort((np.asarray(pool), -fused))[:candidate_k]
        rankings.append([pool[position] for position in order])
        scores.append([float(fused[position]) for position in order])
    return rankings, scores


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", required=True)
    parser.add_argument(
        "--source", action="append", default=None,
        help="Dense run name under ROOT/runs; repeat for multiple runs",
    )
    parser.add_argument("--summary-name", default="bm25-0.3-summary.json")
    parser.add_argument("--dense-weight", type=float, default=0.7)
    parser.add_argument("--candidate-k", type=int, default=100)
    args = parser.parse_args()
    if not math.isclose(args.dense_weight, 0.7):
        raise ValueError("this protocol fixes dense=0.7 and BM25=0.3")
    root = Path(args.root)
    sources = tuple(args.source or (
        "aiteamvn-jina-mixed-dense",
        "all-models-mixed-dense",
    ))
    if not sources:
        raise ValueError("provide at least one --source")
    first = load_artifact(str(root / "runs" / sources[0] / "artifact.json.gz"))
    print("hybrid: computing sparse BM25 once", flush=True)
    lexical = sparse_bm25(first.questions, first.contexts)
    summary = {}
    for source in sources:
        artifact = load_artifact(str(root / "runs" / source / "artifact.json.gz"))
        if artifact.qids != first.qids or artifact.doc_ids != first.doc_ids:
            raise ValueError(f"{source} does not share the same frozen queries/corpus")
        if artifact.questions != first.questions:
            raise ValueError(f"{source} does not use the same query formula")
        rankings, scores = fuse_artifact(
            artifact, lexical, dense_weight=args.dense_weight, candidate_k=args.candidate_k,
        )
        metrics = evaluate(rankings, artifact.gold_lists, ks=KS, num_docs=len(artifact.contexts))
        destination = root / "runs" / f"{source}-bm25-0.3"
        destination.mkdir(parents=True, exist_ok=True)
        output = RunArtifact(
            questions=artifact.questions, contexts=artifact.contexts,
            gold_lists=artifact.gold_lists, qids=artifact.qids,
            rankings=rankings, scores=scores, doc_ids=artifact.doc_ids,
            original_questions=artifact.original_questions,
            dense_questions=artifact.dense_questions,
            metadata={
                **artifact.metadata, "method": "saved-dense-bm25-late-fusion",
                "source_dense_run": source, "dense_weight": 0.7,
                "bm25_weight": 0.3, "candidate_k": args.candidate_k,
                "fusion_pool": "union(dense_top100,bm25_top100)",
            },
        )
        save_artifact(output, str(destination / "artifact.json.gz"))
        (destination / "metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
        summary[source] = metrics
        print(f"hybrid: exported {destination}", flush=True)
    best = {
        metric: max(sources, key=lambda source: summary[source][metric])
        for metric in next(iter(summary.values()))
    }
    (root / args.summary_name).write_text(
        json.dumps({"metrics": summary, "best_method_by_metric": best}, indent=2), encoding="utf-8",
    )
    print(json.dumps({"metrics": summary, "best_method_by_metric": best}, indent=2), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

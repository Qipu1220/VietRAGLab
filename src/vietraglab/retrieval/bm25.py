"""Local Okapi BM25 implementation."""

import heapq
import math
import re
from collections import Counter, defaultdict
from typing import Iterable, List

import numpy as np

_TOKEN_RE = re.compile(r"[0-9A-Za-zÀ-ỹ_]+", re.UNICODE)


def tokenize(text: str) -> List[str]:
    return _TOKEN_RE.findall(text.lower())


def bm25_scores(questions: Iterable[str], contexts: Iterable[str], *,
                k1: float = 1.5, b: float = 0.75) -> np.ndarray:
    docs, queries = [tokenize(x) for x in contexts], [tokenize(x) for x in questions]
    if not docs:
        raise ValueError("cannot score an empty corpus")
    if k1 <= 0 or not 0 <= b <= 1:
        raise ValueError("BM25 requires k1 > 0 and 0 <= b <= 1")
    frequencies = [Counter(doc) for doc in docs]
    df = defaultdict(int)
    for row in frequencies:
        for term in row:
            df[term] += 1
    avg_len = sum(map(len, docs)) / len(docs)
    idf = {term: math.log(1 + (len(docs) - count + .5) / (count + .5))
           for term, count in df.items()}
    scores = np.zeros((len(queries), len(docs)), dtype=np.float64)
    for qi, query in enumerate(queries):
        for di, row in enumerate(frequencies):
            norm = 1 - b + b * len(docs[di]) / max(avg_len, 1e-12)
            scores[qi, di] = sum(idf.get(term, 0) * count * (k1 + 1) / (count + k1 * norm)
                                 for term in query if (count := row.get(term, 0)))
    return scores


def bm25_top_scores(
    questions: Iterable[str],
    contexts: Iterable[str],
    doc_ids: Iterable[str],
    *,
    limit: int,
    k1: float = 1.5,
    b: float = 0.75,
) -> list[dict[str, float]]:
    """Return bounded BM25 rows using an inverted index instead of a dense matrix."""
    docs = [tokenize(value) for value in contexts]
    ids = list(doc_ids)
    if not docs or len(docs) != len(ids):
        raise ValueError("BM25 contexts and document IDs must have the same non-zero length")
    if limit <= 0 or k1 <= 0 or not 0 <= b <= 1:
        raise ValueError("BM25 requires limit > 0, k1 > 0 and 0 <= b <= 1")
    postings: dict[str, list[tuple[int, int]]] = defaultdict(list)
    lengths = np.asarray([len(doc) for doc in docs], dtype=np.float64)
    for position, doc in enumerate(docs):
        for term, frequency in Counter(doc).items():
            postings[term].append((position, frequency))
    average = float(lengths.mean())
    count = len(docs)
    output: list[dict[str, float]] = []
    for question in questions:
        values: dict[int, float] = defaultdict(float)
        for term, query_frequency in Counter(tokenize(question)).items():
            rows = postings.get(term)
            if not rows:
                continue
            inverse = math.log(1 + (count - len(rows) + .5) / (len(rows) + .5))
            for position, frequency in rows:
                norm = 1 - b + b * lengths[position] / max(average, 1e-12)
                values[position] += (
                    query_frequency * inverse * frequency * (k1 + 1) / (frequency + k1 * norm)
                )
        best = heapq.nsmallest(
            min(limit, len(values)), values.items(), key=lambda item: (-item[1], item[0])
        )
        output.append({ids[position]: float(score) for position, score in best})
    return output

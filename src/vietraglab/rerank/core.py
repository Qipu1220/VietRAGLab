"""Backend-neutral reranking with optional long-document window max pooling."""

from __future__ import annotations

from typing import Any, Callable, List, Sequence, Tuple

import numpy as np

from ..artifacts import RunArtifact

ScoreFunction = Callable[[Sequence[Tuple[str, str]]], Sequence[float]]
DocumentScoreFunction = Callable[[str, Sequence[str]], Sequence[float]]
QueryEventFunction = Callable[[str, dict[str, Any]], None]
QueryResultFunction = Callable[[int, str, List[int], List[float], int], None]


def document_windows(text: str, *, words: int, overlap: int, max_windows: int) -> List[str]:
    if words <= 0 or len(text.split()) <= words:
        return [text]
    if overlap < 0 or overlap >= words:
        raise ValueError("window overlap must be between 0 and window size")
    if max_windows <= 0:
        raise ValueError("max_windows must be positive")
    tokens = text.split()
    step, last = words - overlap, len(tokens) - words
    starts = list(range(0, last + 1, step))
    if starts[-1] != last:
        starts.append(last)
    if len(starts) > max_windows:
        starts = [starts[int(i)] for i in np.linspace(0, len(starts) - 1, max_windows, dtype=int)]
    return [" ".join(tokens[start:start + words]) for start in starts]


def rerank(artifact: RunArtifact, score_fn: ScoreFunction, *, top_k: int,
           window_words: int = 0, window_overlap: int = 64,
           max_windows: int = 8) -> tuple[List[List[int]], List[List[float]], int]:
    return _rerank_impl(
        artifact, lambda query, documents: score_fn([(query, doc) for doc in documents]),
        top_k=top_k, window_words=window_words, window_overlap=window_overlap,
        max_windows=max_windows, on_query_event=None,
    )


def rerank_by_query(artifact: RunArtifact, score_documents: DocumentScoreFunction, *, top_k: int,
                    window_words: int = 0, window_overlap: int = 64,
                    max_windows: int = 8,
                    on_query_event: QueryEventFunction | None = None,
                    on_query_result: QueryResultFunction | None = None,
                    resume_rankings: Sequence[Sequence[int]] = (),
                    resume_scores: Sequence[Sequence[float]] = (),
                    resume_window_count: int = 0,
                    ) -> tuple[List[List[int]], List[List[float]], int]:
    return _rerank_impl(
        artifact, score_documents, top_k=top_k, window_words=window_words,
        window_overlap=window_overlap, max_windows=max_windows,
        on_query_event=on_query_event, on_query_result=on_query_result,
        resume_rankings=resume_rankings, resume_scores=resume_scores,
        resume_window_count=resume_window_count,
    )


def _rerank_impl(artifact: RunArtifact, score_documents: DocumentScoreFunction, *, top_k: int,
                 window_words: int, window_overlap: int, max_windows: int,
                 on_query_event: QueryEventFunction | None,
                 on_query_result: QueryResultFunction | None = None,
                 resume_rankings: Sequence[Sequence[int]] = (),
                 resume_scores: Sequence[Sequence[float]] = (),
                 resume_window_count: int = 0,
                 ) -> tuple[List[List[int]], List[List[float]], int]:
    candidate_depth = min((len(row) for row in artifact.rankings), default=0)
    if top_k <= 0 or top_k > candidate_depth:
        raise ValueError(f"top_k must be in 1..{candidate_depth}")
    if len(resume_rankings) != len(resume_scores) or len(resume_rankings) > len(artifact.questions):
        raise ValueError("invalid rerank checkpoint prefix")
    rankings = [[int(value) for value in row] for row in resume_rankings]
    scores = [[float(value) for value in row] for row in resume_scores]
    for index, (ranking, row_scores) in enumerate(zip(rankings, scores)):
        if len(ranking) != len(row_scores) or len(ranking) != len(artifact.rankings[index]):
            raise ValueError("invalid rerank checkpoint row")
    window_count = int(resume_window_count)
    if window_count < 0:
        raise ValueError("invalid rerank checkpoint window count")
    resume_count = len(rankings)
    doc_ids = artifact.doc_ids or [str(index) for index in range(len(artifact.contexts))]
    for query_index, (qid, question, original) in enumerate(
        zip(artifact.qids, artifact.questions, artifact.rankings)
    ):
        if query_index < resume_count:
            continue
        documents: List[str] = []
        owners: List[int] = []
        for local_index, doc_id in enumerate(original[:top_k]):
            windows = document_windows(
                artifact.contexts[doc_id], words=window_words,
                overlap=window_overlap, max_windows=max_windows,
            )
            documents.extend(windows)
            owners.extend([local_index] * len(windows))
        if on_query_event:
            on_query_event("started", {"query_index": query_index, "qid": qid,
                "query": question, "top_k": top_k, "candidate_windows": len(documents)})
        raw = np.asarray(score_documents(question, documents), dtype=float).reshape(-1)
        if len(raw) != len(documents) or not np.isfinite(raw).all():
            raise ValueError("reranker did not return one finite score per candidate window")
        head_scores = np.full(top_k, -np.inf)
        for local_index, score in zip(owners, raw):
            head_scores[local_index] = max(head_scores[local_index], score)
        order = np.argsort(-head_scores, kind="mergesort")
        reranked_head = [original[int(i)] for i in order]
        rankings.append(reranked_head + original[top_k:])
        scores.append([float(head_scores[int(i)]) for i in order] + artifact.scores[query_index][top_k:])
        window_count += len(documents)
        if on_query_result:
            on_query_result(
                query_index, qid, rankings[-1], scores[-1], len(documents),
            )
        if on_query_event:
            changed = sum(a != b for a, b in zip(original[:top_k], reranked_head))
            on_query_event("succeeded", {"query_index": query_index, "qid": qid,
                "query": question, "rerank_applied": True, "top_k": top_k,
                "candidate_windows": len(documents), "score_min": float(head_scores.min()),
                "score_max": float(head_scores.max()), "ranking_changed": changed > 0,
                "changed_positions": changed, "top_doc_before": doc_ids[original[0]],
                "top_doc_after": doc_ids[reranked_head[0]]})
    return rankings, scores, window_count

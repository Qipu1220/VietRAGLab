"""Portable experiment artifacts; no dependency on an external retrieval repo."""

from __future__ import annotations

import gzip
import json
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Dict, List


@dataclass(frozen=True)
class RunArtifact:
    questions: List[str]
    contexts: List[str]
    gold_lists: List[List[int]]
    qids: List[str]
    rankings: List[List[int]]
    scores: List[List[float]]
    metadata: Dict[str, Any]
    version: int = 1
    doc_ids: List[str] = field(default_factory=list)
    original_questions: List[str] = field(default_factory=list)
    dense_questions: List[str] = field(default_factory=list)


def save_artifact(artifact: RunArtifact, path: str) -> None:
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(destination, "wt", encoding="utf-8") as stream:
        json.dump(asdict(artifact), stream, ensure_ascii=False, separators=(",", ":"))


def load_artifact(path: str) -> RunArtifact:
    with gzip.open(path, "rt", encoding="utf-8") as stream:
        raw = json.load(stream)
    if raw.get("version") != 1:
        raise ValueError("unsupported artifact version")
    artifact = RunArtifact(
        questions=[str(value) for value in raw["questions"]],
        contexts=[str(value) for value in raw["contexts"]],
        gold_lists=[[int(value) for value in row] for row in raw["gold_lists"]],
        qids=[str(value) for value in raw["qids"]],
        rankings=[[int(value) for value in row] for row in raw["rankings"]],
        scores=[[float(value) for value in row] for row in raw["scores"]],
        metadata=dict(raw.get("metadata") or {}),
        doc_ids=[str(value) for value in raw.get("doc_ids") or []],
        original_questions=[str(value) for value in raw.get("original_questions") or []],
        dense_questions=[str(value) for value in raw.get("dense_questions") or []],
    )
    _validate(artifact)
    return artifact


def _validate(artifact: RunArtifact) -> None:
    size = len(artifact.questions)
    if artifact.original_questions and len(artifact.original_questions) != size:
        raise ValueError("artifact original_questions has a different query count")
    if artifact.dense_questions and len(artifact.dense_questions) != size:
        raise ValueError("artifact dense_questions has a different query count")
    for name, values in {
        "gold_lists": artifact.gold_lists,
        "qids": artifact.qids,
        "rankings": artifact.rankings,
        "scores": artifact.scores,
    }.items():
        if len(values) != size:
            raise ValueError(f"artifact {name} has a different query count")
    for ranking, scores in zip(artifact.rankings, artifact.scores):
        if len(ranking) != len(scores) or len(set(ranking)) != len(ranking):
            raise ValueError("invalid ranking/scores in artifact")
        if any(doc < 0 or doc >= len(artifact.contexts) for doc in ranking):
            raise ValueError("artifact ranking refers to an unknown document")
    for gold in artifact.gold_lists:
        if not gold or any(doc < 0 or doc >= len(artifact.contexts) for doc in gold):
            raise ValueError("artifact qrels refer to an unknown document")
    if artifact.doc_ids and len(artifact.doc_ids) != len(artifact.contexts):
        raise ValueError("artifact doc_ids do not match its corpus")

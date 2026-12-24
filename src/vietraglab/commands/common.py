"""Common stage handlers."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
from typing import List

from ..artifacts import RunArtifact


def _ks(value: str) -> List[int]:
    result = sorted({int(item.strip()) for item in value.split(",") if item.strip()})
    if not result or result[0] <= 0:
        raise argparse.ArgumentTypeError("expected positive comma-separated cutoffs")
    return result


def _save_json(path: Path, data: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def _output_dir(value: str, *, force: bool) -> Path:
    path = Path(value)
    if path.exists() and any(path.iterdir()) and not force:
        raise ValueError(f"output directory {path} is not empty; pass --force to reuse it")
    path.mkdir(parents=True, exist_ok=True)
    return path


def _dotenv_value(name: str, env_file: str | None = ".env") -> str | None:
    value = os.environ.get(name)
    if value:
        return value.strip()
    if env_file:
        path = Path(env_file)
        if path.exists():
            for raw_line in path.read_text(encoding="utf-8").splitlines():
                line = raw_line.strip()
                if line.startswith("export "):
                    line = line[7:].lstrip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                key, candidate = line.split("=", 1)
                if key.strip() == name:
                    return candidate.strip().strip('"').strip("'")
    return None


def _save_ranks(path: Path, artifact: RunArtifact) -> None:
    doc_ids = artifact.doc_ids or [str(index) for index in range(len(artifact.contexts))]
    _save_json(path, {qid: [doc_ids[index] for index in ranking] for qid, ranking in zip(artifact.qids, artifact.rankings)})

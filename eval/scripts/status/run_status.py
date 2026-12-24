#!/usr/bin/env python3
"""Report index, retrieval, and resumable rerank progress for an output root."""

from __future__ import annotations

import argparse
import gzip
import json
import math
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Any


def _timestamp(value: str | None) -> float | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).timestamp()
    except ValueError:
        return None


def _duration(seconds: float | None) -> str:
    if seconds is None or not math.isfinite(seconds) or seconds < 0:
        return "?"
    value = int(round(seconds))
    hours, remainder = divmod(value, 3600)
    minutes, secs = divmod(remainder, 60)
    if hours:
        return f"{hours}h{minutes:02d}m"
    if minutes:
        return f"{minutes}m{secs:02d}s"
    return f"{secs}s"


def _query_count(artifact: Path) -> int:
    with gzip.open(artifact, "rt", encoding="utf-8") as stream:
        return len(json.load(stream)["questions"])


def _checkpoint_progress(path: Path) -> int:
    completed = 0
    with path.open(encoding="utf-8") as stream:
        next(stream, None)  # configuration header
        for line in stream:
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                break
            completed = max(completed, int(row.get("query_index", -1)) + 1)
    return completed


def _log_progress(path: Path) -> dict[str, Any]:
    result: dict[str, Any] = {
        "started_at": None,
        "last_success_at": None,
        "last_query_index": None,
        "errors": 0,
    }
    if not path.exists():
        return result
    with path.open(encoding="utf-8") as stream:
        for line in stream:
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                continue
            event = row.get("event")
            timestamp = _timestamp(row.get("timestamp"))
            if event == "rerank.scoring.started" and result["started_at"] is None:
                result["started_at"] = timestamp
            if event == "rerank.query.succeeded":
                result["last_success_at"] = timestamp
                result["last_query_index"] = int(row.get("query_index", -1))
            if row.get("level") == "ERROR" or str(event).endswith(".failed"):
                result["errors"] += 1
    return result


def _source_artifact(rerank_dir: Path, root: Path) -> Path | None:
    current = rerank_dir.parent
    while current != root.parent:
        candidate = current / "artifact.json.gz"
        if candidate.exists():
            return candidate
        if current == root:
            break
        current = current.parent
    return None


def collect_status(
    root: Path,
    *,
    rerank_labels: list[str] | None = None,
    stale_seconds: float = 120.0,
) -> dict[str, Any]:
    root = root.resolve()
    if not root.exists():
        raise FileNotFoundError(f"output root does not exist: {root}")
    manifests = sorted(root.rglob("manifest.json"))
    indexes = [
        {"name": str(path.parent.relative_to(root)), "state": "COMPLETE"}
        for path in manifests
        if "runs" not in path.relative_to(root).parts
    ]
    retrieval_artifacts = sorted(
        path for path in root.rglob("artifact.json.gz")
        if "rerank" not in path.relative_to(root).parts
    )
    retrievals: list[dict[str, Any]] = []
    for artifact in retrieval_artifacts:
        run_dir = artifact.parent
        retrievals.append({
            "name": str(run_dir.relative_to(root)),
            "state": "COMPLETE" if (run_dir / "metrics.json").exists() else "ARTIFACT_ONLY",
            "queries": _query_count(artifact),
        })

    selected_rerank_methods: set[str] | None = None
    selection_path = root / "retrieval-metric-winners.json"
    if selection_path.exists():
        selection_payload = json.loads(selection_path.read_text(encoding="utf-8"))
        selected_rerank_methods = {
            str(row["method"])
            for row in selection_payload.get("selected_methods", [])
            if isinstance(row, dict) and row.get("method")
        }
        primary = selection_payload.get("strict_full_solution_primary")
        if isinstance(primary, dict) and primary.get("method"):
            selected_rerank_methods.add(str(primary["method"]))

    labels = set(rerank_labels or [])
    for checkpoint in root.rglob("checkpoint.jsonl"):
        if "rerank" in checkpoint.relative_to(root).parts:
            labels.add(checkpoint.parent.name)
    for artifact in root.rglob("artifact.json.gz"):
        if "rerank" in artifact.relative_to(root).parts:
            labels.add(artifact.parent.name)

    now = time.time()
    reranks: list[dict[str, Any]] = []
    for retrieval in retrieval_artifacts:
        run_dir = retrieval.parent
        if selected_rerank_methods is not None and run_dir.name not in selected_rerank_methods:
            continue
        total = _query_count(retrieval)
        for label in sorted(labels):
            rerank_dir = run_dir / "rerank" / label
            checkpoint = rerank_dir / "checkpoint.jsonl"
            output_artifact = rerank_dir / "artifact.json.gz"
            metrics = rerank_dir / "metrics.json"
            entry: dict[str, Any] = {
                "name": f"{run_dir.relative_to(root)}/rerank/{label}",
                "total": total,
                "completed": 0,
                "percent": 0.0,
                "state": "PENDING",
                "age_seconds": None,
                "eta_seconds": None,
                "errors": 0,
            }
            if output_artifact.exists() and metrics.exists():
                entry.update({"state": "COMPLETE", "completed": total, "percent": 100.0})
            elif checkpoint.exists():
                completed = min(_checkpoint_progress(checkpoint), total)
                age = max(0.0, now - checkpoint.stat().st_mtime)
                log = _log_progress(rerank_dir / "execution.log.jsonl")
                eta = None
                started = log["started_at"]
                last = log["last_success_at"]
                if completed and started and last and last > started:
                    rate = completed / (last - started)
                    eta = (total - completed) / rate if rate > 0 else None
                entry.update({
                    "state": "RUNNING" if age <= stale_seconds else "STALE",
                    "completed": completed,
                    "percent": completed * 100.0 / total if total else 0.0,
                    "age_seconds": age,
                    "eta_seconds": eta,
                    "errors": log["errors"],
                })
            reranks.append(entry)
    return {
        "root": str(root),
        "checked_at": datetime.now().astimezone().isoformat(),
        "indexes": indexes,
        "retrievals": retrievals,
        "reranks": reranks,
    }


def render(status: dict[str, Any]) -> str:
    lines = [f"Root: {status['root']}", f"Checked: {status['checked_at']}"]
    indexes = status["indexes"]
    lines.append(f"Indexes: {len(indexes)} complete")
    for item in indexes:
        lines.append(f"  [OK] {item['name']}")
    lines.append(f"Retrievals: {len(status['retrievals'])}")
    for item in status["retrievals"]:
        lines.append(f"  [{item['state']}] {item['name']} ({item['queries']} queries)")
    lines.append(f"Reranks: {len(status['reranks'])}")
    for item in status["reranks"]:
        suffix = ""
        if item["state"] in {"RUNNING", "STALE"}:
            suffix = (
                f" {item['completed']}/{item['total']} ({item['percent']:.1f}%)"
                f" eta={_duration(item['eta_seconds'])} last={_duration(item['age_seconds'])} ago"
            )
            if item["errors"]:
                suffix += f" errors={item['errors']}"
        lines.append(f"  [{item['state']}] {item['name']}{suffix}")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path, help="Experiment/output root containing indexes and runs")
    parser.add_argument("--rerank-label", action="append", default=None,
                        help="Expected rerank directory label; repeat for multiple rerankers")
    parser.add_argument("--stale-seconds", type=float, default=120.0)
    parser.add_argument("--watch", type=float, default=0.0,
                        help="Refresh every N seconds; zero prints one snapshot")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    if args.watch < 0 or args.stale_seconds <= 0:
        parser.error("--watch must be non-negative and --stale-seconds must be positive")
    while True:
        try:
            status = collect_status(
                args.root, rerank_labels=args.rerank_label, stale_seconds=args.stale_seconds,
            )
        except (OSError, ValueError, KeyError) as exc:
            print(f"ERROR: {exc}", file=sys.stderr)
            return 1
        if args.watch and sys.stdout.isatty():
            print("\033[2J\033[H", end="")
        print(json.dumps(status, ensure_ascii=False, indent=2) if args.json else render(status), flush=True)
        if not args.watch:
            return 0
        time.sleep(args.watch)


if __name__ == "__main__":
    raise SystemExit(main())

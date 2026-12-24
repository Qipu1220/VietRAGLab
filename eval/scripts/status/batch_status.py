#!/usr/bin/env python3
"""Show live status for the newest VietRAGLab OpenAI Batch generation."""

from __future__ import annotations

import argparse
import json
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from openai import OpenAI

TERMINAL = {"completed", "failed", "expired", "cancelled"}


def _newest_generation(state_path: Path) -> list[dict[str, Any]]:
    state = json.loads(state_path.read_text(encoding="utf-8"))
    batches = [value for value in state.get("batches", {}).values() if value.get("batch_id")]
    if not batches:
        return []
    batches.sort(key=lambda value: str(value.get("created_at", "")), reverse=True)
    newest = datetime.fromisoformat(str(batches[0]["created_at"]).replace("Z", "+00:00"))
    selected = []
    for value in batches:
        created = datetime.fromisoformat(str(value["created_at"]).replace("Z", "+00:00"))
        if (newest - created).total_seconds() <= 300:
            selected.append(value)
    return list(reversed(selected))


def _duration(seconds: int) -> str:
    hours, remainder = divmod(max(0, seconds), 3600)
    minutes, seconds = divmod(remainder, 60)
    return f"{hours:02d}:{minutes:02d}:{seconds:02d}"


def report(client: OpenAI, state_path: Path) -> bool:
    now = datetime.now(timezone.utc)
    batches = _newest_generation(state_path)
    if not batches:
        print(f"[{now.astimezone():%Y-%m-%d %H:%M:%S %Z}] no saved batches", flush=True)
        return False
    total = completed = failed = 0
    statuses: list[str] = []
    print(f"[{now.astimezone():%Y-%m-%d %H:%M:%S %Z}] newest batch generation", flush=True)
    for saved in batches:
        batch = client.batches.retrieve(str(saved["batch_id"]))
        counts = batch.request_counts
        item_total = int(counts.total or 0)
        item_completed = int(counts.completed or 0)
        item_failed = int(counts.failed or 0)
        remaining = max(0, item_total - item_completed - item_failed)
        elapsed = int(now.timestamp() - int(batch.created_at))
        total += item_total
        completed += item_completed
        failed += item_failed
        statuses.append(str(batch.status))
        print(
            f"  {batch.id}: {batch.status:<11} completed={item_completed}/{item_total} "
            f"failed={item_failed} remaining={remaining} elapsed={_duration(elapsed)}",
            flush=True,
        )
    remaining = max(0, total - completed - failed)
    print(
        f"  TOTAL: completed={completed}/{total} failed={failed} remaining={remaining}",
        flush=True,
    )
    return bool(statuses) and all(status in TERMINAL for status in statuses)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--state", required=True)
    parser.add_argument("--watch", type=float, default=0, help="Refresh interval in seconds; 0 prints once")
    args = parser.parse_args()
    if args.watch < 0:
        parser.error("--watch cannot be negative")
    state_path = Path(args.state)
    client = OpenAI()
    while True:
        report(client, state_path)
        if args.watch == 0:
            return
        time.sleep(args.watch)


if __name__ == "__main__":
    main()

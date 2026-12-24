#!/usr/bin/env python3
"""Summarize the 15 VixSTORY extraction+anchors model subsets."""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

PATTERN = "*-extraction-anchors-raw-fallback-bm25-0.3-reformulated/metrics.json"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, required=True)
    args = parser.parse_args()

    metric_paths = sorted((args.root / "runs").glob(PATTERN))
    if len(metric_paths) != 15:
        raise ValueError(f"expected 15 completed configurations, found {len(metric_paths)}")

    rows = []
    for path in metric_paths:
        metrics = json.loads(path.read_text(encoding="utf-8"))
        rows.append({"configuration": path.parent.name, **metrics})

    metric_names = list(rows[0].keys())[1:]
    with (args.root / "full-configs-benchmark.csv").open(
        "w", encoding="utf-8", newline="",
    ) as stream:
        writer = csv.DictWriter(stream, fieldnames=["configuration", *metric_names])
        writer.writeheader()
        writer.writerows(rows)

    best = {
        metric: {
            "configuration": max(rows, key=lambda row: row[metric])["configuration"],
            "value": max(row[metric] for row in rows),
        }
        for metric in metric_names
    }
    (args.root / "full-configs-best-by-metric.json").write_text(
        json.dumps(best, ensure_ascii=False, indent=2), encoding="utf-8",
    )
    print(json.dumps(best, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

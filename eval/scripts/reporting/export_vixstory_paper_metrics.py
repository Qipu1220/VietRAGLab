#!/usr/bin/env python3
"""Export VixSTORY results using the EACL 2026 paper's reporting columns."""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

RUN_PATTERN = "*-extraction-anchors-raw-fallback-bm25-0.3-reformulated/metrics.json"
METRICS = {
    "P@1": "Precision@1",
    "R@10": "Recall@10",
    "MRR@10": "MRR@10",
    "nDCG@10": "nDCG@10",
    "R@20": "Recall@20",
}

# Table 4 / Table 16 of Nguyen & Quan (Findings of EACL 2026).
# These are the best reported VlogQA values for each metric, not one shared run.
PAPER_VLOGQA_BEST = {
    "P@1": {"value": 30.70, "method": "Jina v3 + BM25 (RRF)"},
    "R@10": {"value": 61.80, "method": "Snowflake Arctic Embed L v2 + BM25 (alpha)"},
    "MRR@10": {"value": 39.53, "method": "Jina v3 + BM25 (alpha)"},
    "nDCG@10": {"value": 44.73, "method": "Jina v3 + BM25 (alpha)"},
    "R@20": {"value": 69.90, "method": "Jina v3 + BM25 (RRF)"},
}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, required=True)
    args = parser.parse_args()

    metric_paths = sorted((args.root / "runs").glob(RUN_PATTERN))
    if len(metric_paths) != 15:
        raise ValueError(f"expected 15 completed configurations, found {len(metric_paths)}")

    rows = []
    for path in metric_paths:
        raw = json.loads(path.read_text(encoding="utf-8"))
        rows.append({
            "configuration": path.parent.name,
            **{label: 100.0 * float(raw[key]) for label, key in METRICS.items()},
        })

    csv_path = args.root / "full-configs-paper-metrics.csv"
    with csv_path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=["configuration", *METRICS])
        writer.writeheader()
        writer.writerows(rows)

    comparison = {}
    for label in METRICS:
        current = max(rows, key=lambda row: row[label])
        paper = PAPER_VLOGQA_BEST[label]
        comparison[label] = {
            "vixstory_value_percent": current[label],
            "vixstory_configuration": current["configuration"],
            "paper_vlogqa_value_percent": paper["value"],
            "paper_vlogqa_method": paper["method"],
            "difference_percentage_points": current[label] - paper["value"],
        }

    payload = {
        "paper": {
            "title": "Which Works Best for Vietnamese? A Practical Study of Information Retrieval Methods across Domains",
            "venue": "Findings of EACL 2026",
            "url": "https://aclanthology.org/2026.findings-eacl.110/",
            "reference_dataset": "VlogQA",
            "table": "Table 4 / Table 16",
        },
        "current_dataset": "VixSTORY",
        "comparison": comparison,
        "comparability_warning": (
            "Indicative only: the paper does not evaluate VixSTORY. Its VlogQA protocol uses a "
            "1,000-pair deduplicated standardized subset with original queries and raw documents; "
            "this VixSTORY run uses 4,624 queries, 6,796 documents, multi-gold qrels, reformulated "
            "queries, transformed representations with raw fallback, multi-model fusion, and BM25 0.3."
        ),
    }
    json_path = args.root / "paper-original-comparison.json"
    json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    markdown = [
        "# VixSTORY vs. EACL 2026 paper",
        "",
        "| Metric | VixSTORY best | Configuration | Paper VlogQA best | Paper method | Difference (pp) |",
        "|---|---:|---|---:|---|---:|",
    ]
    for label, row in comparison.items():
        markdown.append(
            f"| {label} | {row['vixstory_value_percent']:.2f}% | "
            f"{row['vixstory_configuration']} | {row['paper_vlogqa_value_percent']:.2f}% | "
            f"{row['paper_vlogqa_method']} | {row['difference_percentage_points']:+.2f} |"
        )
    markdown.extend([
        "",
        "> **Not directly comparable.** The paper does not evaluate VixSTORY. The paper's VlogQA "
        "results use a 1,000-pair deduplicated subset, original queries, and raw documents. The "
        "current VixSTORY run uses 4,624 queries, 6,796 documents, multi-gold qrels, reformulated "
        "queries, extraction/anchor representations with raw fallback, multi-model fusion, and BM25 0.3.",
        "",
        "Source: Nguyen & Quan, Findings of EACL 2026, Table 4 / Table 16.",
    ])
    (args.root / "paper-original-comparison.md").write_text(
        "\n".join(markdown) + "\n", encoding="utf-8",
    )
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

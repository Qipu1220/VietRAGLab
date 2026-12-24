"""Collect completed run metrics, bootstrap comparisons and rerank timing."""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

from vietraglab.artifacts import load_artifact


def _flatten(value, prefix):
    if not isinstance(value, dict):
        return {prefix: value}
    result = {}
    for key, child in value.items():
        result.update(_flatten(child, f"{prefix}.{key}"))
    return result


def summarize(runs_dir: Path, output: Path) -> int:
    rows = []
    for metric_path in sorted(runs_dir.rglob("metrics.json")):
        directory = metric_path.parent
        artifact = load_artifact(str(directory / "artifact.json.gz"))
        meta = artifact.metadata
        reranker = meta.get("reranker") if isinstance(meta.get("reranker"), dict) else {}
        row = {
            "run": directory.relative_to(runs_dir).as_posix(),
            "stage": "rerank" if "reranker_model" in meta else "rag",
            "method": meta.get("method", ""),
            "dense_model": meta.get("dense_model", ""),
            "dense_branches": json.dumps(meta.get("dense_branches") or [], ensure_ascii=False, sort_keys=True),
            "dense_weights": json.dumps(meta.get("dense_weights") or [], ensure_ascii=False),
            "alpha": meta.get("alpha", ""),
            "query_mode": meta.get("query_mode") or (
                "reformulated" if meta.get("query_reformulation") else "original"
            ),
            "reranker_model": meta.get("reranker_model", ""),
            "reranker_name": meta.get("reranker_name", ""),
            "reranker_backend": meta.get("reranker_backend", ""),
            "reranker_max_length": reranker.get("max_length", ""),
            "reranker_truncation": reranker.get("truncation", ""),
            "num_queries": len(artifact.questions),
            "num_documents": len(artifact.contexts),
            "candidate_depth": min(map(len, artifact.rankings), default=0),
            **json.loads(metric_path.read_text(encoding="utf-8")),
        }
        timing = directory / "timing.json"
        if timing.exists():
            row.update({f"timing.{key}": value for key, value in json.loads(timing.read_text(encoding="utf-8")).items()})
        usage = directory / "usage.json"
        if usage.exists():
            row.update(_flatten(json.loads(usage.read_text(encoding="utf-8")), "usage"))
        comparison = directory / "comparison.json"
        if comparison.exists():
            for metric, values in json.loads(comparison.read_text(encoding="utf-8")).items():
                row.update({f"comparison.{metric}.{key}": value for key, value in values.items()})
        rows.append(row)
    if not rows:
        raise ValueError(f"no completed metrics.json runs found under {runs_dir}")
    labels = ["run", "stage", "method", "dense_model", "dense_branches", "dense_weights",
              "alpha", "query_mode", "reranker_name",
              "reranker_backend", "reranker_model", "reranker_max_length",
              "reranker_truncation", "num_queries", "num_documents", "candidate_depth"]
    columns = labels + sorted(set().union(*(row.keys() for row in rows)) - set(labels))
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)
    return len(rows)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runs-dir", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    count = summarize(args.runs_dir, args.output)
    print(f"Wrote {count} runs to {args.output}; no cross-dataset averages were computed.")


if __name__ == "__main__":
    main()

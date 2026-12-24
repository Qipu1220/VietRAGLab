"""Generate the review inventory and pending checklist from the executable matrix."""

import argparse
import json
import re
from collections import Counter
from pathlib import Path

from .experiment_matrix import DATASETS, MODELS, build_matrix

MODEL_LABELS = {"e5": "E5", "openai": "OpenAI", "aiteamvn": "AITeamVN", "jina": "Jina"}


def render_checklist(config, rows):
    counts = Counter(row["plan"] for row in rows)
    lines = [
        "# Experiment checklist — complete retrieval cross-product", "",
        f"Campaign: `{config['campaign_id']}`. Matrix: `cross-product-v3`.",
        f"**PLANNED: {len(rows):,} unchecked dataset/method items; no production completion is inferred.**", "",
        "Sources: [design](README.md), [execution inventory](methods.csv), [core coverage](coverage.csv).", "",
        "## Completion and resume", "",
        "Check a row only after validating its attempt's successful execution status, artifact, metrics,",
        "timing, latency samples, ranks, usage, input/output hashes and query provenance. Record the",
        "validated attempt path. Keep blocked/failed/interrupted rows unchecked; missing scores are not zero.",
        "`process.json`, `execution.log.jsonl` and per-attempt `checkpoint.sqlite` retain progress.",
        "Rerun the same command with unchanged bindings/code/environment to resume committed samples.",
        "Keep `.writer.lock`; use `make campaign-status` to probe actual writer liveness.", "",
        "All rows exclude reranking. BM25 always uses the frozen raw parent corpus and the same query",
        "mode as dense retrieval. Dense/BM25 weights: 0.7/0.3; each selected model/representation has",
        "equal weight. Explicit raw+transformed channels are declared experiments, never raw fallback.",
        "Cached search excludes live inference, checkpoint IO and interruption gaps. Quality completion",
        "does not certify Full Solution, live latency or offline producer-cost measurement.", "",
        "## Coverage and reuse", "",
        "Per dataset: 15 non-empty model subsets × 7 non-empty representation subsets × 2 query modes",
        "× 2 retrieval lanes = 420 dense cells, plus BM25-only original/reformulated = 422 core cells.",
        "Plan 2's independent single-model/single-representation grid has 48 cells: eight raw/original",
        "cells reuse the exact Plan 1 dense/hybrid controls. Plan 2 therefore executes 40 additional",
        "dense cells plus one reformulated BM25-only control. These references are explicit in coverage.csv.", "",
        "| Plan | Items |", "|---|---:|",
        *[f"| {name} | {counts[key]:,} |" for key, name in (
            ("paper", "1 — paper controls"), ("individual", "2 — independent branches"),
            ("combinations", "3 — model/representation combinations"))],
        f"| Total | {len(rows):,} |", "",
    ]
    for plan, title in (("paper", "Plan 1 — paper-method controls"),
                        ("individual", "Plan 2 — independent branches"),
                        ("combinations", "Plan 3 — complete combinations")):
        lines += [f"## {title} — {counts[plan]:,} experiments", ""]
        for group, datasets in (("Table 10", DATASETS[:4]), ("Table 11", DATASETS[4:])):
            lines += [f"### {group}", ""]
            for dataset in datasets:
                items = [r for r in rows if r["plan"] == plan and r["dataset"] == dataset]
                if not items:
                    continue
                lines += [f"#### {dataset} — {len(items)} experiments", ""]
                previous_models = None
                for row in items:
                    models = tuple(row["models"])
                    label = " + ".join(MODEL_LABELS.get(m, m) for m in models) or "No dense encoder"
                    if models != previous_models:
                        lines += [f"##### {label}", ""]
                        previous_models = models
                    lane = "Dense only" if not row["lexical"] else f"{row['lexical'].upper()} / {row['fusion']}"
                    lines += [f"- [ ] `{dataset}/{row['id']}` — {label}; {' + '.join(row['representations'])}; "
                              f"{row['query_mode']} query; {lane}. Evidence: _pending_."]
                lines += [""]
    return "\n".join(lines)


def write_inventory(config, directory):
    from .experiment_campaign import write_csv

    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    rows = build_matrix(config)
    checklist = directory / "CHECKLIST.md"
    if checklist.exists():
        old = checklist.read_text()
        if re.search(r"^- \[[xX]\]", old, re.MULTILINE) or re.search(r"Evidence:\s*(?!_pending_\.)\S", old):
            raise ValueError("checklist has recorded evidence; preserve it before generating another inventory")
    write_csv(directory / "methods.csv", rows)
    coverage = [row for row in rows if set(row["models"]).issubset(MODELS)
                and row["lexical"] in (None, "bm25") and row["fusion"] != "rrf"]
    write_csv(directory / "coverage.csv", [{
        "dataset": row["dataset"], "models": row["models"], "representations": row["representations"],
        "query_mode": row["query_mode"], "lexical": row["lexical"], "plan": row["plan"], "method": row["id"],
        "independent_grid_reference": bool(len(row["models"]) == 1 and len(row["representations"]) == 1),
        "reused_from_plan1": row["plan"] == "paper",
    } for row in coverage])
    # Reviewed inventories are repository text; keep Git-friendly LF endings.
    for name in ("methods.csv", "coverage.csv"):
        path = directory / name
        path.write_bytes(path.read_bytes().replace(b"\r\n", b"\n"))
    checklist.write_text(render_checklist(config, rows), encoding="utf-8")
    return rows


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args(argv)
    rows = write_inventory(json.loads(args.config.read_text()), args.output_dir)
    print(f"Generated {len(rows)} experiment items under {args.output_dir}")


if __name__ == "__main__":
    main()

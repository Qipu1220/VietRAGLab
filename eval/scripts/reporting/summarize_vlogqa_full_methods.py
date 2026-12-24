#!/usr/bin/env python3
"""Validate and summarize the complete VlogQA reformulated-query matrix."""

from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import html
import json
import os
from pathlib import Path

from vietraglab.evaluation.selection import select_winners, selected_run_paths
from vietraglab.evaluation.verification import verify_rerank

METRICS = ("P@1", "R@10", "MRR@10", "nDCG@10", "R@20", "R@50")
SOURCE_METRICS = {
    "P@1": "Precision@1",
    "R@10": "Recall@10",
    "MRR@10": "MRR@10",
    "nDCG@10": "nDCG@10",
    "R@20": "Recall@20",
    "R@50": "Recall@50",
}


def read_json(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as stream:
        return json.load(stream)


def validate_artifact(path: Path) -> dict:
    with gzip.open(path, "rt", encoding="utf-8") as stream:
        artifact = json.load(stream)
    metadata = artifact.get("metadata") or {}
    questions = artifact.get("questions") or []
    if metadata.get("query_mode") != "reformulated":
        raise SystemExit(f"not reformulated: {path}")
    if not isinstance(metadata.get("query_reformulation"), dict):
        raise SystemExit(f"missing reformulation provenance: {path}")
    if artifact.get("dense_questions") != questions:
        raise SystemExit(f"dense query mismatch: {path}")
    if len(artifact.get("original_questions") or []) != len(questions):
        raise SystemExit(f"original query cardinality mismatch: {path}")
    return artifact


def metric_values(payload: dict) -> dict[str, float]:
    source = payload.get("metrics", payload)
    result = {}
    for name, source_name in SOURCE_METRICS.items():
        value = source.get(source_name)
        if value is None:
            raise SystemExit(f"metric {source_name} is absent")
        result[name] = float(value)
    return result


def method_label(name: str) -> str:
    return (
        name.removesuffix("-reformulated")
        .replace("all-models", "E5 + OpenAI + AITeamVN + Jina")
        .replace("aiteamvn", "AITeamVN")
        .replace("openai", "OpenAI")
        .replace("jina", "Jina")
        .replace("e5", "E5")
        .replace("-multi", "")
        .replace("-bm25-hybrid", " + BM25")
        .replace("-dense", " dense")
        .replace("-", " + ")
    )


def render_html(rows: list[dict], coverage: dict) -> str:
    stages = tuple(dict.fromkeys(str(row["stage"]) for row in rows))
    best_values = {
        stage: {metric: max(row[metric] for row in rows if row["stage"] == stage) for metric in METRICS}
        for stage in stages
    }
    body_rows = []
    for stage in stages:
        stage_rows = sorted(
            (row for row in rows if row["stage"] == stage),
            key=lambda row: (row["nDCG@10"], row["MRR@10"]),
            reverse=True,
        )
        body_rows.append(
            f'<tr class="group"><td colspan="9">{stage.title()} · {len(stage_rows)} methods</td></tr>'
        )
        for row in stage_rows:
            method = html.escape(str(row["method"]))
            relative = html.escape(str(row["metrics_path"]), quote=True)
            cells = []
            for metric in METRICS:
                css = ' class="best"' if row[metric] == best_values[stage][metric] else ""
                cells.append(f"<td{css}>{row[metric] * 100:.2f}</td>")
            body_rows.append(
                "<tr>"
                f'<td class="method"><strong>{html.escape(method_label(str(row["method"])))}</strong>'
                f"<small>{method}</small></td>"
                f'<td><span class="badge {stage}">{stage}</span></td>'
                + "".join(cells)
                + f'<td class="source"><a href="{relative}">metrics.json</a></td></tr>'
            )
    return f"""<!doctype html>
<html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>VlogQA · all experimental methods</title>
<style>
:root{{--ink:#17212b;--muted:#667085;--rule:#26333f;--paper:#fffefb;--wash:#f4f6f7;--blue:#175cd3;--green:#067647}}
*{{box-sizing:border-box}} body{{margin:0;background:#e9edf0;color:var(--ink);font:14px/1.45 Inter,system-ui,sans-serif;font-variant-numeric:tabular-nums}}
main{{width:min(1450px,calc(100% - 32px));margin:24px auto;padding:34px 38px 48px;background:var(--paper);box-shadow:0 10px 30px #10182818}}
h1{{margin:0 0 7px;font:700 28px/1.2 Georgia,serif}} p{{color:var(--muted)}} .cards{{display:grid;grid-template-columns:repeat(4,1fr);gap:10px;margin:20px 0}}
.card{{padding:14px;border:1px solid #d0d5dd;background:var(--wash)}} .card strong{{display:block;font:700 24px Georgia,serif}} .card span{{color:var(--muted);font-size:12px}}
.table-wrap{{overflow:auto}} table{{width:100%;min-width:1050px;border-collapse:collapse}} th,td{{padding:7px 8px;border-bottom:1px solid #d0d5dd;text-align:right}}
thead th{{border-top:2px solid var(--rule);border-bottom:1px solid var(--rule);font:700 12px Georgia,serif;white-space:nowrap}} th:first-child,td:first-child{{text-align:left}}
.group td{{padding-top:12px;background:var(--wash);border-top:2px solid var(--rule);font:700 14px Georgia,serif;text-align:left}}
.method{{min-width:330px}} .method strong,.method small{{display:block}} .method small{{color:var(--muted)}} .best{{font-weight:800;background:#eef4ff}}
.badge{{padding:2px 7px;border-radius:999px;font-size:10px;font-weight:700}} .retrieval{{color:var(--blue);background:#eef4ff}} .rerank{{color:var(--green);background:#ecfdf3}}
.source{{text-align:left;white-space:nowrap}} a{{color:var(--blue);text-decoration:none}} .note{{padding:12px 14px;border-left:4px solid var(--blue);background:#eef4ff;color:var(--ink)}}
@media(max-width:800px){{main{{width:100%;margin:0;padding:20px 14px}}.cards{{grid-template-columns:repeat(2,1fr)}}}}
</style></head><body><main>
<h1>VlogQA · benchmark đầy đủ mọi experimental method</h1>
<p>Query formula dùng chung cho dense và BM25; corpus retrieval dùng extraction + anchors. Metric hiển thị theo phần trăm, best được tô riêng trong từng stage.</p>
<div class="cards"><div class="card"><strong>{coverage['retrieval_methods']}</strong><span>retrieval methods</span></div><div class="card"><strong>{coverage['reranked_methods']}</strong><span>reranked hybrid methods</span></div><div class="card"><strong>1,230</strong><span>queries / documents</span></div><div class="card"><strong>100 → 50</strong><span>retrieval candidates → rerank top-k</span></div></div>
<p class="note"><strong>Protocol:</strong> 1 BM25 + 15 dense subsets + 15 dense/BM25 hybrids. Báo cáo này là benchmark retrieval-only, chưa tính rerank. Dense/BM25 = 0.7/0.3, extraction/anchors = 0.5/0.5, Qdrant prefetch 500, HNSW ef 192.</p>
<div class="table-wrap"><table><thead><tr><th>Method</th><th>Stage</th><th>P@1</th><th>R@10</th><th>MRR@10</th><th>nDCG@10</th><th>R@20</th><th>R@50</th><th>Artifact</th></tr></thead><tbody>
{''.join(body_rows)}
</tbody></table></div></main></body></html>"""


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--runs-dir", type=Path, required=True)
    parser.add_argument("--selection", type=Path)
    parser.add_argument("--mode", choices=("selected", "all-hybrid"), default="selected")
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument(
        "--retrieval-only", action="store_true",
        help="Summarize the 31 retrieval methods without requiring or including rerank outputs",
    )
    args = parser.parse_args()

    retrieval_dirs = sorted(
        path for path in args.runs_dir.iterdir()
        if path.is_dir()
        and path.name.endswith("-reformulated")
        and (path / "metrics.json").is_file()
        and (path / "artifact.json.gz").is_file()
    )
    expected_retrieval = 31
    if len(retrieval_dirs) != expected_retrieval:
        raise SystemExit(
            f"expected {expected_retrieval} reformulated retrieval methods, "
            f"found {len(retrieval_dirs)}"
        )

    if args.retrieval_only:
        rerank_sources = set()
        selection = None
    elif args.mode == "selected":
        if args.selection is None:
            raise SystemExit("selected report requires --selection")
        selection = read_json(args.selection)
        if select_winners(args.runs_dir) != selection:
            raise SystemExit("selection does not match current complete retrieval matrix")
        rerank_sources = {path.resolve() for path in selected_run_paths(selection)}
    else:
        selection = None
        rerank_sources = {path.resolve() for path in retrieval_dirs if "hybrid" in path.name}

    rows: list[dict] = []
    hybrid_count = 0
    rerank_count = 0
    for run_dir in retrieval_dirs:
        source_artifact = run_dir / "artifact.json.gz"
        validate_artifact(source_artifact)
        rows.append({
            "stage": "retrieval",
            "method": run_dir.name,
            "metrics_path": os.path.relpath(run_dir / "metrics.json", args.output_dir),
            **metric_values(read_json(run_dir / "metrics.json")),
        })
        if "hybrid" in run_dir.name:
            hybrid_count += 1
        if run_dir.resolve() not in rerank_sources:
            continue
        rerank_dir = run_dir / "rerank" / "rerank-v4.0-pro-top50"
        metrics_path = rerank_dir / "metrics.json"
        artifact_path = rerank_dir / "artifact.json.gz"
        comparison_path = rerank_dir / "comparison.json"
        for required in (metrics_path, artifact_path, comparison_path):
            if not required.is_file():
                raise SystemExit(f"missing rerank output: {required}")
        verify_rerank(rerank_dir, run_dir)
        rerank_artifact = validate_artifact(artifact_path)
        expected_hash = hashlib.sha256(source_artifact.read_bytes()).hexdigest()
        actual_hash = (rerank_artifact.get("metadata") or {}).get("source_artifact_sha256")
        if actual_hash != expected_hash:
            raise SystemExit(f"rerank source hash mismatch: {artifact_path}")
        rows.append({
            "stage": "rerank",
            "method": run_dir.name,
            "metrics_path": os.path.relpath(metrics_path, args.output_dir),
            **metric_values(read_json(metrics_path)),
        })
        rerank_count += 1

    expected_reranks = len(rerank_sources)
    if hybrid_count != 15 or rerank_count != expected_reranks:
        raise SystemExit(
            f"expected 15 hybrid and {expected_reranks} reranked methods; got "
            f"{hybrid_count} and {rerank_count}"
        )

    args.output_dir.mkdir(parents=True, exist_ok=True)
    csv_path = args.output_dir / "all-methods-benchmark.csv"
    with csv_path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=("stage", "method", *METRICS), extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)

    best = {}
    stages = ("retrieval",) if args.retrieval_only else ("retrieval", "rerank")
    for stage in stages:
        stage_rows = [row for row in rows if row["stage"] == stage]
        best[stage] = {
            metric: {
                "method": max(stage_rows, key=lambda row: row[metric])["method"],
                "value": max(row[metric] for row in stage_rows),
            }
            for metric in METRICS
        }
    payload = {
        "coverage": {
            "retrieval_methods": len(retrieval_dirs),
            "hybrid_methods": hybrid_count,
            "reranked_methods": rerank_count,
            "rerank_scope": args.mode if not args.retrieval_only else "none",
            "selected_winner_count": len(selection["selected_methods"]) if selection else None,
            "primary_reranked_separately": not selection["strict_full_solution_primary"]["selected_winner"] if selection else False,
            "query_mode": "reformulated",
        },
        "best": best,
        "rows": rows,
    }
    (args.output_dir / "all-methods-benchmark.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    (args.output_dir / "vlogqa-all-methods.html").write_text(
        render_html(rows, payload["coverage"]),
        encoding="utf-8",
    )
    print(json.dumps(payload["coverage"], ensure_ascii=False))


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Generate the complete per-dataset experiment matrix HTML report."""

from __future__ import annotations

import gzip
import html
import json
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
OUTPUTS = ROOT / "eval" / "outputs"
REPORT = ROOT / "eval" / "reports" / "best-pipeline-solutions.html"
INVENTORY = ROOT / "eval" / "reports" / "best-pipeline-solutions.json"
METRICS = ("P@1", "R@10", "MRR@10", "nDCG@10", "R@20", "R@50")
SOURCE_METRICS = {
    "P@1": "Precision@1", "R@10": "Recall@10", "MRR@10": "MRR@10",
    "nDCG@10": "nDCG@10", "R@20": "Recall@20", "R@50": "Recall@50",
}
DATASET_NAMES = {
    "zalolegalqa": "ZaloLegalQA", "vinewsqa": "ViNewsQA", "vlogqa": "VlogQA",
    "vixstory": "VixSTORY", "vimedaqa": "ViMedAQA", "virhe4qa": "ViRHE4QA",
    "vire4mrc": "ViRe4MRC", "vihermes": "ViHERMES", "csconda": "CSConDa",
    "educoqa": "EduCoQA", "alqac": "ALQAC",
}
DATASET_ORDER = (
    "ALQAC", "CSConDa", "EduCoQA", "ViHERMES", "ViMedAQA", "ViNewsQA",
    "ViRe4MRC", "ViRHE4QA", "VixSTORY", "VlogQA", "ZaloLegalQA",
)


@dataclass
class Experiment:
    dataset: str
    method: str
    query: str
    corpus: str
    stage: str
    scope: str
    num_queries: int
    num_documents: int
    backend: str
    metrics: dict[str, float | None]
    path: Path
    run_name: str
    mirrors: list[Path] = field(default_factory=list)

    def signature(self) -> tuple[Any, ...]:
        return (
            self.dataset, self.method, self.query, self.corpus, self.stage,
            self.num_queries, self.num_documents, self.backend,
            *(round(value, 14) if value is not None else None for value in (self.metrics[name] for name in METRICS)),
        )


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def read_artifact_metadata(path: Path) -> dict:
    with gzip.open(path, "rt", encoding="utf-8") as stream:
        payload = json.load(stream)
    return dict(payload.get("metadata") or {})


def dataset_name(path: Path, metadata: dict) -> str | None:
    declared = str(metadata.get("dataset") or "")
    if declared:
        folded = declared.lower().replace("_", "").replace("-", "")
        for key, value in DATASET_NAMES.items():
            if key in folded:
                return value
    folded_path = str(path).lower().replace("_", "").replace("-", "")
    for key, value in DATASET_NAMES.items():
        if key in folded_path:
            return value
    return None


def short_model(model: str) -> str:
    value = model.lower()
    if "text-embedding-3" in value or value == "openai":
        return "OpenAI"
    if "aiteamvn" in value or "vietnamese_embedding" in value:
        return "AITeamVN"
    if "jina" in value:
        return "Jina"
    if "e5" in value:
        return "E5"
    return model.rsplit("/", 1)[-1] if model else "Dense"


def dense_models(metadata: dict, run_name: str) -> list[str]:
    models: list[str] = []
    for branch in metadata.get("dense_branches") or []:
        model = str(branch.get("model") or branch.get("backend") or "")
        if model:
            models.append(short_model(model))
    for key in ("dense_model", "secondary_dense_model"):
        model = str(metadata.get(key) or "")
        if model:
            models.append(short_model(model))
    if not models:
        for token, label in (("e5", "E5"), ("openai", "OpenAI"), ("aiteamvn", "AITeamVN"), ("jina", "Jina")):
            if token in run_name.lower():
                models.append(label)
    return list(dict.fromkeys(models))


def run_name(path: Path) -> str:
    parts = path.parts
    if "runs" not in parts:
        return path.parent.name
    index = parts.index("runs")
    return parts[index + 1] if index + 1 < len(parts) else path.parent.name


def describe_method(metadata: dict, name: str, reranked: bool) -> str:
    raw_method = str(metadata.get("method") or name).lower()
    models = dense_models(metadata, name)
    bm25 = "hybrid" in raw_method or raw_method == "bm25" or "bm25" in name.lower()
    dense = raw_method != "bm25" and name.lower() not in {"bm25", "bm25-reformulated", "bm25-bilingual"}
    if not dense and bm25:
        label = "BM25"
    elif models:
        label = " + ".join(models)
        label += " + BM25" if bm25 else " dense"
    else:
        label = name.replace("-", " ")
    if reranked:
        reranker = str(metadata.get("reranker_model") or "reranker")
        label += f" → {reranker}"
    return label


def describe_query(metadata: dict, path: Path) -> str:
    mode = str(metadata.get("query_mode") or "").lower()
    if not mode and metadata.get("query_reformulation"):
        mode = "reformulated"
    if not mode:
        text = str(path).lower()
        mode = "bilingual" if "bilingual" in text else "reformulated" if "reformulated" in text else "original"
    if mode == "bilingual":
        return "formula · legacy bilingual"
    if mode == "reformulated":
        return "query formula"
    return "original query"


def describe_corpus(metadata: dict) -> str:
    method = str(metadata.get("method") or "").lower()
    branches = metadata.get("dense_branches") or []
    paired_transform = bool(metadata.get("extraction_index") and metadata.get("anchor_index"))
    if method.startswith("transformed") or branches or paired_transform:
        has_raw = any(branch.get("raw_index") for branch in branches)
        fallback = bool(metadata.get("raw_fallback_only")) or "fallback" in method
        mixed = "mixed" in method or (has_raw and not fallback)
        if fallback:
            return "extraction + anchors · raw fallback"
        if mixed:
            return "raw + extraction + anchors"
        return "extraction + anchors"
    return "raw corpus index"


def describe_stage(metadata: dict, reranked: bool) -> str:
    if reranked:
        model = str(metadata.get("reranker_model") or "reranker")
        top_k = metadata.get("reranker_top_k")
        return f"rerank · {model}" + (f" · top {top_k}" if top_k else "")
    alpha = metadata.get("bm25_alpha", metadata.get("alpha"))
    method = str(metadata.get("method") or "").lower()
    if alpha is not None and ("hybrid" in method or metadata.get("bm25_alpha") is not None):
        return f"retrieval · dense {float(alpha):.1f} / BM25 {1-float(alpha):.1f}"
    return "retrieval"


def preferred(left: Experiment, right: Experiment) -> Experiment:
    def rank(item: Experiment) -> tuple[int, int, float]:
        text = str(item.path)
        return (int("/docker/" in text), int("transformed" in text), item.path.stat().st_mtime)
    return right if rank(right) > rank(left) else left


def collect() -> tuple[list[Experiment], int]:
    unique: dict[tuple[Any, ...], Experiment] = {}
    raw_count = 0
    for metrics_path in sorted(OUTPUTS.rglob("metrics.json")):
        # Research campaigns use their own matrix and protocol grouping.
        if metrics_path.is_relative_to(OUTPUTS / "campaigns"):
            continue
        payload = read_json(metrics_path)
        source = payload.get("metrics", payload)
        if "nDCG@10" not in source:
            continue
        artifact_path = metrics_path.parent / "artifact.json.gz"
        if not artifact_path.is_file():
            continue
        metadata = read_artifact_metadata(artifact_path)
        dataset = dataset_name(metrics_path, metadata)
        if dataset is None:
            continue
        raw_count += 1
        name = run_name(metrics_path)
        reranked = "rerank" in metrics_path.parts
        num_queries = int(metadata.get("num_queries") or 0)
        num_documents = int(metadata.get("num_documents") or metadata.get("indexed_num_documents") or 0)
        experiment = Experiment(
            dataset=dataset,
            method=describe_method(metadata, name, reranked),
            query=describe_query(metadata, metrics_path),
            corpus=describe_corpus(metadata),
            stage=describe_stage(metadata, reranked),
            scope=f"{num_queries:,} q / {num_documents:,} d" if num_queries and num_documents else "scope n/a",
            num_queries=num_queries,
            num_documents=num_documents,
            backend=str(metadata.get("vector_search_backend") or metadata.get("bm25_backend") or "local"),
            metrics={
                label: float(source[source_label]) if source.get(source_label) is not None else None
                for label, source_label in SOURCE_METRICS.items()
            },
            path=metrics_path,
            run_name=name,
        )
        signature = experiment.signature()
        if signature not in unique:
            unique[signature] = experiment
            continue
        current = unique[signature]
        chosen = preferred(current, experiment)
        rejected = current if chosen is experiment else experiment
        chosen.mirrors = [*current.mirrors, *experiment.mirrors, rejected.path]
        unique[signature] = chosen
    return list(unique.values()), raw_count


def metric_link(path: Path) -> str:
    return "../" + path.relative_to(ROOT / "eval").as_posix()


def render_matrix(dataset: str, rows: list[Experiment]) -> str:
    rows = sorted(rows, key=lambda row: (
        -row.num_queries, row.query, row.corpus, "rerank" not in row.stage, row.method.lower(), row.run_name,
    ))
    body = []
    for row in rows:
        metric_cells = "".join(
            f"<td>{value * 100:.2f}</td>" if value is not None else '<td class="missing">—</td>'
            for value in (row.metrics[name] for name in METRICS)
        )
        mirrors = f'<small>+{len(row.mirrors)} duplicate artifact(s) collapsed</small>' if row.mirrors else ""
        body.append(
            "<tr>"
            f'<td class="method"><strong>{html.escape(row.method)}</strong><small>{html.escape(row.run_name)}</small>{mirrors}</td>'
            f'<td>{html.escape(row.query)}</td><td>{html.escape(row.corpus)}</td>'
            f'<td>{html.escape(row.stage)}</td><td>{html.escape(row.scope)}</td>'
            f"{metric_cells}"
            f'<td class="source"><a href="{metric_link(row.path)}">metrics.json</a></td>'
            "</tr>"
        )
    scopes = sorted({row.num_queries for row in rows if row.num_queries}, reverse=True)
    scope_note = ", ".join(f"{value:,}" for value in scopes)
    return f"""
<section id="{dataset.lower()}"><h2>{dataset}</h2>
<p class="section-note"><strong>{len(rows)} unique configurations</strong> · query scopes: {scope_note or 'n/a'}. Every completed run is listed; artifacts with the same configuration/results are merged into one row.</p>
<div class="table-wrap"><table><thead><tr><th>Method / run</th><th>Query</th><th>Corpus</th><th>Stage</th><th>Scope</th>{''.join(f'<th>{name}</th>' for name in METRICS)}<th>Artifact</th></tr></thead>
<tbody>{''.join(body)}</tbody></table></div></section>"""


def render_best(all_rows: list[Experiment]) -> str:
    body = []
    for dataset in DATASET_ORDER:
        dataset_rows = [row for row in all_rows if row.dataset == dataset]
        if not dataset_rows:
            continue
        full_scope = max(row.num_queries for row in dataset_rows)
        eligible = [row for row in dataset_rows if row.num_queries == full_scope]
        cells = []
        for metric in METRICS:
            available = [row for row in eligible if row.metrics[metric] is not None]
            if not available:
                cells.append('<td class="missing">—<small>not reported</small></td>')
                continue
            best = max(available, key=lambda row: float(row.metrics[metric]))
            cells.append(
                f'<td class="best"><strong>{float(best.metrics[metric]) * 100:.2f}</strong>'
                f'<small>{html.escape(best.method)}</small></td>'
            )
        body.append(
            f'<tr><td class="method"><strong>{dataset}</strong><small>fullest scope: {full_scope:,} queries · {len(eligible)} configs</small></td>'
            + "".join(cells) + "</tr>"
        )
    return f"""
<section id="best"><h2>Best of each dataset by metric</h2>
<p class="section-note">Each cell independently takes the best method within the <strong>scope with the most queries</strong> of the dataset. P@1 and R@50 may therefore belong to different methods; a small sample never overrides the full benchmark.</p>
<div class="table-wrap"><table class="best-table"><thead><tr><th>Dataset / scope</th>{''.join(f'<th>{name}</th>' for name in METRICS)}</tr></thead><tbody>{''.join(body)}</tbody></table></div></section>"""


def render(all_rows: list[Experiment], raw_count: int) -> str:
    grouped = defaultdict(list)
    for row in all_rows:
        grouped[row.dataset].append(row)
    duplicates = raw_count - len(all_rows)
    toc = "".join(
        f'<a href="#{name.lower()}">{name} <span>{len(grouped[name])}</span></a>'
        for name in DATASET_ORDER if grouped[name]
    )
    matrices = "".join(render_matrix(name, grouped[name]) for name in DATASET_ORDER if grouped[name])
    return f"""<!doctype html><html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>VietRAGLab · complete experiment matrices</title><style>
:root{{--ink:#17212b;--muted:#667085;--rule:#25313d;--paper:#fffefb;--wash:#f5f7f8;--blue:#175cd3;--green:#067647}}
*{{box-sizing:border-box}}html{{scroll-behavior:smooth}}body{{margin:0;background:#e9edf0;color:var(--ink);font:13px/1.42 Inter,system-ui,sans-serif;font-variant-numeric:tabular-nums}}
main{{width:min(1780px,calc(100% - 28px));margin:20px auto;padding:32px 36px 50px;background:var(--paper);box-shadow:0 10px 32px #10182818}}
h1{{margin:0 0 7px;font:700 29px/1.2 Georgia,serif}}h2{{margin:34px 0 8px;padding-bottom:7px;border-bottom:2px solid var(--rule);font:700 20px Georgia,serif}}
.subtitle,.section-note{{color:var(--muted)}}.cards{{display:grid;grid-template-columns:repeat(4,1fr);gap:10px;margin:20px 0}}.card{{padding:14px;border:1px solid #d0d5dd;background:var(--wash)}}.card strong{{display:block;font:700 25px Georgia,serif}}.card span{{color:var(--muted);font-size:12px}}
.callout{{padding:12px 14px;border-left:4px solid var(--blue);background:#eef4ff}}nav{{display:flex;flex-wrap:wrap;gap:7px;margin:18px 0}}nav a{{padding:6px 9px;background:var(--wash);color:var(--blue);text-decoration:none;border:1px solid #d0d5dd}}nav span{{color:var(--muted)}}
.table-wrap{{overflow:auto}}table{{width:100%;min-width:1420px;border-collapse:collapse}}th,td{{padding:6px 7px;border-bottom:1px solid #d0d5dd;vertical-align:top;text-align:right}}thead th{{position:sticky;top:0;z-index:1;background:var(--paper);border-top:2px solid var(--rule);border-bottom:1px solid var(--rule);font:700 11px Georgia,serif;white-space:nowrap}}th:first-child,td:first-child{{text-align:left}}
.method{{min-width:270px}}.method strong,.method small,.best small{{display:block}}small{{color:var(--muted)}}td:nth-child(2),td:nth-child(3),td:nth-child(4),td:nth-child(5){{text-align:left;min-width:120px}}.source{{text-align:left;white-space:nowrap}}a{{color:var(--blue)}}tbody tr:hover td{{background:#f8fafb}}.best{{background:#eef4ff}}.best strong{{font-size:15px}}.missing{{color:#98a2b3}}.best-table{{min-width:1150px}}.best-table td:not(:first-child){{text-align:right}}
@media(max-width:900px){{main{{width:100%;margin:0;padding:20px 14px}}.cards{{grid-template-columns:repeat(2,1fr)}}}}@media print{{body{{background:#fff;font-size:8px}}main{{width:100%;margin:0;padding:0;box-shadow:none}}nav{{display:none}}thead th{{position:static}}}}
</style></head><body><main><header><h1>Complete experiment matrices</h1>
<p class="subtitle">Every run with metrics in the workspace, grouped by dataset. The report does not only keep the best; raw/transformed, original/query formula and retrieval/rerank have their own columns.</p></header>
<div class="cards"><div class="card"><strong>{len(grouped)}</strong><span>datasets</span></div><div class="card"><strong>{len(all_rows)}</strong><span>unique experiment configurations</span></div><div class="card"><strong>{raw_count}</strong><span>completed metric artifacts audited</span></div><div class="card"><strong>{duplicates}</strong><span>duplicate artifacts collapsed</span></div></div>
<div class="callout"><strong>How to read:</strong> each dataset table contains every completed configuration. The final best table only considers the largest scope of the dataset and picks the best per metric; nothing is averaged across datasets.</div>
<nav>{toc}<a href="#best">Best by metric</a></nav>{matrices}{render_best(all_rows)}</main></body></html>"""


def main() -> None:
    rows, raw_count = collect()
    REPORT.write_text(render(rows, raw_count), encoding="utf-8")
    inventory = {
        "completed_metric_artifacts": raw_count,
        "unique_experiments": len(rows),
        "duplicates_collapsed": raw_count - len(rows),
        "datasets": {
            dataset: [
                {
                    "method": row.method, "query": row.query, "corpus": row.corpus,
                    "stage": row.stage, "scope": row.scope, "backend": row.backend,
                    "metrics": row.metrics,
                    "artifact": str(row.path.relative_to(ROOT)),
                    "duplicate_artifacts_collapsed": len(row.mirrors),
                }
                for row in sorted((item for item in rows if item.dataset == dataset), key=lambda item: (-item.num_queries, item.method))
            ]
            for dataset in DATASET_ORDER if any(row.dataset == dataset for row in rows)
        },
    }
    INVENTORY.write_text(json.dumps(inventory, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "report": str(REPORT), "datasets": len(inventory["datasets"]),
        "unique_experiments": len(rows), "metric_artifacts": raw_count,
        "duplicates_collapsed": raw_count - len(rows),
    }, ensure_ascii=False))


if __name__ == "__main__":
    main()

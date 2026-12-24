"""Export a read-only, point-in-time quality report from successful attempts."""

import argparse
import csv
import gzip
import hashlib
import html
import json
import math
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from vietraglab.evaluation.experiment_campaign import fingerprint, read_manifest

METRICS = ["Precision@1", "Recall@10", "MRR@10", "nDCG@10", "Recall@20", "Recall@50", "Recall@100"]
LABELS = ["P@1", "R@10", "MRR@10", "nDCG@10", "R@20", "R@50", "R@100"]
PRIMARY = "p3-e5-openai-aiteamvn-jina-extraction-anchors-reformulated-bm25"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def write_csv(path, rows):
    if not rows:
        path.write_text("")
        return
    if "all_metrics_json" in rows[0]:
        rows = [{**r, **json.loads(r["all_metrics_json"])} for r in rows]
    with path.open("w", newline="", encoding="utf-8-sig") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def export(campaign, output):
    output.mkdir(parents=True, exist_ok=False)
    cutoff = datetime.now(ZoneInfo("Asia/Ho_Chi_Minh")).isoformat()
    manifest = read_manifest(campaign)
    runtime_hash = fingerprint(json.loads((campaign / "implementation.json").read_text()))
    # Freeze eligible attempts before reading results; the experiment writer keeps running.
    selected = []
    statuses = []
    for row in manifest["methods"]:
        root = campaign / "datasets" / row["dataset"] / row["plan"] / row["id"]
        attempts = sorted(root.glob("attempt-*/execution.status.json"))
        state = json.loads(attempts[-1].read_text()) if attempts else {"status": "PLANNED"}
        statuses.append({"dataset": row["dataset"], "plan": row["plan"], "method": row["id"],
                         "status": state["status"], "error": state.get("error", ""),
                         "attempt": str(attempts[-1].parent) if attempts else ""})
        if state["status"] == "SUCCEEDED":
            selected.append((row, attempts[-1].parent))
    rows, rejected = [], []
    identities, query_identities, input_hashes = {}, {}, {}
    for index, (row, attempt) in enumerate(selected):
        try:
            hashes = json.loads((attempt / "artifacts.sha256.json").read_text())
            payloads = {}
            for name in ("artifact.json.gz", "metrics.json", "timing.json"):
                payloads[name] = (attempt / name).read_bytes()
                if digest(payloads[name]) != hashes[name]:
                    raise ValueError(f"hash mismatch: {name}")
            artifact = json.loads(gzip.decompress(payloads["artifact.json.gz"]))
            meta = artifact["metadata"]
            if meta.get("campaign_spec_sha256") != manifest["spec_sha256"] or meta.get("method_spec") != row:
                raise ValueError("campaign/method provenance mismatch")
            if meta.get("implementation_sha256") != runtime_hash:
                raise ValueError("implementation provenance mismatch")
            if meta.get("query_mode") != row["query_mode"] or meta.get("candidate_k") != manifest["protocol"]["candidate_k"]:
                raise ValueError("query mode or candidate depth mismatch")
            if meta.get("measurement_kind") != "cached-score-fusion" or meta.get("reranker"):
                raise ValueError("unexpected evaluation boundary")
            if row["query_mode"] == "reformulated" and (not meta.get("query_reformulation") or not artifact.get("original_questions")):
                raise ValueError("missing reformulation provenance")
            dataset_identity = {
                "dataset_identity": meta["dataset_identity"],
                "qrels_qids_sha256": fingerprint([artifact["qids"], artifact["gold_lists"]]),
                "scope": meta["scope"], "backend": meta["vector_search_backend"], "exact": meta.get("exact"),
            }
            ds = row["dataset"]
            if ds in identities and identities[ds] != dataset_identity:
                raise ValueError("dataset/corpus/qrels/backend differs within dataset")
            qkey = (ds, row["query_mode"])
            qhash = fingerprint(artifact["questions"])
            if qkey in query_identities and query_identities[qkey] != qhash:
                raise ValueError("query texts differ within query-mode group")
            query_sources = {}
            for name, expected in meta["input_file_hashes"].items():
                if Path(name).name not in ("dataset.json.gz", "query_reformulations.json"):
                    continue
                if name not in input_hashes:
                    input_hashes[name] = digest(Path(name).read_bytes())
                if input_hashes[name] != expected:
                    raise ValueError("persisted dataset/query source hash mismatch")
                query_sources[name] = expected
            metrics = json.loads(payloads["metrics.json"])
            if any(not math.isfinite(metrics[m]) or not 0 <= metrics[m] <= 1 for m in METRICS):
                raise ValueError("invalid metric value")
            identities[ds] = dataset_identity
            query_identities[qkey] = qhash
            rows.append({"dataset": ds, "plan": row["plan"], "method": row["id"],
                         "query_mode": row["query_mode"], "representations": "+".join(row["representations"]),
                         "representation_group": meta["representation_group"],
                         "models": "+".join(row["models"]) or "none", "lexical": row["lexical"] or "none",
                         "fusion": row["fusion"], "model_weights": json.dumps(row["model_weights"]),
                         "representation_weights": json.dumps(row["representation_weights"]),
                         "dense_weight": row["dense_weight"], "lexical_weight": row["lexical_weight"],
                         "queries": len(artifact["qids"]), **{m: metrics[m] for m in METRICS},
                         "all_metrics_json": json.dumps(metrics, sort_keys=True),
                         "dataset_sha256": meta["dataset_identity"]["dataset_sha256"],
                         "corpus_sha256": meta["dataset_identity"]["corpus_sha256"],
                         "qrels_qids_sha256": dataset_identity["qrels_qids_sha256"],
                         "query_text_sha256": qhash, "dataset_query_source_hashes": json.dumps(query_sources),
                         "artifact_sha256": hashes["artifact.json.gz"], "attempt": str(attempt)})
        except (OSError, ValueError, KeyError) as exc:
            rejected.append({"dataset": row["dataset"], "method": row["id"], "error": str(exc)})
        if (index + 1) % 200 == 0:
            print(f"Checked {index + 1}/{len(selected)} successful attempts", flush=True)
    write_csv(output / "metrics.csv", rows)
    write_csv(output / "status.csv", statuses)
    groups = defaultdict(list)
    for row in rows:
        groups[(row["dataset"], row["plan"], row["query_mode"], row["representations"], row["representation_group"])].append(row)
    best = []
    for group in groups.values():
        score = max(r["MRR@10"] for r in group)
        best.extend(r for r in group if r["MRR@10"] == score)
    write_csv(output / "best-by-group.csv", best)
    counts = defaultdict(Counter)
    for s in statuses:
        counts[s["dataset"]][s["status"]] += 1
    snapshot = {"cutoff": cutoff, "finished_at": datetime.now(ZoneInfo("Asia/Ho_Chi_Minh")).isoformat(),
                "campaign": str(campaign), "campaign_spec_sha256": manifest["spec_sha256"],
                "target": len(statuses), "eligible_successes": len(selected), "reported_successes": len(rows),
                "status_counts": dict(Counter(s["status"] for s in statuses)),
                "datasets": {k: dict(v) for k, v in counts.items()}, "dataset_provenance": identities,
                "rejected": rejected, "verification": "SHA256 of artifacts, metrics and timing; campaign, implementation, query mode, dataset/corpus/qrels and shared query identity; metric ranges. No metric recomputation or new retrieval.",
                "selection": "Exploratory best MRR@10, inclusive ties, separately per dataset/plan/query mode/exact representation/group. Not rerank selection or significance testing.",
                "limitations": "Partial sampled-pairs, seed42, max1000; paper sample identity not verified. Native model output observational policy. Retrieval-only, no rerank. Online retrieval timing pending; cached fusion latency is not online latency. No averages across datasets. Latest historical BLOCKED statuses can remain until retry."}
    (output / "snapshot.json").write_text(json.dumps(snapshot, indent=2, ensure_ascii=False) + "\n")
    render(output, snapshot, rows, best)
    print(json.dumps({k: snapshot[k] for k in ["cutoff", "reported_successes", "target", "datasets", "rejected"]}), flush=True)


def render(output, snapshot, rows, best):
    primary = [r for r in rows if r["method"] == PRIMARY]
    write_csv(output / "fixed-solution.csv", primary)
    summary = ["# Partial campaign quality metrics", "", f"Snapshot cutoff: {snapshot['cutoff']}", "",
               f"Validated successful cases: **{len(rows)}/{snapshot['target']}**. Read-only snapshot; the background job continues.", "",
               snapshot["limitations"], "", snapshot["verification"], "",
               "[Interactive full table](index.html) · [All successful cases CSV](metrics.csv) · [Best by group CSV](best-by-group.csv) · [All target statuses](status.csv) · [Provenance](snapshot.json)", "",
               "| Dataset | Successful | Target | Running | Historical blocked |", "|---|---:|---:|---:|---:|"]
    for ds, counts in snapshot["datasets"].items():
        summary.append(f"| {ds} | {counts.get('SUCCEEDED', 0)} | {sum(counts.values())} | {counts.get('RUNNING', 0)} | {counts.get('BLOCKED', 0)} |")
    summary += ["", "## Fixed configuration across datasets", "",
                "E5 + OpenAI + AITeamVN + Jina, extraction + anchors, reformulated query, dense 0.7 / BM25 0.3; no reranker. Each dataset is reported separately; scores are percentages. Missing datasets are not imputed.", "",
                f"Exact method: `{PRIMARY}`. [CSV](fixed-solution.csv)", "",
                "| Dataset | Queries | P@1 | R@10 | MRR@10 | nDCG@10 | R@20 | R@50 | R@100 |",
                "|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for r in primary:
        summary.append(f"| {r['dataset']} | {r['queries']} | " + " | ".join(f"{100*r[m]:.2f}" for m in METRICS) + " |")
    summary += ["", "## Best observed MRR@10 within each group", "", snapshot["selection"], "",
                "Scores below are percentages; CSV stores fractions. Plans: paper=P1, individual=P2, combinations=P3. Unfinished groups are provisional.", "",
                "| Dataset | Plan | Query | Representation | Method | P@1 | R@10 | MRR@10 | nDCG@10 | R@20 |", "|---|---|---|---|---|---:|---:|---:|---:|---:|"]
    for r in best:
        summary.append("| " + " | ".join(str(r[k]) for k in ["dataset", "plan", "query_mode", "representations", "method"]) + " | " + " | ".join(f"{100*r[m]:.2f}" for m in METRICS[:5]) + " |")
    (output / "README.md").write_text("\n".join(summary) + "\n")
    columns = ["dataset", "plan", "query_mode", "representations", "models", "lexical", "method", "queries"] + METRICS
    body = []
    for r in rows:
        cells = []
        for k in columns:
            value = f"{r[k]*100:.2f}" if k in METRICS else str(r[k])
            cells.append(f"<td>{html.escape(value)}</td>")
        body.append("<tr>" + "".join(cells) + "</tr>")
    filters = []
    for col in ["dataset", "plan", "query_mode", "representations"]:
        opts = ''.join(f'<option>{html.escape(v)}</option>' for v in sorted({str(r[col]) for r in rows}))
        filters.append(f'<label>{col} <select data-col="{columns.index(col)}"><option value="">All</option>{opts}</select></label>')
    heading = ''.join(f'<th tabindex="0">{html.escape(LABELS[METRICS.index(c)] if c in METRICS else c)}</th>' for c in columns)
    document = '''<!doctype html><html lang="en"><meta charset="utf-8"><title>VietRAGLab partial metrics</title>
<style>body{font:14px system-ui;margin:24px;color:#172335;background:#f6f8fc}h1{font-size:24px}.note{max-width:1100px;line-height:1.6}label{display:inline-block;margin:8px}select,input{padding:7px}table{border-collapse:collapse;background:white;width:100%}td,th{padding:8px;border:1px solid #dde3ed;text-align:right;white-space:nowrap}th{position:sticky;top:0;background:#e2eaf7;cursor:pointer}td:nth-child(-n+7){text-align:left}.scroll{overflow:auto;max-height:75vh}a{color:#1753a1}tr:nth-child(even){background:#f1f5fa}</style>
<h1>VietRAGLab — partial quality metrics</h1><p class="note">CUTOFF<br>COUNT validated successful cases. Scores are percentages (0–100). Click a column to sort; filter by dataset, plan, query mode and exact representation. Plans: paper=P1, individual=P2, combinations=P3.</p>
<p class="note">LIMITATIONS</p><p class="note">VERIFICATION</p>
<p><a href="metrics.csv">Full CSV (all stored metrics included)</a> · <a href="best-by-group.csv">Best MRR@10 by group</a> · <a href="status.csv">All target statuses</a> · <a href="snapshot.json">Provenance</a> · <a href="README.md">Summary</a></p>
<div>FILTERS <label>Method <input id="search" placeholder="Search method"></label></div><p id="shown"></p>
<div class="scroll"><table><thead><tr>HEADING</tr></thead><tbody>ROWS</tbody></table></div>
<script>const tbody=document.querySelector('tbody'),rows=[...tbody.rows],selects=[...document.querySelectorAll('select')],search=document.querySelector('#search');function filter(){let n=0;for(const r of rows){r.hidden=selects.some(s=>s.value&&r.cells[Number(s.dataset.col)].textContent!==s.value)||!r.cells[6].textContent.toLowerCase().includes(search.value.toLowerCase());if(!r.hidden)n++}document.querySelector('#shown').textContent=n+' / '+rows.length+' successful cases visible'}for(const s of selects)s.onchange=filter;search.oninput=filter;document.querySelectorAll('th').forEach((h,i)=>{let direction=-1;const sort=()=>{rows.sort((a,b)=>{let x=a.cells[i].textContent,y=b.cells[i].textContent;return direction*(i>=7?Number(x)-Number(y):x.localeCompare(y))});rows.forEach(r=>tbody.append(r));direction*=-1};h.onclick=sort;h.onkeydown=e=>{if(e.key==='Enter')sort()}});filter();</script></html>'''
    for key, value in {"CUTOFF": html.escape(snapshot["cutoff"]), "COUNT": f"{len(rows)}/{snapshot['target']}",
                       "LIMITATIONS": html.escape(snapshot["limitations"]), "VERIFICATION": html.escape(snapshot["verification"]),
                       "FILTERS": ''.join(filters), "HEADING": heading, "ROWS": ''.join(body)}.items():
        document = document.replace(key, value)
    (output / "index.html").write_text(document)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--campaign", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    export(args.campaign, args.output)

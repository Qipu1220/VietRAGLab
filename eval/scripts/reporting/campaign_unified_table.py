"""One continuous paper-style table covering all three experimental plans."""

import argparse
import csv
import hashlib
import html
import json
import math
from collections import defaultdict
from pathlib import Path

from campaign_paper_tables import LABELS, METRICS, PAIRS

NAMES = {"e5": "E5", "openai": "OpenAI", "aiteamvn": "AITeamVN", "jina": "Jina",
         "bge-m3": "BGE-M3", "embeddinggemma": "EmbeddingGemma", "snowflake": "Snowflake"}
PLANS = {"paper": "PART 1 — Rerun paper baselines",
         "individual": "PART 2 — Independent improvements",
         "combinations": "PART 3 — Combined improvements"}
LATENCY_LABELS = ['Latency (ms/query)', 'Δ ms', 'Ratio ×']


def load_latency(job, spec_hash, quality_results):
    """Join only hash-checked timings from the same quality campaign."""
    if job is None or not job.exists():
        return {}, {'status': 'NOT_CONFIGURED', 'reported_cases': 0}
    process = job / 'process.json'
    state = json.loads(process.read_text()) if process.exists() else {'status': 'NOT_STARTED'}
    info = {'path': str(job), 'status': state['status'], 'updated_at': state.get('updated_at'), 'reported_cases': 0}
    table = job / 'latency.csv'
    if not table.exists():
        return {}, info
    with table.open(encoding='utf-8-sig') as f:
        candidates = list(csv.DictReader(f))
    if not candidates:
        return {}, info
    identity = json.loads((job / 'job.json').read_text())
    info['protocol'] = identity.get('protocol', identity.get('measurement'))
    if identity['source_quality_spec'] != spec_hash:
        raise ValueError('latency and score campaign identities differ')
    values = {}
    for candidate in candidates:
        ds, mid = candidate['dataset'], candidate['method']
        key = (ds, mid)
        if key in values:
            raise ValueError('duplicate latency method')
        path = job / 'datasets' / ds / candidate['plan'] / mid / 'timing.json'
        raw = path.read_bytes()
        hashes = json.loads((path.parent / 'artifacts.sha256.json').read_text())
        if hashlib.sha256(raw).hexdigest() != hashes['timing.json']:
            raise ValueError('latency timing hash mismatch')
        data = json.loads(raw)
        if data['status'] != 'SUCCEEDED' or not math.isfinite(data['mean_ms']) or data['mean_ms'] <= 0:
            raise ValueError('invalid completed latency measurement')
        if key in quality_results and data['source_artifact_sha256'] != quality_results[key]['artifact_sha256']:
            raise ValueError('latency source artifact differs from the displayed score')
        values[key] = {'mean_ms': data['mean_ms'], 'mean_kind': data['mean_kind'],
                       'query_mode': candidate['query_mode'], 'plan': candidate['plan'],
                       'source': str(path), 'delta_ms': None, 'ratio': None}
    references = json.loads((job / 'baseline-reference.json').read_text())
    for (ds, _), value in values.items():
        reference = values.get((ds, references.get(ds)))
        value['baseline'] = references.get(ds)
        if reference is not None:
            value['delta_ms'] = value['mean_ms'] - reference['mean_ms']
            value['ratio'] = value['mean_ms'] / reference['mean_ms']
    info.update(reported_cases=len(values), csv_sha256=hashlib.sha256(table.read_bytes()).hexdigest(),
                baseline_reference=references)
    return values, info


def build(root, latency_job=None):
    snapshot = json.loads((root / "snapshot.json").read_text())
    source_hash = hashlib.sha256((root / "metrics.csv").read_bytes()).hexdigest()
    prior = json.loads((root / "paper-style.json").read_text())
    if prior["source_metrics_sha256"] != source_hash:
        raise ValueError("source metrics changed since the paper-format export")
    campaign = json.loads((Path(snapshot["campaign"]) / "campaign.json").read_text())
    if campaign["spec_sha256"] != snapshot["campaign_spec_sha256"]:
        raise ValueError("campaign identity mismatch")
    with (root / "metrics.csv").open(encoding="utf-8-sig") as f:
        results = {(r["dataset"], r["method"]): r for r in csv.DictReader(f)}
    with (root / "status.csv").open(encoding="utf-8-sig") as f:
        statuses = {(r["dataset"], r["method"]): r["status"] for r in csv.DictReader(f)}
    if latency_job is None:
        config = root / 'latency-source.json'
        configured = json.loads(config.read_text())['job'] if config.exists() else None
        latency_job = Path(configured or prior.get('latency_source', {}).get('path', 'eval/outputs/jobs/mean-online-latency-2026-10-22'))
    (root / 'latency-source.json').write_text(json.dumps({'job': str(latency_job), 'source_quality_spec': snapshot['campaign_spec_sha256']}, indent=2) + '\n')
    latency, latency_info = load_latency(latency_job, snapshot['campaign_spec_sha256'], results)
    datasets = [ds for _, pair in PAIRS for ds in pair]
    methods, targets = {}, set()
    paper_targets, paper_done = defaultdict(int), defaultdict(int)
    paper_best = {}
    for row in campaign["methods"]:
        methods[row["id"]] = row
        key = (row["dataset"], row["id"])
        targets.add(key)
        if key in latency and (latency[key]['query_mode'] != row['query_mode'] or latency[key]['plan'] != row['plan']):
            raise ValueError('latency query mode or plan differs from the displayed method')
        if row["plan"] == "paper":
            paper_targets[row["dataset"]] += 1
            if key in results:
                paper_done[row["dataset"]] += 1
                for metric in METRICS:
                    k = (row["dataset"], metric)
                    paper_best[k] = max(paper_best.get(k, -1), float(results[key][metric]))
    if set(latency) - targets:
        raise ValueError('latency includes methods outside the displayed campaign')
    groups = defaultdict(list)
    for method in methods.values():
        groups[(method["plan"], method["query_mode"], "+".join(method["representations"]))].append(method)
    esc = html.escape
    header = '<thead><tr><th rowspan="3" class="method">Method</th><th rowspan="3">Variant</th><th rowspan="3">Query</th><th rowspan="3">Corpus</th><th rowspan="3">Added components</th><th colspan="32">Table 10 — CSConDa · EduCoQA · VlogQA · ViRe4MRC</th><th colspan="48">Table 11 — ViRHE4QA · ALQAC · ZaloLegalQA · ViNewsQA · ViMedAQA · UIT-ViQuAD</th></tr><tr>'
    for ds in datasets:
        counts = snapshot["datasets"][ds]
        sample = next((r["queries"] for (d, _), r in results.items() if d == ds), "—")
        header += f'<th colspan="8" class="split">{esc(ds)}<small>{counts.get("SUCCEEDED", 0)}/{sum(counts.values())} case · n={sample}</small></th>'
    header += '</tr><tr>' + ''.join('<th'+(' class="split"' if i == 0 else ' class="latency"' if i >= 5 else '')+'>'+label+'</th>' for _ in datasets for i, label in enumerate(LABELS + LATENCY_LABELS)) + '</tr></thead>'
    body = []
    green_count, rendered_results = 0, 0
    for plan, heading in PLANS.items():
        body.append(f'<tbody class="{plan}"><tr class="section"><th colspan="85">{heading}</th></tr>')
        keys = sorted((g for g in groups if g[0] == plan), key=lambda g: (g[1] != "original", g[2] != "raw", g[2]))
        for key in keys:
            _, query, reps = key
            block = groups[key]
            block.sort(key=lambda m: (len(m["models"]), "+".join(m["models"]), bool(m["lexical"]), m["id"]))
            body.append(f'<tr class="subsection"><th colspan="85">{esc(query)} query · {esc(reps)} · {len(block)} configurations</th></tr>')
            levels = {}
            for ds in datasets:
                for metric in METRICS:
                    levels[(ds, metric)] = sorted({float(results[(ds, m["id"])][metric]) for m in block if (ds, m["id"]) in results}, reverse=True)
            for method in block:
                mid = method["id"]
                name = " + ".join(NAMES.get(k, k) for k in method["models"]) or method["lexical"].upper()
                variant = "Lexical" if not method["models"] else "Dense" if not method["lexical"] else "+ " + ("BM25" if method["lexical"] == "bm25" else "TF–IDF") + (" (RRF)" if method["fusion"] == "rrf" else " (α)")
                additions = []
                if query == "reformulated":
                    additions.append("Q: Qwen")
                if "extraction" in method["representations"]:
                    additions.append("E: extraction")
                if "anchors" in method["representations"]:
                    additions.append("A: anchors")
                if len(method["models"]) > 1:
                    additions.append("M: multi-model")
                if "raw" in method["representations"] and len(method["representations"]) > 1:
                    additions.append("+ raw")
                tooltip = mid + f'; dense={method["dense_weight"]}; lexical={method["lexical_weight"]}'
                cells = [f'<tr data-method="{esc(mid)}"><td class="method" title="{esc(tooltip)}">{esc(name)}</td><td>{esc(variant)}</td><td>{"Qwen" if query == "reformulated" else "Original"}</td><td>{esc(reps)}</td><td class="additions">{esc(" · ".join(additions)) if additions else "Baseline"}</td>']
                for ds in datasets:
                    result = results.get((ds, mid))
                    rendered_results += int(result is not None)
                    for i, metric in enumerate(METRICS):
                        classes = ["split"] if i == 0 else []
                        if result is None:
                            state = statuses.get((ds, mid), "Not a target of this dataset")
                            cells.append(f'<td class="missing {" ".join(classes)}" title="{esc(state)}">—</td>')
                            continue
                        value = float(result[metric])
                        text = f'{100*value:.2f}'
                        scores = levels[(ds, metric)]
                        if abs(value - scores[0]) < 1e-12:
                            text = f'<b>{text}</b>'
                        elif len(scores) > 1 and abs(value - scores[1]) < 1e-12:
                            text = f'<u>{text}</u>'
                        tip = ds + '/' + mid
                        if plan != "paper" and paper_done[ds] == paper_targets[ds] and paper_targets[ds]:
                            delta = 100 * (value - paper_best[(ds, metric)])
                            if delta > 1e-10:
                                classes.append("better")
                                green_count += 1
                                text += f'<small class="delta">+{delta:.2f}</small>'
                                tip += f'; +{delta:.6f} percentage points vs best rerun Plan 1 {metric}'
                        cells.append(f'<td class="{" ".join(classes)}" title="{esc(tip)}">{text}</td>')
                    measured = latency.get((ds, mid), {})
                    for field in ['mean_ms', 'delta_ms', 'ratio']:
                        value = measured.get(field)
                        if value is None:
                            cells.append('<td class="latency missing" title="No matching latency measurement">—</td>')
                        else:
                            text = f'{value:+.2f}' if field == 'delta_ms' else f'{value:.2f}'
                            cells.append(f'<td class="latency">{text}</td>')
                body.append(''.join(cells) + '</tr>')
        body.append('</tbody>')
    assert rendered_results == snapshot["reported_successes"] == len(results)
    document = '''<!doctype html><html lang="vi"><meta charset="utf-8"><title>VietRAGLab — All three plans</title>
<style>body{font:14px system-ui;color:#20242b;margin:24px;background:#f8fafc}h1{font-size:24px}.note{max-width:1400px;line-height:1.7}a{color:#1555a0}.scroll{overflow:auto;max-height:79vh;background:white;border:1px solid #ccd4df}table{border-collapse:separate;border-spacing:0;font:14px Georgia,'Times New Roman',serif}th,td{padding:9px 12px;white-space:nowrap;text-align:right;border-bottom:1px solid #e5e7eb}thead th{background:#f1f4f8;position:sticky;z-index:4;border-bottom:1px solid #667}thead tr:nth-child(1) th{top:0;height:30px}thead tr:nth-child(2) th{top:48px;height:40px}thead tr:nth-child(3) th{top:106px;height:24px}.method{position:sticky;left:0;text-align:left;min-width:235px;max-width:310px;white-space:normal;background:white;z-index:2}thead .method{z-index:6}.split{border-left:2px solid #bac4d1}.section th{text-align:left;background:#142c4d;color:white;font:700 18px system-ui;padding:16px}.individual .section th{background:#155347}.combinations .section th{background:#543b76}.subsection th{text-align:left;background:#e9eef6;font:600 14px system-ui;padding:12px}.additions{text-align:left;font:12px system-ui;color:#285f8c;max-width:220px;white-space:normal}.better{background:#e3f5e8;color:#125c30}.delta{display:block;color:#167442;font:10px system-ui}.latency{background:#eef5ff;border-left:1px dashed #c6d6eb}.missing{color:#aaa}small{display:block;font:11px system-ui;font-weight:400;margin-top:3px}u{text-underline-offset:3px}tbody tr:hover td{box-shadow:inset 0 0 0 9999px #0b4b8a08}.legend{display:inline-block;background:#e3f5e8;padding:2px 8px}@media print{.scroll{overflow:visible;max-height:none}thead th,.method{position:static}body{margin:0}table{font-size:8px}td,th{padding:3px}}</style>
<h1>One summary table: paper baselines → independent improvements → combined improvements</h1>
<p class="note">SNAPSHOT. <b>430 configurations, 10 datasets, 3 parts shown together</b>; no paging and no plan selection. Scroll horizontally for datasets and vertically for all methods. Score cells use the 5 metrics of the paper: <b>P@1 · R@10 · MRR@10 · nDCG@10 · R@20</b>, in %.</p>
<p class="note">Q = query rewriting with Qwen; E = extraction; A = anchors; M = fusion of several embedding models; + raw = raw added to the representation fusion. The “Added components” column shows each extension over the baseline.</p>
<p class="note"><span class="legend">Green cell, +Δ</span>: above the best score of the <b>rerun Plan 1</b> baselines on the same dataset and metric; Δ is in percentage points. Only marked when the whole Plan 1 of the dataset is complete. This is a descriptive comparison of solutions, not a significance test; the published scores of the paper are not used as reference. <b>Bold</b> / <u>underlined</u>: best / second-highest within the same part, query mode and representation. Computed on unrounded numbers, ties kept.</p>
<p class="note">“—” = no result yet or not part of the target, not zero. Groups with missing cases are provisional. At most 1,000 sampled pairs, seed 42; not verified against the original sample of the paper. No reranking. No averaging across datasets.</p>
<p><a href="paper-style.csv">CSV of the whole table</a> · <a href="metrics.csv">Source metrics and configurations</a> · <a href="README.md">Summary and provenance</a></p>
<div class="scroll"><table>TABLE</table></div></html>'''
    document = document.replace('SNAPSHOT', esc(f'Snapshot {snapshot["cutoff"]} · {rendered_results}/{snapshot["target"]} verified successful cases'))
    document = document.replace('TABLE', header + ''.join(body))
    (root / "paper-style.html").write_text(document)
    evidence = {**prior, "layout": "one continuous table, all plans and datasets visible, no pagination or selectors",
                "rendered_successful_cases": rendered_results, "method_rows": len(methods),
                "metric_columns": 50, "green_metric_cells": green_count,
                "latency_columns": 30, "latency_source": latency_info,
                "delta_reference": "best completed rerun Plan1 per dataset/metric, only after all Plan1 targets succeed",
                "grouping": "Table10 and Table11 column groups; all three plans with separate query/representation row blocks",
                "ranking": "Best in bold and second distinct score underlined within dataset/plan/query/exact representation; inclusive ties",
                "highlight_scope": "dataset, plan, query mode, exact representations; exploratory, no significance test"}
    (root / "paper-style.json").write_text(json.dumps(evidence, indent=2) + '\n')
    fields = ['plan', 'query_mode', 'representations', 'method', 'models', 'lexical', 'fusion']
    fields += [f'{ds} {label}' for ds in datasets for label in LABELS + LATENCY_LABELS]
    with (root / 'paper-style.csv').open('w', encoding='utf-8-sig', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        for m in methods.values():
            item = {k: m[k] for k in ['plan', 'query_mode', 'lexical', 'fusion']}
            item.update(method=m['id'], models='+'.join(m['models']), representations='+'.join(m['representations']))
            for ds in datasets:
                r = results.get((ds, m['id']))
                for label, metric in zip(LABELS, METRICS):
                    item[f'{ds} {label}'] = f'{100*float(r[metric]):.2f}' if r else ''
                t = latency.get((ds, m['id']), {})
                for label, field in zip(LATENCY_LABELS, ['mean_ms', 'delta_ms', 'ratio']):
                    v = t.get(field)
                    item[f'{ds} {label}'] = f'{v:.2f}' if v is not None else ''
            writer.writerow(item)
    print(json.dumps({k: evidence[k] for k in ["rendered_successful_cases", "method_rows", "metric_columns", "green_metric_cells"]}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--snapshot', type=Path, required=True)
    parser.add_argument('--latency-job', type=Path)
    args = parser.parse_args()
    build(args.snapshot, args.latency_job)

"""Present an existing validated snapshot using the paper's metric table layout."""

import argparse
import csv
import hashlib
import json
from pathlib import Path

METRICS = ["Precision@1", "Recall@10", "MRR@10", "nDCG@10", "Recall@20"]
LABELS = ["P@1", "R@10", "MRR@10", "nDCG@10", "R@20"]
PAIRS = [
    ("Table 10 · CSConDa / EduCoQA", ["CSConDa", "EduCoQA"]),
    ("Table 10 · VlogQA / ViRe4MRC", ["VlogQA", "ViRe4MRC"]),
    ("Table 11 · ViRHE4QA / ALQAC", ["ViRHE4QA", "ALQAC"]),
    ("Table 11 · ZaloLegalQA / ViNewsQA", ["ZaloLegalQA", "ViNewsQA"]),
    ("Table 11 · ViMedAQA / UIT-ViQuAD", ["ViMedAQA", "UIT-ViQuAD"]),
]


def export(snapshot_dir):
    snapshot = json.loads((snapshot_dir / "snapshot.json").read_text())
    campaign = json.loads((Path(snapshot["campaign"]) / "campaign.json").read_text())
    if campaign["spec_sha256"] != snapshot["campaign_spec_sha256"]:
        raise ValueError("snapshot and campaign identity differ")
    with (snapshot_dir / "metrics.csv").open(encoding="utf-8-sig") as stream:
        metrics = {(r["dataset"], r["method"]): r for r in csv.DictReader(stream)}
    with (snapshot_dir / "status.csv").open(encoding="utf-8-sig") as stream:
        statuses = {(r["dataset"], r["method"]): r["status"] for r in csv.DictReader(stream)}
    methods = {}
    cells = {}
    for row in campaign["methods"]:
        key = (row["dataset"], row["id"])
        methods[row["id"]] = {k: row[k] for k in ["id", "plan", "query_mode", "models", "representations", "lexical", "fusion", "dense_weight", "lexical_weight"]}
        value = metrics.get(key)
        cells["/".join(key)] = {"status": statuses[key], "scores": [100 * float(value[m]) for m in METRICS] if value else None,
                               "attempt": value["attempt"] if value else None}
    payload = {"methods": list(methods.values()), "cells": cells, "pairs": PAIRS,
               "metrics": LABELS, "cutoff": snapshot["cutoff"], "count": snapshot["reported_successes"],
               "target": snapshot["target"], "progress": snapshot["datasets"]}
    data = json.dumps(payload, ensure_ascii=False).replace("<", "\\u003c")
    document = '''<!doctype html><html lang="vi"><meta charset="utf-8"><title>VietRAGLab — Paper-style results</title>
<style>body{margin:28px;color:#161616;background:#fafafa;font:15px system-ui}h1{font-size:24px;margin-bottom:8px}.note{max-width:1150px;line-height:1.65}label{display:inline-block;margin:8px 14px 8px 0}select{padding:8px;max-width:330px}a{color:#174d87}.scroll{overflow:auto;max-height:74vh;background:white;padding:12px}table{border-collapse:collapse;font:15px Georgia,'Times New Roman',serif;width:100%}th,td{padding:9px 11px;white-space:nowrap;text-align:right}th{background:white;position:sticky;top:0}thead{border-top:2px solid #111;border-bottom:1.5px solid #111}thead tr:nth-child(2) th{top:34px}.method,.variant{text-align:left}.model-start td{border-top:1px solid #ccc}.split{border-left:1px solid #bbb}tbody{border-bottom:2px solid #111}.missing{color:#999}u{text-underline-offset:3px}caption{text-align:left;font:15px system-ui;margin-bottom:14px;line-height:1.6}button{padding:9px 14px;cursor:pointer}#progress{line-height:1.7}small{color:#555}@media print{body{background:white;margin:0}.controls,.links{display:none}.scroll{max-height:none;overflow:visible;padding:0}th{position:static}table{font-size:10px}td,th{padding:4px}.note{font-size:10px}}</style>
<h1>Retrieval results in the table format of the paper</h1>
<p class="note" id="snapshot"></p><p class="note">Each dataset has 5 columns <b>P@1 · R@10 · MRR@10 · nDCG@10 · R@20</b>, in %. Rows are Method / Variant. <b>Bold</b>: best; <u>underlined</u>: second-highest score among the displayed successful cases of the same dataset, plan, query mode and representation. Ties are kept; marks use unrounded numbers.</p>
<p class="note">These are reruns in this project on sampled pairs (at most 1,000, seed 42), not the published numbers of the paper; whether the sample list matches is not verified. No reranking. Online retrieval performance is not measured. No averaging across datasets. Groups with missing cases are provisional.</p>
<div class="controls"><label>Dataset group <select id="pair"></select></label><label>Plan <select id="plan"><option value="paper">Plan 1 — Paper baselines</option><option value="individual">Plan 2 — Independent improvements</option><option value="combinations">Plan 3 — Combined improvements</option></select></label><label>Query <select id="query"><option value="original">Original</option><option value="reformulated">Reformulated — Qwen</option></select></label><label>Representation <select id="repr"></select></label><button id="print">Print / save PDF</button></div>
<p id="progress"></p><div class="scroll"><table><caption id="caption"></caption><thead></thead><tbody></tbody></table></div>
<p class="note">Dense = embedding only; + BM25 (α) / + TF–IDF (α) = weighted fusion; RRF = reciprocal rank fusion. Exact weights and method IDs are in the tooltip of each row or the source CSV. The raw/original controls belong to Plan 1 and are not repeated as new cases in Plan 2. “—” means there is no successful result in the snapshot or the method does not apply to that dataset; it is not a zero score. Historical BLOCKED marks may still appear until the case is retried.</p>
<p class="links"><a href="index.html">Detailed table / full filters</a> · <a href="metrics.csv">All metrics CSV</a> · <a href="paper-style.csv">Wide CSV in the paper format</a> · <a href="README.md">Summary and provenance</a></p>
<script type="application/json" id="data">PAYLOAD</script>
<script>
const D=JSON.parse(document.querySelector('#data').textContent),$=s=>document.querySelector(s),esc=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const names={e5:'E5',openai:'OpenAI',aiteamvn:'AITeamVN',jina:'Jina','bge-m3':'BGE-M3',embeddinggemma:'EmbeddingGemma',snowflake:'Snowflake'};
$('#snapshot').textContent=`Snapshot: ${D.cutoff} · ${D.count.toLocaleString()}/${D.target.toLocaleString()} verified successful cases. Static table; the job continues separately.`;
D.pairs.forEach((p,i)=>$('#pair').add(new Option(p[0],i)));
function variants(){const q=$('#query').value,p=$('#plan').value,prev=$('#repr').value;$('#repr').replaceChildren();const rs=[...new Set(D.methods.filter(m=>m.plan===p&&m.query_mode===q).map(m=>m.representations.join('+')))];rs.sort((a,b)=>a==='raw'?-1:b==='raw'?1:a.localeCompare(b));rs.forEach(r=>$('#repr').add(new Option(r,r)));if(rs.includes(prev))$('#repr').value=prev;render()}
function model(m){return m.models.length?m.models.map(k=>names[k]||k).join(' + '):m.lexical.toUpperCase()}
function variant(m){if(!m.models.length)return 'Lexical only';if(!m.lexical)return 'Dense';return '+ '+(m.lexical==='bm25'?'BM25':'TF–IDF')+' ('+(m.fusion==='rrf'?'RRF':'α')+')'}
function render(){const datasets=D.pairs[Number($('#pair').value)][1],p=$('#plan').value,q=$('#query').value,r=$('#repr').value;
const methods=D.methods.filter(m=>m.plan===p&&m.query_mode===q&&m.representations.join('+')===r).sort((a,b)=>a.models.length-b.models.length||model(a).localeCompare(model(b))||Number(Boolean(a.lexical))-Number(Boolean(b.lexical))||a.id.localeCompare(b.id));
const levels={};datasets.forEach(ds=>{levels[ds]=D.metrics.map((_,i)=>{const scores=methods.map(m=>D.cells[ds+'/'+m.id]?.scores?.[i]).filter(v=>v!==undefined);return [...new Set(scores)].sort((a,b)=>b-a)})});
$('thead').innerHTML='<tr><th class="method" rowspan="2">Method</th><th class="variant" rowspan="2">Variant</th>'+datasets.map(ds=>'<th class="split" colspan="5">'+esc(ds)+'</th>').join('')+'</tr><tr>'+datasets.map(()=>D.metrics.map((k,i)=>'<th'+(i===0?' class="split"':'')+'>'+k+'</th>').join('')).join('')+'</tr>';
let last='';$('tbody').innerHTML=methods.map(m=>{const label=model(m),start=last!==label;last=label;const title=esc(m.id+'; dense='+m.dense_weight+'; lexical='+m.lexical_weight);return '<tr'+(start?' class="model-start"':'')+' title="'+title+'"><td class="method">'+(start?esc(label):'')+'</td><td class="variant">'+esc(variant(m))+'</td>'+datasets.map(ds=>D.metrics.map((_,i)=>{const c=D.cells[ds+'/'+m.id],v=c?.scores?.[i];if(v===undefined)return '<td class="missing '+(i===0?'split':'')+'" title="'+esc(c?.status||'Not a target method for this dataset')+'">—</td>';const score=v.toFixed(2),first=levels[ds][i][0],second=levels[ds][i][1];return '<td'+(i===0?' class="split"':'')+'>'+(Math.abs(v-first)<1e-12?'<b>'+score+'</b>':second!==undefined&&Math.abs(v-second)<1e-12?'<u>'+score+'</u>':score)+'</td>'}).join('')).join('')+'</tr>'}).join('');
$('#caption').textContent=`${$('#plan').selectedOptions[0].text} · ${q} query · ${r||'no case'} · Candidate k=100 · ${methods.length} methods in the union of the targets of this group.`;
$('#progress').innerHTML=datasets.map(ds=>{const all=D.progress[ds],total=Object.values(all).reduce((a,b)=>a+b,0),n=methods.filter(m=>D.cells[ds+'/'+m.id]?.scores).length;return '<b>'+esc(ds)+'</b>: '+n+'/'+methods.filter(m=>D.cells[ds+'/'+m.id]).length+' cases with results in the table; whole dataset '+(all.SUCCEEDED||0)+'/'+total+' cases.'}).join('<br>');}
$('#pair').onchange=render;$('#plan').onchange=()=>{if($('#plan').value==='paper')$('#query').value='original';variants()};$('#query').onchange=variants;$('#repr').onchange=render;$('#print').onclick=()=>window.print();variants();
</script></html>'''.replace("PAYLOAD", data)
    (snapshot_dir / "paper-style.html").write_text(document)
    datasets = [d for _, pair in PAIRS for d in pair]
    with (snapshot_dir / "paper-style.csv").open("w", encoding="utf-8-sig", newline="") as stream:
        fields = ["plan", "query_mode", "representations", "method", "models", "lexical", "fusion"] + [f"{ds} {m}" for ds in datasets for m in LABELS]
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        for method in methods.values():
            row = {k: method[k] for k in ["plan", "query_mode", "lexical", "fusion"]}
            row.update(method=method["id"], models="+".join(method["models"]), representations="+".join(method["representations"]))
            for ds in datasets:
                scores = cells.get(ds + "/" + method["id"], {}).get("scores")
                for i, label in enumerate(LABELS):
                    row[f"{ds} {label}"] = f"{scores[i]:.2f}" if scores is not None else ""
            writer.writerow(row)
    evidence = {"snapshot_cutoff": snapshot["cutoff"], "metric_order": LABELS,
                "source_metrics_sha256": hashlib.sha256((snapshot_dir / "metrics.csv").read_bytes()).hexdigest(),
                "reported_cases": len(metrics), "method_templates": len(methods), "units": "percent",
                "paper_source": ".memory/papers/eacl-2026-110-v2/fulltext.md, Tables 12–17",
                "grouping": "Dataset pairs preserve repository Table10/Table11 order; plans/query modes/exact representations separated",
                "ranking": "Best in bold; second distinct value underlined per visible compatible group and dataset; raw values before rounding; inclusive ties"}
    (snapshot_dir / "paper-style.json").write_text(json.dumps(evidence, indent=2) + "\n")
    # The user requested all three plans on one continuous table (2026-10-21).
    from campaign_unified_table import build
    build(snapshot_dir)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot", type=Path, required=True)
    export(parser.parse_args().snapshot)

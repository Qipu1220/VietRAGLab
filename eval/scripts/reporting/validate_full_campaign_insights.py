"""Independently reconcile report contrasts and winners with frozen source rows."""
from __future__ import annotations

import csv
import hashlib
import json
import math
from collections import Counter
from decimal import Decimal
from html.parser import HTMLParser
from pathlib import Path
from statistics import median

ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'eval/reports/full-campaign-insights-2026-10-28'
SOURCE=ROOT/'eval/reports/campaign-metrics-2026-10-28-v15-complete'
METRICS=['Precision@1','Recall@10','MRR@10','nDCG@10','Recall@20']


def rows(path):
    with path.open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    summary=json.loads((OUT/'summary.json').read_text())
    for source in summary['sources']:assert sha(ROOT/source['path'])==source['sha256'],source['path']
    data=rows(SOURCE/'metrics.csv');src={(r['dataset'],r['method']):r for r in data}
    assert len(data)==len(src)==4231
    pairs=rows(OUT/'matched-effects.csv');assert len(pairs)==8920
    rep_changes={
        'extraction_vs_raw':({'raw'},{'extraction'}),
        'anchors_vs_raw':({'raw'},{'anchors'}),
        'raw_extraction_vs_raw':({'raw'},{'raw','extraction'}),
        'retain_raw':({'extraction'},{'raw','extraction'}),
        'add_anchors_to_raw_extraction':({'raw','extraction'},{'raw','extraction','anchors'}),
        'retain_raw_with_anchors':({'extraction','anchors'},{'raw','extraction','anchors'})}
    grouped={}
    for p in pairs:
        a,b=src[p['dataset'],p['control']],src[p['dataset'],p['treatment']]
        for field in ['dataset_sha256','corpus_sha256','qrels_qids_sha256','queries']:assert a[field]==b[field]
        assert a['artifact_sha256']==p['control_artifact_sha256'] and b['artifact_sha256']==p['treatment_artifact_sha256']
        family=p['family']
        if family=='rewrite':
            assert [a['query_mode'],b['query_mode']]==['original','reformulated']
            assert all(a[k]==b[k] for k in ['models','representations','lexical','fusion','model_weights','representation_weights','dense_weight'])
        elif family=='add_bm25':
            assert [a['lexical'],b['lexical']]==['none','bm25']
            assert all(a[k]==b[k] for k in ['models','representations','query_mode','model_weights','representation_weights','query_text_sha256'])
        elif family=='fourth_model':
            ma,mb=set(a['models'].split('+')),set(b['models'].split('+'))
            assert len(ma)==3 and len(mb)==4 and ma<mb
            assert all(a[k]==b[k] for k in ['representations','query_mode','lexical','representation_weights','query_text_sha256'])
        else:
            assert (set(a['representations'].split('+')),set(b['representations'].split('+')))==rep_changes[family]
            assert all(a[k]==b[k] for k in ['models','query_mode','lexical','fusion','model_weights','query_text_sha256'])
        for metric in METRICS:
            actual=(float(b[metric])-float(a[metric]))*100
            assert math.isclose(float(p['delta_'+metric+'_pp']),actual,abs_tol=1e-12,rel_tol=0)
        grouped.setdefault((p['dataset'],family),[]).append(float(p['delta_MRR@10_pp']))
    for r in summary['matched_summary']:
        v=grouped[r['dataset'],r['family']]
        assert r['pairs']==len(v)==r['improved']+r['tied']+r['harmed']
        assert r['improved']==sum(x>1e-10 for x in v) and r['harmed']==sum(x< -1e-10 for x in v)
        assert math.isclose(median(v),r['median_delta_pp'],abs_tol=1e-12)
    selected=rows(OUT/'plan-winners.csv');assert len(selected)==30
    for r in selected:
        options=[x for x in data if x['dataset']==r['dataset'] and x['plan']==r['plan']]
        best=max(Decimal(x['MRR@10']) for x in options)
        ties=sorted(x['method'] for x in options if Decimal(x['MRR@10'])==best)
        assert json.loads(r['exact_ties_json'])==ties and r['method']==ties[0]
        actual=src[r['dataset'],r['method']]
        assert all(math.isclose(float(r[m]),100*float(actual[m]),abs_tol=1e-10) for m in METRICS)
    timing=rows(OUT/'controlled-timing.csv');assert len(timing)==70
    for r in timing:
        total=float(r['encoding_s'])+float(r['search_ms'])/1000+float(r['qwen_s'])
        assert math.isclose(float(r['time_s']),total,abs_tol=1e-10)
        assert math.isclose(float(r['MRR_percent']),100*float(src[r['dataset'],r['method']]['MRR@10']),abs_tol=1e-10)
    # Check key prose counts against the computed evidence, not hard-coded scores.
    l={(r['dataset'],r['family']):r for r in summary['matched_summary']}
    assert l['CSConDa','rewrite']['improved']==210 and l['ViRHE4QA','rewrite']['harmed']==210
    assert all(l[ds,'raw_extraction_vs_raw']['median_delta_pp']>0 for ds in summary['datasets'])
    assert sum(l[ds,'raw_extraction_vs_raw']['improved']==60 for ds in summary['datasets'])==7
    assert l['ViNewsQA','retain_raw']['harmed']==60
    assert l['VlogQA','add_anchors_to_raw_extraction']['harmed']==58
    assert l['ViNewsQA','add_anchors_to_raw_extraction']['improved']==60
    assert sum(l[ds,'add_bm25']['improved']==210 for ds in summary['datasets'])==5
    profile=summary['observed_plan3_winner_profile']
    assert profile['model_counts']=={'3':6,'2':2,'4':2}
    assert profile['query_modes']=={'reformulated':3,'original':7}
    class Links(HTMLParser):
        def __init__(self):super().__init__();self.links=[];self.tables=0
        def handle_starttag(self,tag,attrs):
            if tag=='a':self.links.extend(v for k,v in attrs if k=='href')
            if tag=='table':self.tables+=1
    parsed=Links();parsed.feed((OUT/'index.html').read_text())
    for link in parsed.links:
        if '://' not in link:assert (OUT/link).exists(),link
    report=dict(status='PASS',source_rows_verified=4231,matched_configurations_verified=8920,
        metric_deltas_verified=8920*5,descriptive_summary_groups=len(grouped),
        selected_run_rows_verified=30,controlled_timing_rows_verified=70,html_tables=parsed.tables,
        local_links_verified=len(parsed.links),source_files_verified=len(summary['sources']),
        scope='Saved-data/provenance and contrast-definition checks. No new statistical significance test, model inference or live website inspection.')
    (OUT/'validation.json').write_text(json.dumps(report,indent=2)+'\n')
    manifest=json.loads((OUT/'manifest.json').read_text())
    manifest['validation']='validation.json'
    manifest['files']=[dict(path=p.name,sha256=sha(p)) for p in sorted(OUT.iterdir()) if p.is_file() and p.name!='manifest.json']
    (OUT/'manifest.json').write_text(json.dumps(manifest,indent=2,ensure_ascii=False)+'\n')
    print(json.dumps(report))


if __name__=='__main__':main()

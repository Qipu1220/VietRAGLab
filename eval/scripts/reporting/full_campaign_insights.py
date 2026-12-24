"""Post-hoc report of the completed 4,231-case grid; no inference or APIs."""
from __future__ import annotations

import csv
import hashlib
import itertools
import json
import math
import html
import os
import re
from collections import Counter
from datetime import datetime
from decimal import Decimal
from pathlib import Path
from statistics import median
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT / 'eval/reports/campaign-metrics-2026-10-28-v15-complete'
OUT = ROOT / 'eval/reports/full-campaign-insights-2026-10-28'
LATENCY = ROOT / 'eval/outputs/jobs/single-query-latency-2026-10-28'
PAPER = ROOT / 'paper/latex_paper'
DS = ['CSConDa', 'EduCoQA', 'VlogQA', 'ViRe4MRC', 'ViRHE4QA', 'ALQAC',
      'ZaloLegalQA', 'ViNewsQA', 'ViMedAQA', 'UIT-ViQuAD']
MODELS = ['e5', 'openai', 'aiteamvn', 'jina']
REPS = ['raw', 'extraction', 'anchors']
METRICS = ['Precision@1', 'Recall@10', 'MRR@10', 'nDCG@10', 'Recall@20']
FIXED = ['p1-e5-bm25', 'p2-e5-raw-reformulated-bm25',
         'p2-e5-extraction-original-bm25', 'p2-e5-anchors-original-bm25',
         'p3-e5-raw-extraction-original-bm25',
         'p3-e5-openai-aiteamvn-jina-raw-original-bm25',
         'p3-e5-openai-aiteamvn-jina-raw-extraction-anchors-reformulated-bm25']


def load(path):return json.loads(path.read_text())
def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def read(path):
    with path.open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
def write_csv(name, rows):
    with (OUT / name).open('w', encoding='utf-8-sig', newline='') as f:
        w=csv.DictWriter(f, fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def nonempty(items):return [c for n in range(1,len(items)+1) for c in itertools.combinations(items,n)]
def pp(a,b,metric='MRR@10'):return 100*(float(b[metric])-float(a[metric]))
def winner(rows):
    best=max(Decimal(r['MRR@10']) for r in rows)
    ties=sorted([r for r in rows if Decimal(r['MRR@10'])==best],key=lambda r:r['method'])
    return ties[0],[r['method'] for r in ties]


def analyze():
    quality=read(SOURCE/'metrics.csv');snapshot=load(SOURCE/'snapshot.json')
    complete=load(LATENCY/'completion.json');table_meta=load(SOURCE/'paper-style.json')
    assert snapshot['reported_successes']==len(quality)==4231 and not snapshot['rejected']
    assert snapshot['target']==4231 and complete['status']=='SUCCEEDED'
    assert complete['latency_methods']==4231
    assert digest(SOURCE/'metrics.csv')==table_meta['source_metrics_sha256']
    assert digest(LATENCY/'latency.csv')==table_meta['latency_source']['csv_sha256']
    assert set(r['dataset'] for r in quality)==set(DS)
    assert Counter(r['plan'] for r in quality)=={'paper':101,'individual':410,'combinations':3720}
    for r in quality:
        assert all(0<=float(r[k])<=1+1e-12 for k in METRICS)
    index={(r['dataset'],r['method']):r for r in quality};assert len(index)==4231
    old_times={(r['dataset'],r['method']):r for r in read(LATENCY/'latency.csv')}
    assert set(old_times)==set(index)
    controlled={(r['dataset'],r['method']):r for r in read(PAPER/'analysis/common-environment-metrics.csv')}
    assert len(controlled)==161
    assert load(PAPER/'research_outputs/common_environment_validation.json')['status']=='PASS'
    for key,r in controlled.items():
        assert all(math.isclose(float(r[m]),float(index[key][m]),rel_tol=0,abs_tol=1e-12) for m in METRICS)
        assert float(r['top100_exact_agreement'])==1
    core={}
    for r in quality:
        models=tuple(m for m in MODELS if m in r['models'].split('+'))
        reps=tuple(v for v in REPS if v in r['representations'].split('+'))
        if not models or set(models)!=set(r['models'].split('+')):continue
        if r['lexical'] not in ['none','bm25']:continue
        if r['fusion']!=('none' if r['lexical']=='none' else 'alpha'):continue
        if not math.isclose(float(r['dense_weight']),1 if r['lexical']=='none' else .7):continue
        mw=json.loads(r['model_weights']);rw=json.loads(r['representation_weights'])
        assert len(mw)==len(models) and all(math.isclose(w,1/len(models)) for w in mw)
        assert set(rw)==set(reps) and all(math.isclose(w,1/len(reps)) for w in rw.values())
        key=(r['dataset'],models,reps,r['query_mode'],r['lexical'])
        assert key not in core,('duplicate standard configuration',key)
        core[key]=r
    expected=set(itertools.product(DS,nonempty(MODELS),nonempty(REPS),['original','reformulated'],['none','bm25']))
    assert set(core)==expected and len(core)==4200
    for ds in DS:
        same=[r for r in quality if r['dataset']==ds]
        for field in ['dataset_sha256','corpus_sha256','qrels_qids_sha256','queries']:
            assert len({r[field] for r in same})==1,(ds,field)
        for mode in ['original','reformulated']:
            assert len({r['query_text_sha256'] for r in same if r['query_mode']==mode})==1
    pairs=[]
    def pair(family,a,b):
        pairs.append(dict(dataset=a['dataset'],family=family,control=a['method'],treatment=b['method'],
            control_artifact_sha256=a['artifact_sha256'],treatment_artifact_sha256=b['artifact_sha256'],
            control_mrr_percent=100*float(a['MRR@10']),treatment_mrr_percent=100*float(b['MRR@10']),
            **{'delta_'+m+'_pp':pp(a,b,m) for m in METRICS}))
    for key,a in core.items():
        ds,models,reps,mode,lexical=key
        if mode=='original':pair('rewrite',a,core[ds,models,reps,'reformulated',lexical])
        if lexical=='none':pair('add_bm25',a,core[ds,models,reps,mode,'bm25'])
        if len(models)==3:pair('fourth_model',a,core[ds,tuple(MODELS),reps,mode,lexical])
        targets={('raw',):[('extraction_vs_raw',('extraction',)),('anchors_vs_raw',('anchors',)),('raw_extraction_vs_raw',('raw','extraction'))],
                 ('extraction',):[('retain_raw',('raw','extraction'))],
                 ('raw','extraction'):[('add_anchors_to_raw_extraction',tuple(REPS))],
                 ('extraction','anchors'):[('retain_raw_with_anchors',tuple(REPS))]}
        for family,target in targets.get(reps,[]):pair(family,a,core[ds,models,target,mode,lexical])
    summary=[]
    for ds in DS:
        for family in dict.fromkeys(p['family'] for p in pairs):
            group=[p for p in pairs if p['dataset']==ds and p['family']==family]
            values=[r['delta_MRR@10_pp'] for r in group]
            summary.append(dict(dataset=ds,family=family,pairs=len(group),
                improved=sum(x>1e-10 for x in values),tied=sum(abs(x)<=1e-10 for x in values),
                harmed=sum(x< -1e-10 for x in values),median_delta_pp=median(values),
                min_delta_pp=min(values),max_delta_pp=max(values)))
    selected=[];plans=[];best_by_ds={}
    comparisons={(r['dataset'],r['metric']):r for r in read(SOURCE/'best-vs-paper.csv')}
    for ds in DS:
        same=[r for r in quality if r['dataset']==ds]
        current={}
        for plan in ['paper','individual','combinations']:
            best,ties=winner([r for r in same if r['plan']==plan]);current[plan]=best
            entry={k:best[k] for k in ['dataset','plan','method','models','representations','query_mode','lexical','model_weights','representation_weights','dense_weight','lexical_weight','queries','artifact_sha256']}
            entry.update({m:100*float(best[m]) for m in METRICS})
            entry['exact_ties_json']=json.dumps(ties)
            entry['full_table_component_time_s']=float(old_times[ds,best['method']]['mean_ms'])/1000
            entry['full_table_time_kind']=old_times[ds,best['method']]['mean_kind']
            entry['controlled_component_time_s']=float(controlled[ds,best['method']]['composed_mean_ms'])/1000 if (ds,best['method']) in controlled else ''
            selected.append(entry)
        best_by_ds[ds]=current
        r=comparisons[ds,'MRR@10']
        assert math.isclose(100*float(current['paper']['MRR@10']),float(r['plan1_rerun_best_percent']),abs_tol=1e-9)
        plans.append(dict(dataset=ds,queries=int(same[0]['queries']),
            plan1_best_mrr=100*float(current['paper']['MRR@10']),plan2_best_mrr=100*float(current['individual']['MRR@10']),
            plan3_best_mrr=100*float(current['combinations']['MRR@10']),
            plan3_minus_plan1_pp=pp(current['paper'],current['combinations']),
            plan3_minus_plan2_pp=pp(current['individual'],current['combinations']),
            published_best_mrr=float(r['paper_published_best_percent']),
            best_minus_published_pp=float(r['delta_vs_published_pp'])))
    profiles=[]
    for ds in DS:
        for reps in nonempty(REPS):
            candidates=[r for (d,m,v,q,l),r in core.items() if d==ds and v==reps]
            best,ties=winner(candidates)
            profiles.append(dict(dataset=ds,representations='+'.join(reps),best_mrr_percent=100*float(best['MRR@10']),
                                 method=best['method'],ties_json=json.dumps(ties)))
    winner_neighbors=[]
    for ds in DS:
        best=best_by_ds[ds]['combinations']
        models=tuple(m for m in MODELS if m in best['models'].split('+'))
        reps=tuple(v for v in REPS if v in best['representations'].split('+'))
        q,l=best['query_mode'],best['lexical']
        variants=[('switch_query',models,reps,'reformulated' if q=='original' else 'original',l),
                  ('switch_lexical',models,reps,q,'none' if l=='bm25' else 'bm25')]
        for model in MODELS:
            if model not in models:variants.append(('add_'+model,tuple(m for m in MODELS if m in models or m==model),reps,q,l))
        for rep in REPS:
            if rep not in reps:variants.append(('add_'+rep,models,tuple(v for v in REPS if v in reps or v==rep),q,l))
        for label,m,v,query,lex in variants:
            other=core[ds,m,v,query,lex]
            winner_neighbors.append(dict(dataset=ds,change=label,selected_method=best['method'],
                alternate_method=other['method'],selected_mrr=100*float(best['MRR@10']),
                alternate_mrr=100*float(other['MRR@10']),delta_pp=pp(best,other)))
    winners=[r for r in selected if r['plan']=='combinations']
    features=read(PAPER/'analysis/feature-counts.csv')
    grid={ds:dict(Counter(r['plan'] for r in quality if r['dataset']==ds)) for ds in DS}
    preflight=load(ROOT/'eval/outputs/jobs/paper-q1000-qwen-model-output-v9-2026-10-16/preflight.json')
    timings=[]
    for ds in DS:
        for method in FIXED:
            r=controlled[ds,method];base=controlled[ds,FIXED[0]]
            timings.append(dict(dataset=ds,method=method,MRR_percent=100*float(r['MRR@10']),
                delta_mrr_pp=pp(base,r),time_s=float(r['composed_mean_ms'])/1000,
                time_ratio=float(r['composed_mean_ms'])/float(base['composed_mean_ms']),
                encoding_s=float(r['encoding_mean_ms'])/1000,search_ms=float(r['search_mean_ms']),
                qwen_s=float(r['shared_rewrite_mean_ms'])/1000))
    source_files=[SOURCE/'metrics.csv',SOURCE/'snapshot.json',SOURCE/'paper-style.json',SOURCE/'best-vs-paper.csv',
                  LATENCY/'latency.csv',LATENCY/'completion.json',
                  PAPER/'analysis/common-environment-metrics.csv',PAPER/'analysis/subgroup-effects.csv',
                  PAPER/'analysis/feature-interactions.csv',PAPER/'analysis/overall-effects.csv',
                  PAPER/'analysis/feature-counts.csv',PAPER/'analysis/routing.csv',PAPER/'analysis/qualitative-examples.json',
                  ROOT/'eval/outputs/jobs/paper-q1000-qwen-model-output-v9-2026-10-16/preflight.json',
                  ROOT/'eval/outputs/jobs/paper-common-environment-2026-10-28/preflight.json',
                  ROOT/'eval/outputs/jobs/paper-common-environment-2026-10-28/environment-local-start.json',
                  PAPER/'research_outputs/common_environment_validation.json',
                  PAPER/'sections/method.tex',PAPER/'sections/appendix.tex']
    result=dict(scope='Completed sampled observational retrieval grid; post-hoc report, not a new held-out selection experiment.',
        quality_cases=len(quality),method_templates=len({r['method'] for r in quality}),
        complete_dense_core_cases=len(core),core_per_dataset=420,plan_counts=dict(Counter(r['plan'] for r in quality)),
        datasets=DS,grid_counts=grid,dataset_sizes={d:{k:preflight['datasets'][d][k] for k in ['queries','parents']} for d in DS},
        plans=plans,plan_winners=selected,winner_neighbors=winner_neighbors,
        observed_plan3_winner_profile=dict(model_counts=dict(Counter(len(r['models'].split('+')) for r in winners)),
            query_modes=dict(Counter(r['query_mode'] for r in winners)),
            representations=dict(Counter(r['representations'] for r in winners)),
            lexical=dict(Counter(r['lexical'] for r in winners))),
        matched_summary=summary,matched_pair_count=len(pairs),
        sign_tolerance_pp=1e-10,sign_rule='Numerical equality at tolerance; no significance claim.',
        median_scope='Within dataset across matched configurations; configurations share the same queries and are not independent replications.',
        original_query_features=features,controlled_fixed_timing=timings,
        sources=[dict(path=str(p.relative_to(ROOT)),sha256=digest(p)) for p in source_files])
    OUT.mkdir(exist_ok=True)
    write_csv('plan-winners.csv',selected);write_csv('plan-comparison.csv',plans)
    write_csv('matched-effects.csv',pairs);write_csv('matched-summary.csv',summary)
    write_csv('representation-ceilings.csv',profiles);write_csv('controlled-timing.csv',timings)
    write_csv('winner-neighbors.csv',winner_neighbors)
    (OUT/'summary.json').write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n')
    return result


def render_report(s):
    class Report:
        def __init__(self):self.md=[];self.html=[]
        def inline(self,text):
            escaped=html.escape(str(text))
            return re.sub(r'`([^`]+)`',r'<code>\1</code>',escaped)
        def heading(self,title,level=2):
            self.md.extend(['#'*level+' '+title,''])
            self.html.append(f'<h{level}>{self.inline(title)}</h{level}>')
        def p(self,text):self.md.extend([text,'']);self.html.append('<p>'+self.inline(text)+'</p>')
        def table(self,headers,rows):
            rows=[[str(c) for c in row] for row in rows]
            self.md.extend(['| '+' | '.join(headers)+' |','|'+'|'.join('---' for _ in headers)+'|'])
            self.md.extend('| '+' | '.join(row)+' |' for row in rows);self.md.append('')
            self.html.append('<div class="table-wrap"><table><thead><tr>'+''.join('<th>'+self.inline(c)+'</th>' for c in headers)+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+self.inline(c)+'</td>' for c in row)+'</tr>' for row in rows)+'</tbody></table></div>')
        def link(self,label,path):
            self.md.extend([f'[{label}]({path})','']);self.html.append('<p><a href="'+html.escape(path,quote=True)+'">'+html.escape(label)+'</a></p>')
    r=Report();f=lambda x:f'{float(x):.2f}';signed=lambda x:f'{float(x):+.2f}'
    lookup={(x['dataset'],x['family']):x for x in s['matched_summary']}
    best={x['dataset']:x for x in s['plan_winners'] if x['plan']=='combinations'}
    short_models=lambda value:' + '.join({'e5':'E5','openai':'O','aiteamvn':'T','jina':'J'}[x] for x in value.split('+'))
    short_reps=lambda value:'+'.join({'raw':'R','extraction':'E','anchors':'A'}[x] for x in value.split('+'))
    r.heading('Insight report on the full VietRAGLab experiment matrix',1)
    r.p('Written: 28/10/2026, Vietnam time. Scope: 4,231 successful cases, 430 method templates, 10 datasets, made up of 101 Plan 1 cases, 410 Plan 2 cases and 3,720 Plan 3 cases. This report analyzes completed runs; it does not rerun models or change the manuscript.')
    r.link('Open the full metrics table of the three plans','../campaign-metrics-2026-10-28-v15-complete/paper-style.html')
    r.p('Main conclusion: the suitable configuration depends on the dataset and on interactions between query, representation, encoder and lexical fusion. Plan 3 raises the best observed MRR on all 10 datasets, but turning every component on does not give the best configuration. The sections below show both the winning configurations and the pairs that change a single factor, to check this conclusion.')
    r.p('Conventions: scores are percentages; differences are percentage points (pp), not relative improvements. MRR@10 selects the illustrative rows. The other metrics on a row always belong to the same configuration. R = raw, E = extraction, A = anchors; O = OpenAI, T = AITeamVN, J = Jina.')
    r.heading('1. Scope and run settings')
    r.table(['Component','Value used'],[
      ['Data','At most 1,000 query–document pairs/dataset; seed 42; deduplicated corpus; 9,041 queries in total'],
      ['Plan 1','101 cases: the selected baselines of the paper, with extra baselines per dataset'],
      ['Plan 2','41 cases/dataset: one encoder, one representation, original/reformulated, dense-only/BM25; plus BM25-only rewrite'],
      ['Plan 3','372 cases/dataset: several encoders and/or several representations; both query modes and both lexical settings'],
      ['Shared dense matrix','15 non-empty encoder sets × 7 non-empty representation sets × 2 query modes × 2 lexical modes = 420 configurations/dataset'],
      ['Remaining cases','Two BM25-only modes/dataset and 11 extra baselines applied per dataset; 4,231 cases in total'],
      ['Dense models','E5, OpenAI, AITeamVN, Jina; independent embedding spaces, fused by score'],
      ['Query rewrite','Qwen/Qwen3-4B-Instruct-2507; CPU float32; 8 threads; input ≤4,096 tokens; output ≤256 tokens; do_sample=False; one shared artifact'],
      ['Corpus generation','Separate offline step; output kept as is under the observational policy, with diagnostics; Qwen does not replace the corpus generator'],
      ['Weights','Selected models and representations have equal weights; hybrid = 0.7 dense + 0.3 BM25'],
      ['BM25','Indexes raw parents only; k1=1.5; b=0.75; regex tokenization, no Vietnamese word segmentation'],
      ['Dense scoring','Cosine → max-pool children into parents → normalize/fuse representations → normalize/fuse models'],
      ['Search','Exact NumPy; candidate_k=100; no reranking; reports P@1, R@10, MRR@10, nDCG@10, R@20'],
      ['Cache','Reuses corpus transforms, indexes and embedding/query artifacts; quality fusion uses a score cache, whose time is not used as online latency']])
    r.table(['Encoder preset','Checkpoint in the artifact','Dimension','Contract notes'],[
      ['E5','intfloat/multilingual-e5-large','1,024','Prefix query: / passage:; raw limit field null, model-native behavior'],
      ['OpenAI','text-embedding-3-large','3,072','No query/document prefix; recorded raw limit 8,192 tokens'],
      ['AITeamVN','AITeamVN/Vietnamese_Embedding_v2','1,024','Raw limit 2,048; the native limit is stored separately as 8,192'],
      ['Jina','jinaai/jina-embeddings-v3','1.024','retrieval.query / retrieval.passage; raw limit 8.192']])
    r.p('These are the contracts in the evaluated artifacts, not an up-to-date description of external services/models. Transformed records share a 512-token budget. Parents without anchors are recorded and receive −inf dense evidence, with no automatic raw fallback. The number of pieces, coverage and input limits are therefore also part of the compared configuration.')
    r.p('Plan 2 is the single-encoder/single-view group of the matrix; some cases use a transformed view and a reformulated query at the same time. The plan number therefore does not by itself define a one-factor ablation. The component remarks below use pairs matched by configuration, not an arbitrary difference between two plans.')
    r.table(['Dataset','Query','Raw parents','Plan 1','Plan 2','Plan 3','Total'],[[d,s['dataset_sizes'][d]['queries'],s['dataset_sizes'][d]['parents'],s['grid_counts'][d]['paper'],41,372,sum(s['grid_counts'][d].values())] for d in DS])
    r.p('All 4,200 dense configurations of the shared cross product were checked and 8,920 configuration comparisons were created. Within each dataset, the dataset/corpus/qrels/query identity is uniform; the two query modes use the correct text artifacts. No score is averaged across datasets.')
    r.heading('2. Plan 3 raises the observed ceiling, but by very different amounts')
    r.table(['Dataset','Best Plan 1','Best Plan 2','Best Plan 3','Δ P3−P1','Δ P3−P2'],[[x['dataset'],f(x['plan1_best_mrr']),f(x['plan2_best_mrr']),f(x['plan3_best_mrr']),signed(x['plan3_minus_plan1_pp']),signed(x['plan3_minus_plan2_pp'])] for x in s['plans']])
    r.p('ViNewsQA gains the most: 75.17 → 84.46 MRR@10, +9.29 pp over the best Plan 1 baseline. VlogQA gains +5.89 pp and ViRHE4QA +5.92 pp. EduCoQA gains only +0.45 pp; ViMedAQA +0.81 pp; ALQAC +0.91 pp. The small gains on these sets should not be hidden by the remark “Plan 3 is better on every set”.')
    r.p('The Plan 2 maximum is below Plan 1 on ZaloLegalQA (91.37 versus 91.50) and ViMedAQA (88.87 versus 89.08). This does not mean every improvement fails: Plan 2 does not repeat the unchanged raw/original control, and the Plan 3 combinations still improve. It shows that changing a single representation or the query alone is not enough for these two sets.')
    r.p('The maxima were chosen after seeing results on the same evaluation set; Plan 3 has more configurations. The table shows the best observed level, not independent evidence that every Plan 3 solution is better or that every difference is statistically significant.')
    r.heading('3. Best configurations with all five metrics of the same run')
    r.table(['Dataset','Models','Views','Query','BM25','P@1','R@10','MRR@10','nDCG@10','R@20'],[[d,short_models(best[d]['models']),short_reps(best[d]['representations']),'Qwen' if best[d]['query_mode']=='reformulated' else 'Original','Yes' if best[d]['lexical']=='bm25' else 'No',*[f(best[d][m]) for m in METRICS]] for d in DS])
    r.p('All 10 winning configurations include extraction; 8/10 keep raw; only 2/10 use anchors. 6 configurations use 3 encoders, 2 use 2 encoders and 2 use all 4. 7/10 use the original query and 7/10 use BM25. These are properties of the selected rows, not a test of the effect of each module.')
    r.link('Full method IDs, weights, artifact hashes and source timing of the 30 winning rows per plan','plan-winners.csv')
    r.heading('4. Rewriting: a very consistent signal on CSConDa, but not a safe default')
    r.p('Keep the encoder set, representation set and lexical setting; change only original → Qwen. Each dataset has 210 matching dense pairs. The medians below are over configuration differences within a dataset, not a bootstrap over queries.')
    r.table(['Dataset','MRR up / 210','MRR down / 210','Median Δ MRR','Δ range'],[[d,lookup[d,'rewrite']['improved'],lookup[d,'rewrite']['harmed'],signed(lookup[d,'rewrite']['median_delta_pp']),f"{signed(lookup[d,'rewrite']['min_delta_pp'])} to {signed(lookup[d,'rewrite']['max_delta_pp'])}"] for d in DS])
    r.p('CSConDa improves on 210/210 pairs, median +1.70 pp; ViRHE4QA drops on 210/210 pairs, median −1.43 pp. VlogQA drops on 207/210 and ViRe4MRC on 197/210. This collection-level difference holds across the matrix and is stronger than an observation from E5 alone.')
    r.p('ZaloLegalQA and UIT-ViQuAD still have winning configurations that use Qwen although the median rewrite effect is negative: only 29/210 ZaloLegalQA configurations benefit, and 97/210 for UIT-ViQuAD. Rewriting can therefore help in some specific interactions, but a winning row that uses Qwen does not prove that rewriting improves most configurations of that dataset.')
    r.heading('5. Extraction helps depending on the collection; raw + extraction is the more robust choice over raw')
    r.p('Each column uses 60 pairs/dataset: 15 encoder subsets × 2 query modes × 2 lexical modes. Cells show the number of improved pairs / 60 and the median MRR change. R→E replaces raw; R→R+E adds extraction but keeps raw; E→R+E isolates the effect of keeping raw.')
    def cell(ds,family):
        a=lookup[ds,family];return f"{a['improved']}/{a['pairs']}; {signed(a['median_delta_pp'])} pp"
    r.table(['Dataset','R → E','R → R+E','E → R+E'],[[d,cell(d,'extraction_vs_raw'),cell(d,'raw_extraction_vs_raw'),cell(d,'retain_raw')] for d in DS])
    r.p('Replacing raw with extraction improves 60/60 pairs on VlogQA, ViRHE4QA, ViNewsQA and UIT-ViQuAD, but drops on 60/60 for EduCoQA; CSConDa drops on 51/60 and ViMedAQA on 59/60. Extraction-only is therefore not a safe replacement for every corpus.')
    r.p('Adding extraction while keeping raw has a positive median on all 10 datasets and improves all 60/60 pairs on 7 datasets. Compared with extraction-only, however, keeping raw lowers ViNewsQA on 60/60 pairs (median −1.50 pp) and ViRHE4QA on 52/60. Raw is a useful extra source on many sets but can also weaken a transformed channel that already fits.')
    r.p('The mechanism should remain a hypothesis: extraction changes the content, the number of indexed pieces, parent max pooling and sometimes the language. The current matrix does not separate these factors, so it cannot establish that “noise removal” alone produces the gains.')
    r.heading('6. Anchors help selectively; they do not always add points')
    r.table(['Dataset','R → A: up / 60; median','R+E → R+E+A: up / 60; median'],[[d,cell(d,'anchors_vs_raw'),cell(d,'add_anchors_to_raw_extraction')] for d in DS])
    r.p('Anchors-only is worse than raw on all 60/60 pairs for CSConDa, EduCoQA, ALQAC, ZaloLegalQA and ViMedAQA. On ViNewsQA, by contrast, all 60/60 pairs improve, median +7.50 pp. Adding anchors to R+E still improves 60/60 pairs on ViNewsQA (+2.40 pp) and 58/60 on ViRe4MRC (+0.54 pp); VlogQA drops on 58/60 (−2.92 pp), EduCoQA and ZaloLegalQA on 60/60.')
    r.p('Practical conclusion: anchors should not be judged by a single “full combination”. Their role as a replacement representation and as an addition to R+E must be examined separately. The ViRe4MRC result shows that a module can be weak alone but a useful addition when other sources are present.')
    r.heading('7. BM25 usually helps, but is not always part of the winning configuration')
    r.table(['Dataset','Dense → hybrid: up / 210','Median Δ MRR'],[[d,lookup[d,'add_bm25']['improved'],signed(lookup[d,'add_bm25']['median_delta_pp'])] for d in DS])
    r.p('BM25 improves 210/210 pairs on VlogQA, ViRHE4QA, ALQAC, ViNewsQA and UIT-ViQuAD; VlogQA has a median of +7.99 pp. On ZaloLegalQA the signal is weaker and depends more on the configuration: 119/210 pairs improve, median only +0.13 pp.')
    neighbors={(x['dataset'],x['change']):x for x in s['winner_neighbors']}
    r.table(['Illustrative row','MRR dense','MRR with BM25 added','Δ'],[[d,f(neighbors[d,'switch_lexical']['selected_mrr']),f(neighbors[d,'switch_lexical']['alternate_mrr']),signed(neighbors[d,'switch_lexical']['delta_pp'])] for d in ['CSConDa','ViRe4MRC','ZaloLegalQA']])
    r.p('The three rows above are the winning dense-only configurations of their datasets, with BM25 then switched on in exactly that configuration. How often BM25 helps in the matrix does not imply that the maximum of the matrix needs BM25. The lexical column should always be kept as a separate ablation factor.')
    r.heading('8. Multi-encoder fusion helps, but a fourth encoder does not guarantee a gain')
    r.p('Keep the views, query mode and lexical setting; compare each set of 3 encoders with the set of 4. Each dataset has 112 pairs (4 three-encoder sets × 7 views × 2 query modes × 2 lexical modes). Weights are redistributed equally after adding a model, so this is the effect of extending equal-weight fusion, not of adding a score with the other weights unchanged.')
    r.table(['Dataset','Fourth model added: up / 112','Down / 112','Median Δ MRR'],[[d,lookup[d,'fourth_model']['improved'],lookup[d,'fourth_model']['harmed'],signed(lookup[d,'fourth_model']['median_delta_pp'])] for d in DS])
    r.p('The fourth model helps most pairs, but the median is only about +0.15 to +0.62 pp; each dataset still has 27–39 pairs that drop. Among the maxima, VlogQA needs only E5+AITeamVN and UIT-ViQuAD also uses two encoders; only ViRHE4QA and ZaloLegalQA select all four. Fusion should be presented as choosing a model set by cost and benefit, not as “the more the better”.')
    r.heading('9. Query features: what the current data really supports')
    r.p('This section uses the saved query-level analysis of 220 fixed runs, not a new test over all 4,231 cases. Short ≤5 and long ≥13 are counts of whitespace tokens. The effects below have marginal 95% cluster-bootstrap CIs; the numbers of configuration pairs in the sections above are not independent statistical samples.')
    sub=read(PAPER/'analysis/subgroup-effects.csv')
    chosen=[]
    for model,contrast,feature in [('e5','retain_raw','short'),('jina','anchors','short'),('jina','anchors','long')]:
        for group in ['present','absent']:
            row=next(x for x in sub if (x['dataset'],x['model'],x['contrast'],x['feature'],x['group'])==('CSConDa',model,contrast,feature,group))
            label=('≤5' if group=='present' else '>5') if feature=='short' else ('≥13' if group=='present' else '<13')
            chosen.append([model.upper(),'R+E vs E' if contrast=='retain_raw' else 'A vs R',label+' tokens',row['n'],signed(row['delta_pp']),f"[{signed(row['ci_low'])}, {signed(row['ci_high'])}]"])
    r.table(['Dataset: CSConDa','Contrast','Query group','n','Δ MRR','95% CI'],chosen)
    r.p('On CSConDa, keeping raw helps E5 extraction for queries >5 tokens: +5.51 pp, CI [+4.10; +6.93], but no benefit is seen for the ≤5-token group. Jina anchors clearly lose points on long queries ≥13 tokens: −11.64 pp, CI [−15.06; −8.24]. The ≤5-token group has +0.96 pp but its CI [−1.21; +3.33] contains 0: it cannot be concluded that short queries should use anchors.')
    r.p('On CSConDa 442/1,000 queries match the abbreviation/informal lexicon, while on ViRHE4QA 765/1,000 queries are long (≥13 tokens). The results agree with the hypothesis that rewriting helps normalize some short support questions and may alter information in questions that are already complete; this mechanism is not proven. No informal/numeric/no-diacritics rule has been tested enough to serve as an automatic policy.')
    examples=load(PAPER/'analysis/qualitative-examples.json')
    r.table(['Dataset / qid','Original','Qwen output','RR@10 control → rewrite'],[[x['dataset']+' / '+x['qid'],x['query'],x['reformulated_query'],f(x['baseline_rr'])+' → '+f(x['treatment_rr'])] for ds,qid in [('CSConDa','2388'),('VlogQA','410')] for x in examples if x['dataset']==ds and str(x['qid'])==qid and x['contrast']=='rewrite'])
    r.p('The two examples were chosen by outcome for illustration. “dâu” → “dấu” shows that surface normalization can change the topic; model output was not edited to improve the result. With a depth-2 selector over 7 surface features and grouped 5-fold, none of the 10 datasets has a fully positive confidence interval against the global method chosen on the training folds. The report therefore supports conditional analysis but not a claim that a stable set of routing rules was found.')
    r.heading('10. Online cost: does it come from the representation or from the query/model?')
    r.p('The full table of 4,231 cases keeps historical component-probe timing. To compare costs in one environment, this section only uses the 161-case study: Xeon E5-2680 v4 CPU, 8 physical cores/8 threads, batch=1, concurrency=1, resident model/index. Each dataset takes 32 queries over 8 length strata; each search is repeated 3 times. There are 2,080 fresh local encodes and 15,456 actual searches. OpenAI keeps one measured request and Qwen uses the saved mean; the total is the sum of component means.')
    r.p('Timing samples use seed 42 + dataset index, 8 strata × 4 queries; means are weighted by stratum size. Each encoder profile has 2 warmups; each search method/round has 2 warmups. Saved runtime: Python 3.12, PyTorch 2.7.1+cpu, NumPy 2.2.6, Transformers 4.53.3. The retained OpenAI request has a round-trip time of 4.985 s; this report made no new embedding request.')
    r.p('T = total encoding time of the selected models + actual search + mean Qwen time when rewriting is on. Search covers vector products, parent pooling, BM25, normalization, fusion and top-100; no cached score matrix is used. Model/index loading and persistence are outside the timer. This is a composed mean, not an end-to-end p95 or a QPS throughput.')
    t={(x['dataset'],x['method']):x for x in s['controlled_fixed_timing']}
    display=[('CSConDa',i) for i in [0,1,4,5,6]]+[('VlogQA',i) for i in [0,2,6]]+[('ViNewsQA',i) for i in [0,2,3,6]]
    labels=['E5 R, Original','E5 R, Qwen','E5 E, Original','E5 A, Original','E5 R+E, Original','4 models R, Original','4 models R+E+A, Qwen']
    r.table(['Dataset','Method: all +BM25','MRR@10','Δ vs E5 R','Encode (s)','Search (ms)','Qwen (s)','Total (s/query)','Times E5 R'],[[d,labels[i],f(t[d,FIXED[i]]['MRR_percent']),signed(t[d,FIXED[i]]['delta_mrr_pp']),f"{t[d,FIXED[i]]['encoding_s']:.3f}",f(t[d,FIXED[i]]['search_ms']),f"{t[d,FIXED[i]]['qwen_s']:.3f}",f"{t[d,FIXED[i]]['time_s']:.3f}",f(t[d,FIXED[i]]['time_ratio'])] for d,i in display])
    r.p('The control in the timing table is the fixed E5 raw + BM25, not the best Plan 1 baseline of each dataset. On CSConDa, Qwen brings +2.18 pp but the total rises from 0.186 to 45.160 s/query, about 44.994 s of it from Qwen. On VlogQA, E5 extraction gains +4.20 pp while the total only rises from 0.147 to 0.160 s/query. The full combination reaches +3.42 pp but costs 40.686 s/query in the same protocol. Higher quality therefore does not mean better cost efficiency.')
    r.p('Changing R/E/A does not require encoding the query again for the same model; the difference is the amount of search/parent pooling. Adding an encoder requires another query encoding. Rewriting adds Qwen time. The three kinds of intervention thus have different cost structures although all can take part in score fusion. GPU latency or serving throughput cannot be inferred from this CPU measurement.')
    r.link('All 70 fixed-method timing rows on 10 datasets, with components and ratios','controlled-timing.csv')
    r.heading('11. Against the original paper scores: a separate descriptive comparison')
    r.table(['Dataset','Best published paper MRR','Best Plan 2/3 MRR','Descriptive difference'],[[x['dataset'],f(x['published_best_mrr']),f(x['plan3_best_mrr']),signed(x['best_minus_published_pp'])] for x in s['plans']])
    r.p('The published comparison is kept apart from the rerun Plan 1: the sample consists of deduplicated sampled pairs, but there is no evidence that the sample list matches the paper; local EduCoQA has 260 parents versus 262 in the paper version. Use the Plan 1 table on the same frozen data for the main controlled conclusion. The two references must not be merged into one baseline, and the differences above are not a test of beating the paper.')
    r.heading('12. Main remarks per dataset and next checks')
    comments={
      'CSConDa':'Rewriting helps across the matrix; R+E fits better than replacing raw entirely. The winner uses O+T+J, R+E, Qwen, dense-only. Query normalization and the lexical weight should be checked before adding a fourth model or anchors by default.',
      'EduCoQA':'Replacing raw with extraction drops on 60/60; R+E recovers relative to E but the final gain is small. The winner is +0.45 pp over the best Plan 1; interpretation should stay at that level.',
      'VlogQA':'Extraction and keeping raw help; rewriting and anchors usually hurt. The winner E5+T, R+E, original, BM25 reaches 51.64 MRR.',
      'ViRe4MRC':'Combining views helps although E/A alone are unstable; adding A to R+E improves 58/60. The winner uses E5+T+J, R+E+A, original, dense-only.',
      'ViRHE4QA':'Extraction helps on 60/60; rewriting drops on 210/210. The winner uses 4 models but only E, original and BM25; keeping raw is not an automatic priority.',
      'ALQAC':'The baseline is already high; the largest gain is +0.91 pp. R+E is more reasonable than anchors-only, but cost must be considered so that a small gain is not overstated.',
      'ZaloLegalQA':'Plan 2 does not beat the best baseline, while combining R+E+fusion helps more clearly. BM25/rewriting depend strongly on the configuration; the winner is dense-only, 4 models, Qwen.',
      'ViNewsQA':'Largest gain in the benchmark; E/A fit better than raw. Adding raw to E drops on 60/60, adding A to R+E improves 60/60. The winner is E+A, 3 models, original, BM25.',
      'ViMedAQA':'Replacing raw with E/A mostly hurts; keeping raw when adding E is better. The final gain of +0.81 pp calls for care when replacing representations.',
      'UIT-ViQuAD':'The winner only uses E5+T and R+E; Qwen helps in that configuration but rewriting is close to neutral or slightly negative over the matrix. Do not generalize from the winning row alone.'}
    r.table(['Dataset','Remark supported by data'],[[d,comments[d]] for d in DS])
    r.p('Suggested next checks: compare compact configurations on held-out data; test query conditions with labels/semantics better than surface flags; separate the effects of content selection, indexed-unit granularity and output language; evaluate the lexical weight instead of a single alpha. These are next steps, not completed experiments.')
    r.heading('13. Data sources and self-check of the report')
    r.p('This task involved no model inference, paid API call, corpus/query regeneration or quality rerun. Completion states rely on the snapshot and completion artifacts, not on the leftover “timing pending” boilerplate in the old README. Configuration pairs share queries, so the 60/210/112 pairs are not independent repetitions or p-values.')
    r.table(['Self-check question','Conclusion'],[
      ['Is the observed contribution concrete?','Yes: Q/E/A/raw retention/BM25/model count are separated, with pair counts and differences per dataset.'],
      ['Are metric names and baselines clear?','Yes: score in %, delta in pp; best Plan 1 kept apart from the fixed E5 control; five metrics from the same winning run.'],
      ['Is a maximum confused with significance?','No: maxima are marked post hoc; CIs only come from the existing query-level analysis, no new test is created.'],
      ['Are data scope and timing stated?','Yes: 4,231 sampled retrieval-only cases; the 161-case controlled component timing is separate from the full-table probes.'],
      ['Are mechanism or routing claims stronger than the data?','No: mechanism remarks are hypotheses; the routing result that does not beat the global method and the short-anchor CI containing zero are kept.']])
    r.link('Machine-readable summary and source hashes','summary.json')
    r.link('8,920 configuration pairs with method IDs, artifact hashes and all five metric deltas','matched-effects.csv')
    r.link('Improved/dropped/median statistics of the pairs','matched-summary.csv')
    r.link('Score ceilings per representation set','representation-ceilings.csv')
    r.link('Neighbors of the winning configurations, used for the BM25 and interaction examples','winner-neighbors.csv')
    for label,path in [('Source snapshot',SOURCE/'snapshot.json'),('Quality metrics CSV',SOURCE/'metrics.csv'),('Timing completion',LATENCY/'completion.json'),('Timing protocol',ROOT/'eval/outputs/jobs/paper-common-environment-2026-10-28/preflight.json')]:
        r.link(label,os.path.relpath(path,OUT))
    (OUT/'report.md').write_text('\n'.join(r.md),encoding='utf-8')
    style='''body{font:16px/1.65 system-ui,sans-serif;color:#263440;background:#f3f5f7;margin:0}main{max-width:1340px;margin:28px auto;background:white;padding:34px 42px}h1{font-size:30px;line-height:1.3}h2{font-size:23px;margin-top:38px;border-top:1px solid #d6dee3;padding-top:20px}p{max-width:1120px}a{color:#285b82}code{font-size:.9em;background:#f0f4f6;padding:2px 4px;overflow-wrap:anywhere}.table-wrap{overflow:auto;margin:18px 0 24px}table{border-collapse:collapse;width:100%;font-size:14px;line-height:1.45}thead{background:#eff4f7}th,td{padding:10px 11px;text-align:left;vertical-align:top;border-bottom:1px solid #e0e6ea}th{white-space:nowrap}tbody tr:nth-child(even){background:#fafbfc}td:first-child{font-weight:600;white-space:nowrap}@media print{body{background:white}main{padding:0;margin:0;max-width:none}h2{break-after:avoid}tr{break-inside:avoid}table{font-size:10px}.table-wrap{overflow:visible}}'''
    (OUT/'index.html').write_text('<!doctype html><html lang="vi"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>VietRAGLab — Full campaign insights</title><style>'+style+'</style><main>'+''.join(r.html)+'</main></html>',encoding='utf-8')
    manifest=dict(status='VERIFIED_DESCRIPTIVE_REPORT',created_at=datetime.now(ZoneInfo('Asia/Ho_Chi_Minh')).isoformat(),
        sources=s['sources'],quality_cases=s['quality_cases'],matched_pairs=s['matched_pair_count'],
        files=[dict(path=p.name,sha256=digest(p)) for p in sorted(OUT.iterdir()) if p.is_file() and p.name!='manifest.json'])
    (OUT/'manifest.json').write_text(json.dumps(manifest,indent=2,ensure_ascii=False)+'\n')


if __name__=='__main__':
    result=analyze()
    render_report(result)
    print(json.dumps({k:result[k] for k in ['quality_cases','complete_dense_core_cases','matched_pair_count','observed_plan3_winner_profile']},ensure_ascii=False))

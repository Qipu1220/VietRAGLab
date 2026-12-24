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
    r.heading('Báo cáo insight từ toàn bộ ma trận thực nghiệm VietRAGLab',1)
    r.p('Ngày lập: 28/10/2026, múi giờ Việt Nam. Phạm vi: 4.231 case đã thành công, 430 method templates, 10 dataset, gồm 101 case Plan 1, 410 case Plan 2 và 3.720 case Plan 3. Đây là báo cáo phân tích kết quả đã chạy; không chạy lại model hoặc thay đổi manuscript.')
    r.link('Mở bảng metrics đầy đủ của cả 3 plan','../campaign-metrics-2026-10-28-v15-complete/paper-style.html')
    r.p('Kết luận chính: cấu hình phù hợp phụ thuộc dataset và tương tác giữa query, representation, encoder và lexical fusion. Plan 3 mở rộng mức MRR quan sát được trên cả 10 dataset, nhưng bật toàn bộ thành phần không cho cấu hình tốt nhất. Phần dưới trình bày cả cấu hình thắng và các cặp chỉ thay một yếu tố để kiểm tra kết luận này.')
    r.p('Quy ước: các score là phần trăm; chênh lệch là điểm phần trăm (pp), không phải phần trăm cải thiện tương đối. MRR@10 là tiêu chí chọn dòng minh hoạ. Những metric khác trên cùng dòng luôn thuộc cùng một cấu hình. R = raw, E = extraction, A = anchors; O = OpenAI, T = AITeamVN, J = Jina.')
    r.heading('1. Phạm vi và thông số chạy')
    r.table(['Thành phần','Giá trị đã chạy'],[
      ['Dữ liệu','Tối đa 1.000 cặp query–document/dataset; seed 42; deduplicate corpus; 9.041 query tổng cộng'],
      ['Plan 1','101 case: các baseline đã chọn của paper, có baseline phụ theo từng dataset'],
      ['Plan 2','41 case/dataset: một encoder, một representation, original/reformulated, dense-only/BM25; thêm BM25-only rewrite'],
      ['Plan 3','372 case/dataset: nhiều encoder và/hoặc nhiều representation; đủ hai query modes và hai lexical settings'],
      ['Ma trận dense chung','15 tập encoder không rỗng × 7 tập representation không rỗng × 2 query modes × 2 lexical modes = 420 cấu hình/dataset'],
      ['Các case còn lại','Hai BM25-only modes/dataset và 11 baseline bổ sung áp dụng theo dataset; tổng 4.231 case'],
      ['Dense models','E5, OpenAI, AITeamVN, Jina; embedding spaces độc lập, fusion bằng score'],
      ['Query rewrite','Qwen/Qwen3-4B-Instruct-2507; CPU float32; 8 threads; input ≤4.096 tokens; output ≤256 tokens; do_sample=False; một artifact dùng chung'],
      ['Corpus generation','Offline riêng biệt; output được giữ nguyên theo chính sách observational, với diagnostics; không dùng Qwen để thay corpus generator'],
      ['Weights','Các model và representation được chọn có trọng số bằng nhau; hybrid = dense 0,7 + BM25 0,3'],
      ['BM25','Chỉ index raw parents; k1=1,5; b=0,75; tokenization regex, không word segmentation tiếng Việt'],
      ['Dense scoring','Cosine → max-pool child về parent → normalize/fuse representation → normalize/fuse model'],
      ['Search','Exact NumPy; candidate_k=100; không rerank; báo cáo P@1, R@10, MRR@10, nDCG@10, R@20'],
      ['Cache','Tái sử dụng corpus transforms, indexes, embedding/query artifacts; quality fusion dùng score cache, không dùng thời gian này làm online latency']])
    r.table(['Encoder preset','Checkpoint trong artifact','Dimension','Contract cần lưu ý'],[
      ['E5','intfloat/multilingual-e5-large','1.024','Prefix query: / passage:; raw limit field null, dùng model-native behavior'],
      ['OpenAI','text-embedding-3-large','3.072','Không query/document prefix; raw limit ghi nhận 8.192 tokens'],
      ['AITeamVN','AITeamVN/Vietnamese_Embedding_v2','1.024','Raw limit 2.048; native limit được lưu riêng là 8.192'],
      ['Jina','jinaai/jina-embeddings-v3','1.024','retrieval.query / retrieval.passage; raw limit 8.192']])
    r.p('Đây là contract trong các artifact được đánh giá, không phải mô tả cập nhật của dịch vụ/model bên ngoài. Transformed records có budget chung 512 tokens. Parent thiếu anchors được ghi nhận và nhận dense evidence −inf, không tự thêm raw fallback. Vì vậy, số piece, coverage và giới hạn input cũng là một phần của cấu hình đang so sánh.')
    r.p('Plan 2 là nhóm single-encoder/single-view của ma trận; một số case đồng thời dùng transformed view và reformulated query. Vì vậy, số thứ tự plan không tự tạo ra ablation một yếu tố. Các nhận xét về thành phần dưới đây dùng cặp được ghép theo cấu hình, không lấy hiệu hai plan một cách tuỳ ý.')
    r.table(['Dataset','Query','Raw parents','Plan 1','Plan 2','Plan 3','Tổng'],[[d,s['dataset_sizes'][d]['queries'],s['dataset_sizes'][d]['parents'],s['grid_counts'][d]['paper'],41,372,sum(s['grid_counts'][d].values())] for d in DS])
    r.p('Đã kiểm tra đủ 4.200 cấu hình dense trong tích chéo chung và tạo 8.920 đối chiếu cấu hình. Trong từng dataset, dataset/corpus/qrels/query identity đồng nhất; hai query modes dùng đúng text artifact tương ứng. Không tính score trung bình gộp các dataset.')
    r.heading('2. Plan 3 tăng trần điểm quan sát được, nhưng mức tăng rất khác nhau')
    r.table(['Dataset','Plan 1 tốt nhất','Plan 2 tốt nhất','Plan 3 tốt nhất','Δ P3−P1','Δ P3−P2'],[[x['dataset'],f(x['plan1_best_mrr']),f(x['plan2_best_mrr']),f(x['plan3_best_mrr']),signed(x['plan3_minus_plan1_pp']),signed(x['plan3_minus_plan2_pp'])] for x in s['plans']])
    r.p('ViNewsQA tăng mạnh nhất: 75,17 → 84,46 MRR@10, +9,29 pp so với baseline Plan 1 tốt nhất. VlogQA tăng +5,89 pp và ViRHE4QA +5,92 pp. EduCoQA chỉ tăng +0,45 pp; ViMedAQA +0,81 pp; ALQAC +0,91 pp. Mức tăng nhỏ ở các tập này không nên bị che bởi nhận xét “Plan 3 tốt hơn trên mọi tập”.')
    r.p('Plan 2 có điểm cực đại thấp hơn Plan 1 ở ZaloLegalQA (91,37 so với 91,50) và ViMedAQA (88,87 so với 89,08). Điều này không có nghĩa mọi cải tiến đều thất bại: Plan 2 không chứa lại control raw/original không đổi, còn các kết hợp trong Plan 3 vẫn cải thiện. Kết quả chỉ ra rằng thay một hướng biểu diễn hoặc query riêng lẻ chưa đủ cho hai tập này.')
    r.p('Các cực đại được chọn sau khi xem kết quả trên cùng tập đánh giá; Plan 3 có nhiều cấu hình hơn. Bảng thể hiện mức tốt nhất đã quan sát, không phải bằng chứng độc lập rằng mọi giải pháp Plan 3 đều tốt hơn hoặc các chênh lệch đều có ý nghĩa thống kê.')
    r.heading('3. Cấu hình tốt nhất và đủ năm metrics của cùng một run')
    r.table(['Dataset','Models','Views','Query','BM25','P@1','R@10','MRR@10','nDCG@10','R@20'],[[d,short_models(best[d]['models']),short_reps(best[d]['representations']),'Qwen' if best[d]['query_mode']=='reformulated' else 'Original','Có' if best[d]['lexical']=='bm25' else 'Không',*[f(best[d][m]) for m in METRICS]] for d in DS])
    r.p('Cả 10 cấu hình thắng đều có extraction; 8/10 vẫn giữ raw; chỉ 2/10 dùng anchors. Có 6 cấu hình dùng 3 encoder, 2 dùng 2 encoder và 2 dùng cả 4. Có 7/10 dùng original query và 7/10 dùng BM25. Đây là đặc điểm của những dòng được chọn, chưa phải kiểm định tác dụng của từng module.')
    r.link('Method ID đầy đủ, weights, artifact hashes và timing nguồn của 30 dòng thắng theo plan','plan-winners.csv')
    r.heading('4. Rewrite: tín hiệu rất nhất quán trên CSConDa, nhưng không thể bật mặc định')
    r.p('Giữ nguyên encoder set, representation set và lexical setting; chỉ đổi original → Qwen. Mỗi dataset có 210 cặp dense phù hợp. Trung vị dưới đây tính giữa các chênh lệch cấu hình trong cùng dataset, không phải bootstrap trên query.')
    r.table(['Dataset','Tăng MRR / 210','Giảm MRR / 210','Trung vị Δ MRR','Khoảng Δ'],[[d,lookup[d,'rewrite']['improved'],lookup[d,'rewrite']['harmed'],signed(lookup[d,'rewrite']['median_delta_pp']),f"{signed(lookup[d,'rewrite']['min_delta_pp'])} đến {signed(lookup[d,'rewrite']['max_delta_pp'])}"] for d in DS])
    r.p('CSConDa tăng ở 210/210 cặp, trung vị +1,70 pp; ViRHE4QA giảm ở 210/210 cặp, trung vị −1,43 pp. VlogQA giảm 207/210 và ViRe4MRC giảm 197/210. Đây là sự khác biệt theo collection xuyên suốt ma trận, mạnh hơn một quan sát chỉ từ E5.')
    r.p('ZaloLegalQA và UIT-ViQuAD vẫn có cấu hình thắng dùng Qwen dù trung vị rewrite âm: chỉ 29/210 cấu hình ZaloLegalQA được lợi, còn UIT-ViQuAD có 97/210. Rewrite do đó có thể hữu ích trong một số tương tác cụ thể, nhưng việc một dòng thắng dùng Qwen không chứng minh rewrite cải thiện phần lớn cấu hình của dataset đó.')
    r.heading('5. Extraction có lợi theo collection; raw + extraction là hướng bền hơn so với raw')
    r.p('Mỗi cột dùng 60 cặp/dataset: 15 encoder subsets × 2 query modes × 2 lexical modes. Các ô ghi số cặp tăng / 60 và trung vị thay đổi MRR. So sánh R→E thay raw; R→R+E thêm extraction nhưng giữ raw; E→R+E kiểm tra riêng việc giữ raw.')
    def cell(ds,family):
        a=lookup[ds,family];return f"{a['improved']}/{a['pairs']}; {signed(a['median_delta_pp'])} pp"
    r.table(['Dataset','R → E','R → R+E','E → R+E'],[[d,cell(d,'extraction_vs_raw'),cell(d,'raw_extraction_vs_raw'),cell(d,'retain_raw')] for d in DS])
    r.p('Thay raw bằng extraction tăng ở 60/60 cặp trên VlogQA, ViRHE4QA, ViNewsQA và UIT-ViQuAD, nhưng giảm ở 60/60 EduCoQA; CSConDa giảm 51/60 và ViMedAQA giảm 59/60. Vì vậy, extraction-only không phải một bước thay thế an toàn cho mọi corpus.')
    r.p('Thêm extraction mà giữ raw có trung vị dương ở cả 10 dataset và tăng ở toàn bộ 60/60 cặp trên 7 dataset. Tuy nhiên, so với extraction-only, giữ raw làm ViNewsQA giảm 60/60 cặp (trung vị −1,50 pp), và ViRHE4QA giảm 52/60. Raw là nguồn bổ sung hữu ích ở nhiều tập nhưng cũng có thể làm yếu một transformed channel đã phù hợp.')
    r.p('Diễn giải cơ chế cần giữ mức giả thuyết: extraction thay đổi nội dung, số indexed pieces, parent max pooling và đôi khi cả ngôn ngữ. Ma trận hiện tại chưa tách riêng những yếu tố này để kết luận chắc chắn rằng chỉ “loại nhiễu” tạo ra mức tăng.')
    r.heading('6. Anchors là module có ích chọn lọc, không phải thành phần luôn cộng thêm điểm')
    r.table(['Dataset','R → A: tăng / 60; median','R+E → R+E+A: tăng / 60; median'],[[d,cell(d,'anchors_vs_raw'),cell(d,'add_anchors_to_raw_extraction')] for d in DS])
    r.p('Anchors-only kém raw ở toàn bộ 60/60 cặp trên CSConDa, EduCoQA, ALQAC, ZaloLegalQA và ViMedAQA. Ngược lại, trên ViNewsQA cả 60/60 cặp đều tăng, trung vị +7,50 pp. Khi thêm anchors vào R+E, ViNewsQA vẫn tăng 60/60 cặp (+2,40 pp), ViRe4MRC tăng 58/60 (+0,54 pp); VlogQA giảm 58/60 (−2,92 pp), EduCoQA và ZaloLegalQA giảm 60/60.')
    r.p('Kết luận vận hành: không nên đánh giá anchors chỉ bằng một “full combination”. Cần nhìn riêng vai trò thay representation và vai trò bổ sung vào R+E. Kết quả ViRe4MRC cho thấy một module có thể không mạnh khi đứng riêng, nhưng bổ sung hữu ích khi các nguồn khác đã có mặt.')
    r.heading('7. BM25 thường giúp, nhưng không phải lúc nào cũng nằm trong cấu hình thắng')
    r.table(['Dataset','Dense → hybrid: tăng / 210','Trung vị Δ MRR'],[[d,lookup[d,'add_bm25']['improved'],signed(lookup[d,'add_bm25']['median_delta_pp'])] for d in DS])
    r.p('BM25 tăng điểm ở 210/210 cặp trên VlogQA, ViRHE4QA, ALQAC, ViNewsQA và UIT-ViQuAD; VlogQA có trung vị +7,99 pp. Trên ZaloLegalQA, tín hiệu yếu và phụ thuộc cấu hình hơn: 119/210 cặp tăng, trung vị chỉ +0,13 pp.')
    neighbors={(x['dataset'],x['change']):x for x in s['winner_neighbors']}
    r.table(['Dòng minh hoạ','MRR dense','MRR sau thêm BM25','Δ'],[[d,f(neighbors[d,'switch_lexical']['selected_mrr']),f(neighbors[d,'switch_lexical']['alternate_mrr']),signed(neighbors[d,'switch_lexical']['delta_pp'])] for d in ['CSConDa','ViRe4MRC','ZaloLegalQA']])
    r.p('Cả ba dòng trên là cấu hình dense-only thắng của dataset tương ứng, rồi bật BM25 trong đúng cấu hình đó. Tần suất được lợi của BM25 trong ma trận không đồng nghĩa cực đại của ma trận nhất thiết cần BM25. Cột lexical luôn cần được giữ như một yếu tố ablation riêng.')
    r.heading('8. Fusion nhiều encoder có ích, nhưng encoder thứ tư không đảm bảo tăng điểm')
    r.p('Giữ nguyên views, query mode và lexical setting; so từng tập 3 encoder với tập 4 encoder. Mỗi dataset có 112 cặp (4 tập ba encoder × 7 views × 2 query modes × 2 lexical modes). Trọng số được chia đều lại sau khi thêm model, nên đây là tác động của việc mở rộng equal-weight fusion, không phải thêm một score với trọng số giữ nguyên.')
    r.table(['Dataset','Thêm model thứ tư: tăng / 112','Giảm / 112','Trung vị Δ MRR'],[[d,lookup[d,'fourth_model']['improved'],lookup[d,'fourth_model']['harmed'],signed(lookup[d,'fourth_model']['median_delta_pp'])] for d in DS])
    r.p('Model thứ tư giúp đa số cặp nhưng mức trung vị chỉ khoảng +0,15 đến +0,62 pp; mỗi dataset vẫn có 27–39 cặp bị giảm. Trong các cực đại, VlogQA chỉ cần E5+AITeamVN và UIT-ViQuAD cũng dùng hai encoder; chỉ ViRHE4QA và ZaloLegalQA chọn đủ bốn. Nên trình bày fusion như lựa chọn tập model theo chi phí/hiệu quả, không mặc định “càng nhiều càng tốt”.')
    r.heading('9. Đặc điểm query: những gì dữ liệu hiện tại thực sự hỗ trợ')
    r.p('Phần này dùng phân tích query-level đã lưu cho 220 run cố định, không phải kiểm định mới trên tất cả 4.231 cực đại. Short ≤5 và long ≥13 là số whitespace tokens. Các hiệu ứng dưới đây có marginal 95% cluster-bootstrap CI; số cặp cấu hình ở các mục trên không phải số mẫu thống kê độc lập.')
    sub=read(PAPER/'analysis/subgroup-effects.csv')
    chosen=[]
    for model,contrast,feature in [('e5','retain_raw','short'),('jina','anchors','short'),('jina','anchors','long')]:
        for group in ['present','absent']:
            row=next(x for x in sub if (x['dataset'],x['model'],x['contrast'],x['feature'],x['group'])==('CSConDa',model,contrast,feature,group))
            label=('≤5' if group=='present' else '>5') if feature=='short' else ('≥13' if group=='present' else '<13')
            chosen.append([model.upper(),'R+E so với E' if contrast=='retain_raw' else 'A so với R',label+' tokens',row['n'],signed(row['delta_pp']),f"[{signed(row['ci_low'])}, {signed(row['ci_high'])}]"])
    r.table(['Dataset: CSConDa','Contrast','Nhóm query','n','Δ MRR','95% CI'],chosen)
    r.p('Trong CSConDa, giữ raw giúp E5 extraction với query >5 tokens: +5,51 pp, CI [+4,10; +6,93], nhưng chưa thấy lợi ích ở nhóm ≤5 tokens. Jina anchors gây mất điểm rõ ở query dài ≥13 tokens: −11,64 pp, CI [−15,06; −8,24]. Nhóm ≤5 tokens có +0,96 pp nhưng CI [−1,21; +3,33] chứa 0: không thể kết luận query ngắn nên dùng anchors.')
    r.p('CSConDa có 442/1.000 query khớp lexicon viết tắt/informal, còn ViRHE4QA có 765/1.000 query dài ≥13 tokens. Kết quả nhất quán với giả thuyết rewrite có thể giúp chuẩn hoá một số câu hỗ trợ ngắn, và có thể làm thay đổi thông tin trong câu hỏi vốn đầy đủ; nhưng chưa chứng minh đây là cơ chế. Không có quy tắc informal/numeric/no-diacritics được kiểm định đủ để dùng như policy tự động.')
    examples=load(PAPER/'analysis/qualitative-examples.json')
    r.table(['Dataset / qid','Original','Qwen output','RR@10 control → rewrite'],[[x['dataset']+' / '+x['qid'],x['query'],x['reformulated_query'],f(x['baseline_rr'])+' → '+f(x['treatment_rr'])] for ds,qid in [('CSConDa','2388'),('VlogQA','410')] for x in examples if x['dataset']==ds and str(x['qid'])==qid and x['contrast']=='rewrite'])
    r.p('Hai ví dụ được chọn theo outcome để minh hoạ. “dâu” → “dấu” cho thấy chuẩn hoá bề mặt có thể đổi chủ đề; không sửa output model để làm đẹp kết quả. Với selector depth-2 dùng 7 surface features và grouped 5-fold, cả 10 dataset đều chưa có khoảng tin cậy dương hoàn toàn so với phương pháp global được chọn ở training fold. Vì vậy, report hỗ trợ hướng phân tích điều kiện, chưa hỗ trợ tuyên bố đã tìm được bộ luật routing ổn định.')
    r.heading('10. Hiệu năng online: chi phí nằm ở representation hay query/model?')
    r.p('Bảng đầy đủ 4.231 case giữ timing component-probe lịch sử. Để nhận xét chi phí trên cùng môi trường, mục này dùng riêng nghiên cứu 161 case: Xeon E5-2680 v4 CPU, 8 physical cores/8 threads, batch=1, concurrency=1, model/index resident. Mỗi dataset lấy 32 query theo 8 length strata; mỗi search lặp 3 lần. Có 2.080 fresh local encodes và 15.456 actual searches. OpenAI giữ một request đã đo, Qwen dùng mean đã lưu; total là tổng component means.')
    r.p('Sampling timing dùng seed 42 + dataset index, 8 strata × 4 query; mean được weighted theo quy mô strata. Mỗi encoder profile có 2 warmups; mỗi search method/round có 2 warmups. Runtime đã lưu: Python 3.12, PyTorch 2.7.1+cpu, NumPy 2.2.6, Transformers 4.53.3. Request OpenAI giữ lại có thời gian round-trip 4,985 s; không có request embedding mới trong report này.')
    r.p('T = tổng thời gian encode của model được chọn + search thực tế + mean Qwen khi bật rewrite. Search gồm vector products, parent pooling, BM25, normalization, fusion và top-100; không dùng cached score matrix. Load model/index và persistence nằm ngoài timer. Đây là composed mean, không phải p95 end-to-end hoặc throughput QPS.')
    t={(x['dataset'],x['method']):x for x in s['controlled_fixed_timing']}
    display=[('CSConDa',i) for i in [0,1,4,5,6]]+[('VlogQA',i) for i in [0,2,6]]+[('ViNewsQA',i) for i in [0,2,3,6]]
    labels=['E5 R, Original','E5 R, Qwen','E5 E, Original','E5 A, Original','E5 R+E, Original','4 models R, Original','4 models R+E+A, Qwen']
    r.table(['Dataset','Method: tất cả +BM25','MRR@10','Δ so với E5 R','Encode (s)','Search (ms)','Qwen (s)','Total (s/query)','Lần so với E5 R'],[[d,labels[i],f(t[d,FIXED[i]]['MRR_percent']),signed(t[d,FIXED[i]]['delta_mrr_pp']),f"{t[d,FIXED[i]]['encoding_s']:.3f}",f(t[d,FIXED[i]]['search_ms']),f"{t[d,FIXED[i]]['qwen_s']:.3f}",f"{t[d,FIXED[i]]['time_s']:.3f}",f(t[d,FIXED[i]]['time_ratio'])] for d,i in display])
    r.p('Đối chứng ở bảng timing là E5 raw + BM25 cố định, không phải baseline Plan 1 tốt nhất mỗi dataset. Trên CSConDa, Qwen đem +2,18 pp nhưng total từ 0,186 lên 45,160 s/query; phần Qwen khoảng 44,994 s. Trên VlogQA, E5 extraction tăng +4,20 pp trong khi total chỉ từ 0,147 lên 0,160 s/query. Full combination đạt +3,42 pp nhưng tốn 40,686 s/query trong cùng protocol. Vì vậy, tăng chất lượng không đồng nghĩa hiệu quả về chi phí.')
    r.p('Đổi R/E/A không cần encode lại query cho cùng một model; khác biệt nằm ở lượng search/parent pooling. Thêm encoder cần thêm query encoding. Bật rewrite thêm thời gian Qwen. Ba loại can thiệp này vì thế có cấu trúc chi phí khác nhau dù đều có thể tham gia score fusion. Không suy diễn GPU latency hay serving throughput từ phép đo CPU này.')
    r.link('Đủ 70 dòng timing fixed-method trên 10 dataset, có thành phần và ratio','controlled-timing.csv')
    r.heading('11. So với score paper gốc: để đối chiếu mô tả riêng')
    r.table(['Dataset','MRR tốt nhất paper công bố','MRR tốt nhất Plan 2/3','Chênh lệch mô tả'],[[x['dataset'],f(x['published_best_mrr']),f(x['plan3_best_mrr']),signed(x['best_minus_published_pp'])] for x in s['plans']])
    r.p('So sánh công bố được tách khỏi Plan 1 chạy lại: cách sample là sampled pairs có dedup, nhưng chưa có bằng chứng danh sách sample giống paper; EduCoQA local có 260 parents so với 262 của phiên bản paper. Dùng bảng Plan 1 cùng frozen data cho kết luận kiểm soát chính. Không gộp hai mốc thành cùng một baseline và không gọi chênh lệch bảng trên là kiểm định thắng paper.')
    r.heading('12. Nhận xét chính theo từng dataset và hướng kiểm chứng tiếp')
    comments={
      'CSConDa':'Rewrite có lợi xuyên ma trận; R+E hợp hơn thay raw hoàn toàn. Winner dùng O+T+J, R+E, Qwen, dense-only. Cần ưu tiên kiểm chứng chuẩn hoá query và lexical weight thay vì mặc định thêm model thứ tư/anchors.',
      'EduCoQA':'Extraction thay raw giảm 60/60; R+E phục hồi so với E nhưng lợi ích cuối cùng nhỏ. Winner +0,45 pp so với Plan 1 tốt nhất; cần giữ mức diễn giải tương ứng.',
      'VlogQA':'Extraction và giữ raw có lợi; rewrite và anchors thường làm giảm. Winner E5+T, R+E, original, BM25 đạt 51,64 MRR.',
      'ViRe4MRC':'Phối hợp views có ích dù E/A đứng riêng không ổn định; thêm A vào R+E tăng 58/60. Winner dùng E5+T+J, R+E+A, original, dense-only.',
      'ViRHE4QA':'Extraction có lợi 60/60; rewrite giảm 210/210. Winner dùng 4 models nhưng chỉ E, original và BM25; giữ raw không phải ưu tiên tự động.',
      'ALQAC':'Baseline đã cao; mức tăng tối đa +0,91 pp. R+E hợp lý hơn anchors-only, nhưng cần nhìn chi phí để không phóng đại lợi ích nhỏ.',
      'ZaloLegalQA':'Plan 2 không vượt baseline tốt nhất, còn kết hợp R+E+fusion giúp rõ hơn. BM25/rewrite phụ thuộc mạnh cấu hình; winner dense-only, 4 models, Qwen.',
      'ViNewsQA':'Lợi ích lớn nhất trong benchmark; E/A phù hợp hơn raw. Raw thêm vào E giảm 60/60, A thêm vào R+E tăng 60/60. Winner E+A, 3 models, original, BM25.',
      'ViMedAQA':'E/A thay raw chủ yếu làm giảm; giữ raw khi thêm E tốt hơn. Gain cuối cùng +0,81 pp, cho thấy cần thận trọng với thay thế representation.',
      'UIT-ViQuAD':'Winner chỉ dùng E5+T và R+E; Qwen hữu ích ở cấu hình đó nhưng rewrite toàn ma trận gần trung tính/âm nhẹ. Không khái quát từ riêng dòng thắng.'}
    r.table(['Dataset','Nhận xét có số liệu hỗ trợ'],[[d,comments[d]] for d in DS])
    r.p('Báo cáo gợi ý kiểm chứng tiếp theo: so các cấu hình gọn trên dữ liệu held-out; kiểm tra điều kiện query bằng nhãn/ngữ nghĩa tốt hơn surface flags; tách tác động content selection, indexed-unit granularity và output language; đánh giá lexical weight thay vì chỉ một alpha. Đây là hướng tiếp theo, chưa phải thí nghiệm đã thực hiện.')
    r.heading('13. Nguồn dữ liệu và tự kiểm tra report')
    r.p('Không có model inference, paid API call, corpus/query regeneration hay quality rerun trong tác vụ này. Các trạng thái hoàn thành dựa vào snapshot và completion artifacts, không dựa vào dòng boilerplate timing pending còn trong README cũ. Các cặp cấu hình dùng chung query nên không xem 60/210/112 cặp là số lần lặp độc lập hoặc là p-value.')
    r.table(['Câu hỏi tự kiểm tra','Kết luận'],[
      ['Đóng góp quan sát có cụ thể không?','Có: tách Q/E/A/raw retention/BM25/model-count với số cặp và mức chênh lệch từng dataset.'],
      ['Tên metric và baseline rõ không?','Có: score %, delta pp; Plan 1 best riêng với E5 fixed control; năm metrics cùng một winner run.'],
      ['Có nhầm cực đại với significance không?','Không: max được gắn post-hoc; CI chỉ dùng từ phân tích query-level đã có, không tạo kiểm định mới.'],
      ['Phạm vi dữ liệu và timing có được ghi không?','Có: 4.231 case sampled retrieval-only; 161-case controlled component timing tách riêng full-table probes.'],
      ['Có khẳng định cơ chế hoặc routing quá dữ liệu không?','Không: nhận xét cơ chế là giả thuyết; giữ kết quả routing chưa vượt global và CI ngắn-anchor chứa zero.']])
    r.link('Tóm tắt máy đọc được và source hashes','summary.json')
    r.link('8.920 cặp cấu hình với method IDs, artifact hashes và đủ năm metric deltas','matched-effects.csv')
    r.link('Thống kê tăng/giảm/trung vị của các cặp','matched-summary.csv')
    r.link('Trần điểm theo từng representation set','representation-ceilings.csv')
    r.link('Các cấu hình lân cận winner dùng cho ví dụ BM25 và tương tác','winner-neighbors.csv')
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

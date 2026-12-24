# Archived datasets

Archived from the active benchmark scope on **05 October 2026**. The active
10-dataset run list and Table 10/11 grouping are in [dataset-scope.md](dataset-scope.md).
These datasets are excluded from new runs and automatic resumes unless the user
explicitly requests them. Archiving this documentation does not delete or move
raw data, qrels, transformation proposals, code profiles, caches or paid artifacts.

## Dataset inventory

| Dataset | Sources retained | Historical proposals | Retained latest experiment |
|---|---|---|---|
| ViHERMES | `eval/datasets/ViHERMES/qa.csv`, `contexts.csv` | [Analysis](../corpus_transformations/ViHERMES/analysis.md) | `eval/outputs/docker/vihermes/full-transformed-q1000` |
| VixSTORY | `eval/datasets/VixSTORY/qa.csv`, `contexts.csv` | [Analysis](../corpus_transformations/VixSTORY/analysis.md) | `eval/outputs/docker/VixSTORY-mixed-multi` |

## Historical status snapshot

The following rows and evidence were moved from `eval/reports/pipeline-status.md`.
They retain historical labels; they are not a fresh completion verification.
In particular, the VixSTORY label `FULL + FALLBACK` is historical and must not be
interpreted as strict `FULL` under the current canonical protocol.

| Dataset | Current scope | Prepare / dedup | Transform corpus | Transform query | Retrieval | Rerank | Status | Missing |
|---|---|---|---|---|---|---|---|---|
| ViHERMES | 1,000 queries / 998 documents | ✅ Passed, dedup prefers unique documents and keeps the full corpus | ✅ 998/998 documents | ✅ Shared reformulation v2 | ✅ 31/31 retrieval; primary 4 dense + BM25, candidate 100 | ✅ 3 winner methods and the primary all-model run, Cohere Pro top 50 | **FULL** | No primary or selected-winner stage is missing |
| VixSTORY | 4,624 queries / 6,796 documents | ◐ A sample of 1,000 exists | ◐ 1,045 documents; the rest use raw fallback | ✅ For 4,624 queries | ◐ Mixed/fallback | ✅ On the fallback run | **FULL + FALLBACK, wrong scope** | Transform the whole corpus without fallback, then rerun the 1,000-query scope |

## ViHERMES q1000 evidence

- Prepare manifest: `eval/outputs/docker/vihermes/full-reformulated/dataset/manifest.json`
- Corpus transform: `eval/outputs/docker/vihermes/full-transformed-q1000/transform/manifest.json`
- Shared reformulation v2: `eval/outputs/docker/vihermes/full-transformed-q1000/reformulations/query_reformulations.json`
- 31-method selection manifest: `eval/outputs/docker/vihermes/full-transformed-q1000/retrieval-metric-winners.json`
- Primary retrieval: `eval/outputs/docker/vihermes/full-transformed-q1000/runs/all-models-multi-bm25-hybrid-reformulated/metrics.json`
- Primary rerank: `eval/outputs/docker/vihermes/full-transformed-q1000/runs/all-models-multi-bm25-hybrid-reformulated/rerank/rerank-v4.0-pro-top50/metrics.json`
- Paired bootstrap: `eval/outputs/docker/vihermes/full-transformed-q1000/runs/all-models-multi-bm25-hybrid-reformulated/rerank/rerank-v4.0-pro-top50/comparison.json`
- Verified benchmark status: `eval/outputs/docker/vihermes/full-transformed-q1000/benchmark.status.json`

## VixSTORY adapter and transformation rules

`eval/scripts/run_vixstory_full_retrieval.sh` supports reformulated
transformed/raw-fallback retrieval subsets; rerank is separate. It is an archived
adapter, not part of the active execution checklist.

For both paired QA/corpus datasets, transform only the prepared corpus and use
native `context_id` as the evaluation parent ID, never `doc_key`. Do not pass QA,
answers, reasoning or qrels to the transformation LLM. Preserve source-backed
extraction/anchors, exact provenance and declared fallback coverage. These rules
remain applicable if an archived dataset is explicitly reactivated.

## Historical material

The September transformation audit
and implementation review
cover the former 12-dataset scope. Their original counts, checksums and findings
remain historical evidence; they do not expand the current run list.
The historical solution report
also includes these datasets and is a snapshot, not an execution plan.

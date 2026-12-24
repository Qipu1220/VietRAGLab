> Historical v2 snapshot (251 rows), superseded by the [complete v3 matrix](../../README.md). Do not execute this shortlist as the current campaign.

# Retrieval campaign: paper controls, isolated improvements, combinations

Prepared on 2026-10-10. Status: **PLANNED**; production experiments have not run.
All three plans exclude reranking, as requested. They are retrieval ablations,
not the canonical Full Solution or its 31-method selected-rerank benchmark.

Executable config: [research-campaign.json](../../../../configs/research-campaign.v2.json).
[Complete method inventory](methods.csv): 251 dataset/method rows, with query
mode, models, representations, weights, target datasets and selection rationale.
The campaign is initialized at
`eval/outputs/campaigns/retrieval-ablation-2026-10-10-v2/` with PLANNED rows.

Track execution in [CHECKLIST.md](CHECKLIST.md): one checkbox for each of the
251 dataset/method pairs, grouped by plan and Table 10/11 dataset scope.
Check items only after validating the corresponding attempt's evidence.

## Scope and control

Use the ten datasets in [dataset-scope.md](../../../../../docs/dataset-scope.md), keeping
Table 10/11 order. UIT-ViQuAD uses the existing UIT-ViQuAD2 source/profile.
Do not discover scope from folders or include ViHERMES/VixSTORY.

Freeze one dataset/corpus/qrels identity for **all three plans per dataset**.
Default new research scope is the complete corpus and full valid query set.
Declare any intentionally chosen sample before execution. A retained q1000
artifact does not establish full query scope. Record counts, qids, native parent
IDs, original texts, qrels and both identity hashes; historical counts are not
filled in as new campaign measurements.

On the project's frozen scope, Plan 1 runs **local controls using paper methods**.
Exact reproduction of published scores additionally requires authentic sample
IDs/qrels, lexical preprocessing, encoder contracts and index behavior. If a
separate paper sample is required, use a separate campaign; do not silently
shrink the project corpus or compare different candidate corpora as equivalent.

The fixed control for Plans 2/3 is `p1-e5-bm25`: E5, raw documents, original
queries, dense/BM25 0.7/0.3. E5 is chosen in advance as the open local backbone,
not by new test-set scores. Other Plan 1 encoders test how representative it is.

| Parameter | Fixed value |
|---|---|
| Candidate depth | 100 parents |
| Main quality metrics | P@1, R@10, MRR@10, nDCG@10, R@20 |
| Additional stored cutoffs | 50 and 100, plus other metric families at 1/10/20/50/100 |
| BM25 corpus in every plan | Frozen raw parent documents |
| BM25 | k1=1.5, b=0.75 |
| Alpha fusion | Dense 0.7, BM25/TF-IDF 0.3 |
| RRF | Constant 60; component depth 100, to reconcile with upstream |
| Single dense branch | E5, weight 1.0 |
| Multi-model branches | E5/OpenAI/AITeamVN/Jina, weight 0.25 each |
| Combined representations | Extraction/anchors 0.5/0.5 |
| Reranker/top-k | None/not applicable |
| Initial local search backend | Exact NumPy for every method |
| Sampling/timing order seed | 42 |
| Missing transformed records | Preserve parents/qrels; -inf dense scores; no raw fallback; report coverage |

No test-set fusion tuning. Separate original/reformulated report groups;
cross-group contrasts must explicitly identify Q as the intervention on the
same original qids. Compare within a dataset; do not average incompatible qrels.

## Plan 1: representative controls plus published winners

**Recommendation:** use both representative controls and the published winners
already used in the uploaded comparison. Winners alone omit lexical/dense
controls. The full main paper sweep is 74 × 10 = 740 runs, excluding its
supplementary full-corpus/alpha studies. This plan is **90 core + 11 targeted
winner runs = 101**. All use raw corpus, original queries and no rerank.

| Method ID | Encoder | Lexical/fusion | Datasets | Runs |
|---|---|---|---|---:|
| `p1-bm25` | None | BM25 only | All 10 | 10 |
| `p1-e5-dense` | multilingual-e5-large | None | All 10 | 10 |
| `p1-e5-bm25` | multilingual-e5-large | BM25/alpha | All 10 | 10 |
| `p1-openai-dense` | text-embedding-3-large | None | All 10 | 10 |
| `p1-openai-bm25` | text-embedding-3-large | BM25/alpha | All 10 | 10 |
| `p1-aiteamvn-dense` | Vietnamese_Embedding_v2 | None | All 10 | 10 |
| `p1-aiteamvn-bm25` | Vietnamese_Embedding_v2 | BM25/alpha | All 10 | 10 |
| `p1-jina-dense` | jina-embeddings-v3 | None | All 10 | 10 |
| `p1-jina-bm25` | jina-embeddings-v3 | BM25/alpha | All 10 | 10 |

| Additional method ID | Encoder | Lexical/fusion | Dataset(s) | Published selection reason | Runs |
|---|---|---|---|---|---:|
| `p1-e5-tfidf-alpha` | E5 | TF-IDF/alpha | EduCoQA | R@10 winner | 1 |
| `p1-jina-tfidf-alpha` | Jina | TF-IDF/alpha | CSConDa, ZaloLegalQA | R@10 winner/tie | 2 |
| `p1-bge-m3-bm25-alpha` | BAAI/bge-m3 | BM25/alpha | ALQAC, ViRe4MRC | P@1/MRR/nDCG or R@20 winner | 2 |
| `p1-embeddinggemma-bm25-alpha` | google/EmbeddingGemma-300m | BM25/alpha | ALQAC, ViMedAQA | R@10/R@20 winner | 2 |
| `p1-embeddinggemma-tfidf-alpha` | EmbeddingGemma | TF-IDF/alpha | ViMedAQA | R@20 tie | 1 |
| `p1-snowflake-bm25-alpha` | Snowflake/snowflake-arctic-embed-l-v2.0 | BM25/alpha | VlogQA | R@10 winner | 1 |
| `p1-jina-bm25-rrf` | Jina | BM25/RRF | VlogQA | P@1/R@20 winner | 1 |
| `p1-aiteamvn-bm25-rrf` | AITeamVN | BM25/RRF | ViRe4MRC | P@1 tie | 1 |

The selection covers the source of every comparison maximum for the nine
overlapping datasets. Selection is fixed from the
archived v2 results,
not new test outcomes. See the comparison audit.
TF-IDF-only, SPLADE, ColBERT and other backbones are outside this scoped matrix.
Setting `paper_champions=false` gives the smaller 90-run representative Plan 1;
that does not cover the whole comparison's paper envelope.

Local TF-IDF/RRF search adapters are implemented. TF-IDF uses term frequency,
smoothed IDF and cosine normalization; lexical tokenization uses the existing
lowercase Unicode regex. BGE-M3/EmbeddingGemma/Snowflake need audited custom
query/document contracts and prepared caches. The runner does not download them.
Exact paper parity requires checking tokenization, RRF depth and model input
policies against the original implementation.

## Plan 2: one improvement at a time

Q = query reformulation; E = grounded extraction; A = grounded anchor retrieval;
M = four-model dense fusion. BM25 is the fixed paper component. E/A replace raw
dense retrieval; raw vectors are not silently added to those representations.

| Method ID | Improvement | Query | Dense representation | Dense models | BM25 weight | Runs |
|---|---|---|---|---|---:|---:|
| `p2-q` | Q only | Reformulated | Raw | E5 | 0.3 | 10 |
| `p2-e` | E only | Original | Extraction | E5 | 0.3 | 10 |
| `p2-a` | A only | Original | Anchors | E5 | 0.3 | 10 |
| `p2-m` | M only | Original | Raw | All four | 0.3 | 10 |

Compare each with `p1-e5-bm25` on the same dataset. **Total: 40 runs.**
A-only searches anchor records only; its grounding pipeline still depends on
extraction. Include that dependency in offline preparation cost, rather than
claiming anchors are generated independently of extraction.

## Plan 3: all combinations of the four improvements

Six pairs, four triples, one four-factor setting: **11 methods per dataset,
110 runs**. Every row keeps dense/BM25 0.7/0.3 and excludes reranking.

| Method ID | Factors | Query | Dense representation(s) | Dense models | Runs |
|---|---|---|---|---|---:|
| `p3-q-e` | Q + E | Reformulated | Extraction | E5 | 10 |
| `p3-q-a` | Q + A | Reformulated | Anchors | E5 | 10 |
| `p3-q-m` | Q + M | Reformulated | Raw | All four | 10 |
| `p3-e-a` | E + A | Original | Extraction + anchors | E5 | 10 |
| `p3-e-m` | E + M | Original | Extraction | All four | 10 |
| `p3-a-m` | A + M | Original | Anchors | All four | 10 |
| `p3-q-e-a` | Q + E + A | Reformulated | Extraction + anchors | E5 | 10 |
| `p3-q-e-m` | Q + E + M | Reformulated | Extraction | All four | 10 |
| `p3-q-a-m` | Q + A + M | Reformulated | Anchors | All four | 10 |
| `p3-e-a-m` | E + A + M | Original | Extraction + anchors | All four | 10 |
| `p3-q-e-a-m` | Q + E + A + M | Reformulated | Extraction + anchors | All four | 10 |

The last row is primary transformed retrieval **before rerank**, classified
RETRIEVAL_ONLY. With the baseline and four single-factor runs, this enumerates
all 16 settings of four declared factors. It does not claim all 15 dense-model
subsets or canonical 31-method winner selection.

## Counts by dataset

| Dataset | Plan 1 | Plan 2 | Plan 3 | Total |
|---|---:|---:|---:|---:|
| CSConDa | 10 | 4 | 11 | 25 |
| EduCoQA | 10 | 4 | 11 | 25 |
| VlogQA | 11 | 4 | 11 | 26 |
| ViRe4MRC | 11 | 4 | 11 | 26 |
| ViRHE4QA | 9 | 4 | 11 | 24 |
| ALQAC | 11 | 4 | 11 | 26 |
| ZaloLegalQA | 10 | 4 | 11 | 25 |
| ViNewsQA | 9 | 4 | 11 | 24 |
| ViMedAQA | 11 | 4 | 11 | 26 |
| UIT-ViQuAD | 9 | 4 | 11 | 24 |
| **Total** | **101** | **40** | **110** | **251** |

Three timing repeats create 3N request samples per method, not three quality
method rows; warmup requests are excluded. Asset preparation is paid once and
shared, not repeated for each method or each search timing repeat.

## Quality, speed and elapsed time

| Measurement boundary | Included | Output |
|---|---|---|
| Cached-query search, implemented | Lexical query scoring, vector search, parent pooling, representation/model fusion, top-100 | Per-query samples; mean/p50/p95/p99 ms; sequential QPS; measured wall seconds |
| Offline preparation | Corpus transform, document encoding/indexing, persisted rewrites, query embedding preparation | Stage wall time; coverage; cache hits; usage; reused costs separately |
| Live request latency, separate planned lane | Original query → live Q if enabled → query encoding → search/fusion | Real end-to-end samples, component spans, network/retries, percentiles/QPS; cold start separately |

The built-in runner implements **cached-query search only**. Live latency stays
null/not measured. Its callback timing utility can support a future live adapter
with device synchronization; no live adapter or paid measurement runs here.
Offline stage timings must come from producer artifacts or explicitly measured
new preparation stages. Old bulk timings cannot provide per-query percentiles.

Cached search: 10 untimed warmups, 3 passes over all frozen queries, seeded
random query order, batch size 1, concurrency 1, fixed host and NumPy/BLAS thread
settings. Store hardware/software/thread environment and precision. Keep indexes
and query vectors in memory. No saved-score/result cache in timed callbacks.
Asset preflight may reuse objects and is not independent cold-start time.

Live measurement: predeclare a query subset and cost budget; warm up loaded
models, measure real requests on the same qids, record cold-start separately.
Disable inference/result cache only in that separate lane, preserving production
caches. Include API network/retries and declare provider/model/concurrency.
Do not add component p95 values to invent end-to-end p95. Quality Q rows reuse
one persisted rewrite; a fresh live rewrite needs a timing-only label and cannot
overwrite the quality artifact. Start with a small calibration cohort before
projecting paid measurement cost; do not refresh production rewrites just to time them.

## Execution order and gates

1. Freeze datasets, original qids, native parent IDs and qrels; record full/sample
   scope and hashes in explicit asset bindings.
2. Audit reusable transforms/indexes/caches; prepare only missing assets under
   a new root. Original and reformulated query caches are different inputs.
   Extra paper encoders need only raw indexes on their targeted datasets.
3. Reconcile tokenizer/model/TF-IDF/RRF contracts. Use a local paper-method
   control label until paper equivalence is established.
4. Execute Plan 1 core, then its targeted extensions. Validate E5+BM25 controls.
5. Execute individual improvements, then combinations. Reuse one rewrite file
   for every Q row; never create a rewrite per method/repeat.
6. Export summary CSV/JSON, including PLANNED/BLOCKED/FAILED/INVALID rows.
   Keep quality metrics and timing boundaries in separate columns.
7. Run the separately budgeted live lane; measure offline stages independently.
   Use paired bootstrap over original qids for predeclared contrasts (10,000
   samples, seed 42). Check interactions against component rows, not just the best cell.

Known preparation gaps to recheck: raw indexes are incomplete for some datasets;
original-query caches need validation/preparation; extra winner encoders lack
retained runs; UIT-ViQuAD lacks a retained transformed retrieval source. Missing
inputs block that exact method, without substituting a reformulated baseline,
model subset or raw fallback. Missing timing remains unmeasured, not zero.

## Output organization and operation

```text
eval/plans/retrieval-ablation-2026-10-10/   # reviewed plan + checklist + exact CSV
eval/configs/research-campaign.v2.json       # matrix/timing configuration
eval/configs/research-assets.local.json   # explicit verified bindings
eval/outputs/campaigns/<campaign-id>/
  campaign.json                          # immutable matrix/configuration hash
  inputs.json                            # bindings frozen on first execution
  implementation.json                    # source hashes and measurement environment
  matrix.csv
  campaign.status.json
  process.json                           # PID/host, stage, progress and resume argv
  execution.log.jsonl                     # append-only process/method transitions
  .writer.lock                           # kernel lock; remains after process exit
  summary.csv / summary.json             # includes missing/blocked methods
  datasets/<dataset>/<paper|individual|combinations>/<method-id>/
    attempt-0001/
      artifact.json.gz / metrics.json / ranks.json
      timing.json / latency.jsonl / usage.json
      artifacts.sha256.json / execution.status.json
      checkpoint.sqlite                  # durable query/repeat results and timings
```

Historical roots remain intact. Campaign summaries are separate from the old
best-pipeline envelope. Changed configuration/scope/asset bindings require a
new campaign ID. Source-code and measurement-environment changes also require
a new ID once execution begins. Attempts with query checkpoints resume in place;
failures without a checkpoint receive a new numbered attempt. Transition history
is retained in `execution.log.jsonl`. Successful attempts are reused only after artifact hashes,
configuration, provenance, metrics and current input hashes validate. Invalid
successes are preserved and rejected, not automatically rerun. A kernel writer
lock prevents concurrent campaign writers and releases automatically after a
kill. Keep the lock file. Query commits survive errors/SIGKILL; rerun the same
command to continue the missing samples after validating the frozen assets.
See [RUNBOOK resume procedure](../../../../../RUNBOOK.md#31-three-plan-research-campaign-query-level-restart)
for progress files, signal handling and timing boundaries. Restart repeats
untimed warmup; latency and active-search QPS exclude checkpoint IO and downtime.

```bash
make campaign-plan
make campaign-summary
make campaign-status
# Bind verified assets following research-assets.example.json, then:
make campaign-run CAMPAIGN_ASSETS=/path/to/verified-assets.json \
  CAMPAIGN_DATASET=EduCoQA CAMPAIGN_METHOD=p1-e5-bm25
```

Override `CAMPAIGN_PYTHON` if needed; default `.venv/bin/python`. Equivalent
entry point: `PYTHONPATH=src python -m vietraglab.evaluation.experiment_campaign`.
[Asset example](../../../../configs/research-assets.example.json) contains placeholders,
not production bindings. Bind all intended dataset/model/query paths up front,
including the paths of assets prepared later; changing bindings after execution
starts requires a new campaign ID. The executor stops at the first missing/invalid method
input, writes BLOCKED, returns exit 2 and leaves later rows PLANNED. Paid asset
preparation is outside this executor; plan/summary commands imply no inference.

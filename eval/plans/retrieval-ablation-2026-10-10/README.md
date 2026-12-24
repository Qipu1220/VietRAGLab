# Retrieval campaign: complete model/representation cross-product

Revised on 2026-10-10 following the user's request for every independent branch
and every combined solution. Status: **PLANNED**; no production run is certified.
All three plans exclude reranking. Plan 1 methods are unchanged. Plans 2/3 replace
the earlier E5-only/four-factor shortlist with a complete declared cross-product.

Executable config: [research-campaign.json](../../configs/research-campaign.json).
[Execution inventory](methods.csv): **4,231 dataset/method rows**.
[Core coverage](coverage.csv): **4,220 unique core cells**, mapping every cell to
its owning plan/method. [CHECKLIST.md](CHECKLIST.md) has one checkbox per execution
row. All are pending. The new campaign ID is `retrieval-ablation-2026-10-10-v3`.
The [v2 plan/checklist](archive/v2/README.md) and its 251-row output manifest are
preserved; do not mutate or resume that matrix as though it were v3.

## Scope, axes and fixed protocol

Use only the ten datasets in [dataset-scope.md](../../../docs/dataset-scope.md).
Table 10: CSConDa, EduCoQA, VlogQA, ViRe4MRC. Table 11: ViRHE4QA, ALQAC,
ZaloLegalQA, ViNewsQA, ViMedAQA, UIT-ViQuAD (local source/profile UIT-ViQuAD2).
Freeze the full valid query set, complete corpus, qrels, native parent IDs and
hashes once per dataset. Any sample needs an explicit scope declaration before
execution. Historical q1000 files do not establish complete query scope.

| Axis | All values | Count |
|---|---|---:|
| Dense model subsets | Every non-empty subset of E5, OpenAI, AITeamVN, Jina | 15 |
| Dense representation subsets | Every non-empty subset of raw, extraction, anchors | 7 |
| Query mode | Original; reformulated | 2 |
| Retrieval lane | Dense only; dense + BM25 | 2 |
| Lexical-only reference | BM25 original; BM25 reformulated, shared across dense axes | 2 |

**Per dataset: 15 × 7 × 2 × 2 + 2 = 422 core cells.** A BM25-only run has no
model/representation fusion; duplicating it for each dense branch would repeat
the same experiment. The nine Plan 1 core controls own nine of these cells.
Each cell applies its selected representation subset to every selected model.
Eight are the raw/original single-model dense/hybrid references needed by Plan 2.
The targeted Plan 1 winner variants add 11 executions across the ten datasets.
TF-IDF and RRF remain Plan 1 controls; they are not additional Plan 2/3 axes.

| Parameter | Fixed value |
|---|---|
| Candidate depth | 100 frozen parent documents |
| Main metrics | P@1, R@10, MRR@10, nDCG@10, R@20 |
| Additional cutoffs | 50 and 100; metric families at 1/10/20/50/100 |
| Model weights | 1 / selected model count; independent vector spaces |
| Representation weights | 1 / selected representation count within each model |
| BM25 corpus | Frozen raw parent corpus in every row |
| BM25 parameters | k1=1.5, b=0.75 |
| Dense/BM25 alpha | 0.7 / 0.3; dense-only uses 1 / 0 |
| Query reformulation | One persisted artifact per dataset, reused by all Q rows |
| Dense and lexical query text | Same original/reformulated text for each row |
| Reranker | None |
| Search backend | Exact NumPy; no NumPy/Qdrant protocol mixing |
| Seed | 42 |
| Missing transformed records | Preserve frozen parents/qrels; -inf dense score; report coverage; no silent raw fallback |

Representation fusion happens after parent max-pooling, then model fusion, then
lexical fusion. Each combined channel uses the existing per-query finite-score
normalization. Vectors from different models are never concatenated. Raw is an
explicit channel in raw+transformed cells; it is not a rescue for missing E/A.
E/A must match transformation/source/serialization metadata. Raw has its own
serialization and transform fingerprint, while sharing the same frozen corpus
and model embedding contract. E+A uses 0.5/0.5; raw+E+A uses 1/3 each.

Compare each encoder against its own matched control rather than replacing it
with E5. No test-set model selection or fusion-weight tuning. Keep query modes,
raw-only, transformed-only and raw-plus-transformed in separate report groups;
label planned contrasts explicitly. Do not average incompatible dataset qrels.

Plan 1 runs local paper-method controls on the same frozen project scope. Exact
published-score reproduction additionally needs paper sample IDs/qrels,
preprocessing and encoder contracts. Use a separate campaign for a different
paper scope; a matching method name is not evidence of paper-protocol parity.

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

## Plan 2: independent model and representation branches

One dense model and one representation per cell, evaluated under both query
modes and both lexical lanes. Query reformulation is a paired condition in this
plan; it does not introduce model or representation fusion. Each encoder gets
raw, extraction and anchors rather than using E5 as everyone's backbone.

| Encoder | Representations | Query modes | Lanes | Complete cells/dataset | Owned by Plan 1 | New Plan 2 cells/dataset |
|---|---|---|---|---:|---:|---:|
| E5 | raw; extraction; anchors | original; reformulated | dense; dense+BM25 | 12 | 2 | 10 |
| OpenAI | raw; extraction; anchors | original; reformulated | dense; dense+BM25 | 12 | 2 | 10 |
| AITeamVN | raw; extraction; anchors | original; reformulated | dense; dense+BM25 | 12 | 2 | 10 |
| Jina | raw; extraction; anchors | original; reformulated | dense; dense+BM25 | 12 | 2 | 10 |
| Shared BM25-only control | frozen raw lexical corpus | reformulated | BM25 | 1 | 0 | 1 |
| **Total** | | | | **49** | **8** | **41** |

The 48 dense cells are all covered. Their eight raw/original cells map to
`p1-<model>-dense` and `p1-<model>-bm25`, and are not measured twice. Original
BM25-only separately maps to `p1-bm25`. Plan 2 owns **41 × 10 = 410 new runs**.
The checklist and coverage CSV distinguish ownership from coverage.

IDs: `p2-<model>-<representation>-<query-mode>-<dense|bm25>` and the shared
`p2-bm25-reformulated`. Examples for every dataset:

| Example ID | Meaning |
|---|---|
| `p2-openai-extraction-original-dense` | OpenAI extraction, original query, dense only |
| `p2-aiteamvn-anchors-original-bm25` | AITeamVN anchors, original query, BM25 hybrid |
| `p2-jina-raw-reformulated-bm25` | Jina raw, reformulated query, BM25 hybrid |
| `p2-e5-extraction-reformulated-bm25` | E5 extraction, reformulated query, BM25 hybrid |

A-only retrieval indexes/searches anchors only. Anchor generation still depends
on grounded extraction; record that dependency in offline producer cost.

## Plan 3: all combined solutions

A cell belongs here when it has **at least two dense models or at least two
representations**. Every combination has both query modes and both retrieval
lanes. Multi-model raw/extraction/anchors-only solutions are included, as are
single-model solutions using multiple representations.

| Dense-model subset size | Subsets | Representation subsets | Query × lane | Cells/dataset |
|---|---:|---:|---:|---:|
| One model, combined representations | 4 | 4 | 2 × 2 | 64 |
| Two models | 6 | 7 | 2 × 2 | 168 |
| Three models | 4 | 7 | 2 × 2 | 112 |
| Four models | 1 | 7 | 2 × 2 | 28 |
| **Total** | | | | **372** |

All 15 model subsets (canonical order):

- Singles: E5; OpenAI; AITeamVN; Jina.
- Pairs: E5+OpenAI; E5+AITeamVN; E5+Jina; OpenAI+AITeamVN; OpenAI+Jina; AITeamVN+Jina.
- Triples: E5+OpenAI+AITeamVN; E5+OpenAI+Jina; E5+AITeamVN+Jina; OpenAI+AITeamVN+Jina.
- All four: E5+OpenAI+AITeamVN+Jina.

| Representation subset | Weights | Eligible model subsets in Plan 3 | Cells/dataset |
|---|---|---:|---:|
| raw | 1 | 11 multi-model subsets | 44 |
| extraction | 1 | 11 multi-model subsets | 44 |
| anchors | 1 | 11 multi-model subsets | 44 |
| raw + extraction | 0.5 / 0.5 | All 15 | 60 |
| raw + anchors | 0.5 / 0.5 | All 15 | 60 |
| extraction + anchors | 0.5 / 0.5 | All 15 | 60 |
| raw + extraction + anchors | 1/3 / 1/3 / 1/3 | All 15 | 60 |
| **Total** | | | **372** |

**Total: 372 × 10 = 3,720 runs.** IDs name every axis, e.g.:

| Example ID | Meaning |
|---|---|
| `p3-e5-openai-raw-original-bm25` | Two models; raw; original query; BM25 |
| `p3-aiteamvn-jina-anchors-reformulated-dense` | Two models; anchors; reformulated query; dense only |
| `p3-openai-raw-extraction-original-bm25` | One model; raw+extraction; original query; BM25 |
| `p3-e5-openai-aiteamvn-jina-extraction-anchors-reformulated-bm25` | Four models; E+A; reformulated; BM25: canonical primary retrieval before rerank |
| `p3-e5-openai-aiteamvn-jina-raw-extraction-anchors-reformulated-bm25` | Four models; raw+E+A; reformulated; BM25: explicit raw-added solution |

The two last solutions are separate cells/report groups; the raw-added solution
has equal thirds per representation, and the E+A primary has equal halves.
Both lack rerank and must not be called strict FULL. This grid covers the 31
retrieval-method benchmark at every fixed query/representation setting via shared
BM25 references, but it does not implement selected-winner reranking or selection
manifests. The user's no-rerank scope remains in effect.

## Counts by dataset

| Dataset | Plan 1 | Plan 2 new | Plan 3 | Total |
|---|---:|---:|---:|---:|
| CSConDa | 10 | 41 | 372 | 423 |
| EduCoQA | 10 | 41 | 372 | 423 |
| VlogQA | 11 | 41 | 372 | 424 |
| ViRe4MRC | 11 | 41 | 372 | 424 |
| ViRHE4QA | 9 | 41 | 372 | 422 |
| ALQAC | 11 | 41 | 372 | 424 |
| ZaloLegalQA | 10 | 41 | 372 | 423 |
| ViNewsQA | 9 | 41 | 372 | 422 |
| ViMedAQA | 11 | 41 | 372 | 424 |
| UIT-ViQuAD | 9 | 41 | 372 | 422 |
| **Total** | **101** | **410** | **3,720** | **4,231** |

With `paper_champions=false`, Plan 1 becomes 90; the complete core grid still
has 4,220 rows. No case in Plans 2/3 is dropped. Three timing repeats create
three query samples per frozen qid, not three experiment rows.

## Metrics, speed, timing and matched contrasts

See [performance audit and proposed protocol](PERFORMANCE_PROTOCOL.md) for
current gaps, primary-paper references and controls required before claiming
comprehensive efficiency. It does not change frozen configurations.

The default lane measures **cached-query search only**: lexical scoring,
vector search, parent aggregation, representation/model fusion and top-k.
Each method retains artifact/rankings, metrics, query samples, mean/p50/p95/p99
latency, sequential active-search QPS, timing and provenance. Protocol: three
passes, ten untimed warmups, seeded query order, batch/concurrency one, fixed
host/thread settings and vector dtypes. Cached callbacks search each uncommitted
query; they do not substitute saved result scores for timed retrieval.

Separate boundaries:

| Lane | Output and boundary |
|---|---|
| Cached-query search (implemented) | Per-query latency and active-search QPS; excludes encoding, live Q, asset loading, checkpoint/progress IO, result writing and downtime |
| Cached-score fusion (implemented, separate profile) | Reuses exhaustive branch scores; reports `quality_fusion_*`, excluding score preparation; not retrieval latency |
| Offline preparation | Read producer-stage timings, usage, coverage, cache hits and embedding costs; prepare each verified asset once |
| Live request latency (planned separately) | Actual Q if enabled + query encoding + search/fusion, with network/retries and component spans; no live adapter or production measurement in this task |

Resume repeats untimed warmup when measurements remain. `resumed_sample_count`
and `wall_time_boundary` identify reused samples and the QPS denominator. Active
search time is not end-to-end process wall time. Live inference latency remains
null, not zero. Do not add stage p95 values to invent end-to-end p95, or refresh
quality rewrites merely to time Q.

The separate [paper-q1000 quality profile](../../configs/research-campaign.paper-q1000-quality.json)
uses this same matrix on frozen paired samples: at most 1,000 pairs, seed 42,
prefer unique normalized contexts, then deduplicate the sampled corpus. Its
sample identities and v4 campaign are separate from this v3 full-scope checklist.
See the sampling/cache/Qdrant audit
for verified counts, available assets, caveats and initial control evidence.
Quality sweeps cache four models × three representations × two query modes
(24 dense branches per dataset), plus lexical branches. Search-timing sweeps
still execute each method's search operations; cached scores never replace them.

Predeclare within-dataset contrasts with matching frozen qids/corpus/qrels:

- Q: original vs reformulated, fixing model subset, representations and lexical lane.
- E/A: each single representation vs raw, fixing encoder, query mode and lane.
- BM25: dense-only vs dense+BM25 for each fixed solution.
- Model fusion: each subset against its constituent models at matched representations/query/lane.
- Representation fusion: each subset against its component representations at matched models/query/lane.
- Raw addition: E+A vs raw+E+A; also E vs raw+E and A vs raw+A, with declared weights.

Use paired bootstrap over original qids for prespecified contrasts (10,000
samples, seed 42), accounting for multiple comparisons in the research analysis.
The campaign runner currently saves retrieval metrics; bootstrap contrast reports
are a downstream analysis step, not implied by retrieval SUCCEEDED.

## Execution order and required assets

1. Freeze ten full datasets and bind exact identities, scope, qids and parent IDs.
2. Audit existing paid artifacts before preparation; reuse valid transforms/caches.
3. Prepare 4 models × 3 representation indexes = **12 core indexes per dataset**.
   Keep all model spaces independent. E/A share grounded transformations; raw
   indexes may have a different serialization version but the same frozen source.
4. Bind 4 models × 2 query modes = **8 core query-vector caches per dataset** and
   one shared reformulation artifact. Queries are independent of representation
   only when each model's query embedding contract is exactly compatible across arms.
5. Prepare the targeted Plan 1 encoders/raw assets and audit paper tokenization,
   TF-IDF/RRF and embedding contracts. Missing assets block the exact method.
6. Execute Plan 1, then independent branches, then all combined solutions. All
   combinations can reuse loaded assets, but retrieve/timestamp their own queries.
   The runner processes dataset blocks within each plan and releases prior
   dataset assets, retaining only the active corpus's indexes/caches.
7. Validate per-method artifacts/hashes/status, inspect matrix summary and check
   off only verified results. Compare within compatible report groups.
8. Measure producer costs/live requests and bootstrap contrasts in their declared
   separate lanes; do not convert cached search into an inference latency claim.

Known gaps to recheck: missing raw/original caches, extra paper encoders and
UIT-ViQuAD transformed assets. The larger matrix increases cached searches, not
LLM transformation or embedding assets per combination. The executor never
creates paid assets, downloads models or refreshes reformulations.

## Output organization, generation and resume

The user-requested sampled job is now launched separately; see
[background run and monitoring](BACKGROUND_RUN.md). V5 preparation/quality/search
progress is distinct from the preserved v3 checklist and v4 control artifacts.

```text
eval/plans/retrieval-ablation-2026-10-10/
  README.md / CHECKLIST.md / methods.csv / coverage.csv
  archive/v2/                            # preserved 251-item reviewed matrix
eval/configs/research-campaign.json       # v3 config
eval/configs/research-assets.local.json   # explicit verified bindings
eval/outputs/campaigns/retrieval-ablation-2026-10-10-v3/
  campaign.json / matrix.csv              # immutable planned matrix
  inputs.json / implementation.json       # freeze on first execution
  process.json / execution.log.jsonl / .writer.lock
  campaign.status.json / summary.csv / summary.json
  datasets/<dataset>/<paper|individual|combinations>/<method-id>/attempt-NNNN/
    checkpoint.sqlite
    artifact.json.gz / metrics.json / ranks.json
    timing.json / latency.jsonl / usage.json
    artifacts.sha256.json / execution.status.json
```

```bash
make campaign-inventory  # generate CSV/coverage/pending checklist from executable matrix
make campaign-plan      # initialize the v3 PLANNED manifest; no search or paid work
make campaign-status
make campaign-summary
# After explicit preflight and verified bindings:
make campaign-run CAMPAIGN_ASSETS=/path/to/verified-assets.json \
  CAMPAIGN_DATASET=CSConDa \
  CAMPAIGN_METHOD=p2-openai-extraction-original-bm25
```

The inventory generator refuses to overwrite a checklist with checked items or
recorded evidence. For changed specs use a new campaign ID and preserve reviewed
inventories. V2 outputs remain intact. A writer lock releases automatically on
kill; keep the lock file. Interrupted/failed methods with valid checkpoints
resume the same attempt; completed measurements can regenerate missing outputs
without searching. Changed inputs/code/environment are rejected. Successful
artifacts are validated and skipped. See [RUNBOOK](../../../RUNBOOK.md#31-three-plan-research-campaign-query-level-restart).

[Asset example](../../configs/research-assets.example.json) contains placeholders,
not production bindings. [Archived v2 config](../../configs/research-campaign.v2.json)
is historical; do not recreate it using the v3 generator. A method SUCCEEDED
certifies only its declared cached retrieval lane; strict Full Solution still
requires the canonical rerank and verification stages.

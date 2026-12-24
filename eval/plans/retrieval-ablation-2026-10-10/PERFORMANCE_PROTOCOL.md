# Retrieval efficiency: audit and proposed measurement protocol


Latest user decision, 2026-10-22: the large mean benchmark below is superseded.
The user authorized a bounded single-query alternative: one encoder input per
model (exactly one OpenAI request, zero retries), then one local actual search per
displayed method, adding existing Qwen means. These are rough n=1 component
estimates with no warmup and concurrent quality work; they do not satisfy the
strict online mean-latency boundary below. The main table marks them with * and
an explicit n=1 caveat. Source job: `single-query-latency-2026-10-22`; old batch
encoding logs were recovered separately as preparation amortization evidence.
Do not launch the old 18,282-request runner under this authorization.

Prepared mean-only alternative, 2026-10-22: the user requested average query time
for the three-plan table. The companion at
`eval/outputs/jobs/mean-online-latency-2026-10-22/latency.html` is pending approval;
no benchmark has started. V2 would measure encoder profiles once per model/query
mode/dataset and actual search separately per method, then compose an estimated
mean with the existing Qwen mean. This differs from direct post-rewrite online
measurement below and must never be labeled as directly measured end-to-end
latency. The direct-online canonical contract is unchanged. Automatic launch
review rejected query transfer/paid API scope; proposed lower-request scope is
18,282 OpenAI single-query requests including warmups, before retries.

Latest user clarification, 2026-10-11: **rewrite once and reuse its measured mean**
across reformulated methods, to avoid paying for repeated rewriting. This updates
the earlier requirement below to execute live rewrite for every timed method.
Follow the canonical [shared-reformulation timing contract](../../../docs/evaluation-pipeline.md#retrieval-timing-with-shared-reformulation).
Measure query encoding plus actual retrieval for each method, then add the shared
rewrite mean only for reformulated cases; report the sum as an **estimated mean**.
Do not synthesize end-to-end tail latency or workload throughput from that sum.
The active v6 producer batches up to 50 queries and does not persist rewrite
durations. Batch wall time/query is batch amortization, not single-request latency;
old cached outputs without durations remain timing-unknown. Instrumentation is
still pending; this documentation update does not change the running producer,
refresh paid artifacts, or make cached-score quality timing online latency.

User scope update, 2026-10-11: requested performance measurement is **online
retrieval only**: original query receipt → optional live reformulation → all
selected query encoders → search/parent pooling/fusion/top-k → final parent IDs.
Existing corpus indexes may be prepared/reused outside that timer. Excluding
index construction does not permit excluding per-request query inference.
Cache policy and branch scheduling must be stated. Mean/p50/p95/p99 latency and
successful workload QPS must come from actual online requests. The current v5
cached-query-search lane excludes live rewriting/encoding, so online measurement
is still pending. Offline preparation/resource/cost sections below are historical
proposals, not extra requested benchmark gates. The user prioritizes faithful
selected-paper and project-method execution; this clarification does not add
raw-chunk controls, new sample seeds or full-corpus runs to the authorized matrix.

Verified: 2026-10-10. Scope: ten active datasets, paper-style paired samples,
three-plan matrix, retrieval only. Reranking and generation remain excluded.
This document records an audit and proposal; it does not alter frozen campaigns
or the canonical Full Solution protocol, or establish experiment completion.

Later 2026-10-10 update: the separate v5 [background job](BACKGROUND_RUN.md)
now prepares sampled assets and specifies five passes/50 warmups for actual
search. This resolves configuration/launch, not missing online/resource evidence.
The subsequent scientific validity audit
adds selection/statistical issues, timing-order/IO controls and transformation
contract findings. Historical v4 measurements below remain unchanged.

## Readiness

Ranking metrics and actual cached-query search timing are implemented. Current
v4 sampled results measure cached-score fusion instead of actual search.
Comprehensive efficiency experiments are not ready: sampled dense assets are
incomplete, and online component/resource/cost measurement and hardware controls
still need implementation and validation. Use separate measurement identities;
preserve v4 results and the pending full-corpus v3 checklist.

Evidence: [benchmark timing](../../../src/vietraglab/evaluation/benchmark_timing.py),
[campaign](../../../src/vietraglab/evaluation/experiment_campaign.py),
[metrics](../../../src/vietraglab/metrics.py),
sample/cache/Qdrant audit.
This audit inspected code/configuration/artifacts and did not rerun experiments.

## Current measurements

| Measurement | State and boundary |
|---|---|
| Quality | Summaries: Precision@1, Recall@10, MRR@10, nDCG@10, Recall@20. Artifacts: six families Precision/Recall/MRR/nDCG/MAP/HitRate at k=1/10/20/50/100 |
| Query timings | qid/repeat/seconds samples; mean/p50/p95/p99, query-time sum and measured active wall time |
| Actual search | `cached-query-search` executes vector products, lexical scoring, parent pooling, normalization/fusion/top-k. Encoding, live rewriting, loading and offline preparation excluded |
| Current v4 timings | `cached-score-fusion`: saved-score processing/fusion/top-k only; `search_latency_measured=false`; one pass/no warmup |
| QPS | Sequential active query iterations, concurrency=1/batch=1; checkpoint/progress IO, warmup and downtime excluded. Not serving capacity under load |
| Preparation timers | Asset preflight may reuse loaded assets; not cold-start time. Score-cache preparation is not index build time |
| Wall interval | Successful attempt status contains its wall duration; not all attempts, offline stages or the complete campaign |
| Provenance | Input/configuration/source hashes, seed, repeats/warmup, Python/NumPy/platform/thread environment and vector dtypes |
| Producer usage | Some transformation/reformulation stages record tokens, requests/retries/cache hits; campaign API calls=0 describes the offline executor, not total solution cost |
| Missing | Online rewrite/encoding/component spans, end-to-end retrieval latency, load throughput, RAM/VRAM, index/model footprint and standardized preparation time/cost aggregation |

CSConDa v4 BM25 records mean 2.271 ms, p95 2.604 ms and 439.20 quality-fusion
iterations/s. Lexical scoring is excluded; score-cache preparation took 10.020 s.
Dividing preparation time by query count or adding it to fusion timing does not
reconstruct a measured online request. The default actual-search lane uses three
passes/ten warmups, but these v4 controls use one pass/no warmup. Source:
`eval/outputs/campaigns/retrieval-ablation-paper-q1000-2026-10-10-v4-quality/datasets/CSConDa/paper/p1-bm25/attempt-0001/timing.json`.

## Primary-paper examples

| Source | What was measured |
|---|---|
| [ANN-Benchmarks, 2017, Table 1/Section 2.2](https://www.itu.dk/~maau/additional/sisap2017-preprint.pdf) | Query time, index build time, index size and nearest-neighbor accuracy; speed/size versus accuracy |
| [Billion-scale ANNS results, 2022, Section 3.1](https://proceedings.mlr.press/v176/simhadri22a/simhadri22a.pdf) | Wall-time QPS over a vector-query workload using available threads, plus nearest-neighbor recall; hardware/memory tracks are explicit |
| [LLM-aided informative query rewriting, EMNLP 2023, Appendix C.4/Table 7](https://aclanthology.org/2023.findings-emnlp.398.pdf) | Rewriting latency in milliseconds/query; excluding rewrite inference hides part of reformulated retrieval cost |
| [RAGCache, 2024, Section 7](https://arxiv.org/pdf/2404.12457) | Mean time-to-first-token, throughput constrained by a TTFT threshold, and cache hit rate under arrival workloads; generation TTFT is outside this retrieval-only scope |

Vector-neighbor recall against exact search is distinct from Recall@k against
relevance qrels. For Qdrant approximation report exact-reference ranking agreement
and downstream qrels metrics separately. There is no universal efficiency
boundary or directly comparable QPS across these studies.

## Proposed lanes and required metrics

These are proposed additions, not implemented instrumentation. Retain every
quality case in the existing matrix; do not silently replace it with a shortlist.

| Lane | Required outputs and cache boundary |
|---|---|
| Quality sweep | All methods on identical sampled inputs/qrels; score reuse allowed, shared frozen rewrites, per-query quality and paired comparisons |
| Resident-index search | Every method performs actual search; saved query vectors allowed, saved scores/rankings disabled. Mean/p50/p95/p99 ms/query, active-search QPS/time; propose five passes, 50 untimed warmups, seed 42, batch/concurrency 1 |
| Online retrieval | Raw query through optional rewrite, selected-model query encoding, search, pooling/fusion and final IDs; directly measured wall latency and component spans; cache hits and misses separate |
| Offline preparation | Grounded E/A generation, document encoding per model/arm, lexical/vector indexing and loading; seconds, documents/records per second, usage/cache/failures, storage and resource peaks |

Measure the end-to-end span from request receipt to final document IDs directly.
Record serial/parallel branch scheduling. Parallel component times do not sum to
wall latency; component p95 values do not sum to end-to-end p95. Synchronize GPU
work around timers where applicable; API queueing/network/retries belong in the
online boundary. Persist per-query/component samples, not only aggregate means.

Preserve quality reformulations. Actual rewrite inference belongs in a separate
profiling artifact recording qid/prompt/model/output hash/cache state/costs.
Its potentially different rewrites do not replace quality artifacts or certify
paired score/speed identity. Missing measurements remain null/pending, not zero.

Measure client idle/peak RSS and GPU allocated/reserved/peak memory where used;
record sampling interval. Measure Qdrant server resources separately. Use an
isolated process for method-specific resources: the current executor accumulates
model indexes within a dataset, so shared process peak is not one method's RAM.
Report index bytes, model weights and experimental score-cache bytes separately.
Record parents, extraction/anchor records, vectors, dimensions and dtype; avoid
double-counting physical files shared by representations/model combinations.

Preparation is charged once per reusable producer asset, not per combination.
Report offline cost per dataset/per 1,000 parents and online API cost per 1,000
queries, with measured tokens/calls/retries and dated pricing/model/mode sources.
Unknown historical construction time/cost stays unknown; cached reuse does not
make original preparation free. Do not rerun paid construction merely to fill
an absent historical timer. Energy is optional and requires measured telemetry.

## Gates before the comprehensive benchmark

1. Freeze matched sampled inputs/qrels/native IDs and shared reformulations.
   Exact published sample/lexical/model parity is still unverified; keep the
   existing local paper-control qualification explicit.
2. Populate required sampled raw/E/A indexes and both query modes at frozen
   bindings. First blocker: CSConDa E5 raw index; later vector/rewrite checks
   remain pending. An existing full-corpus Qdrant collection is insufficient.
3. Freeze actual CPU/GPU models, RAM/VRAM, device/precision, revisions, effective
   BLAS thread counts and branch scheduling. Current processor=`x86_64` and
   null thread environment variables do not establish controlled hardware usage.
4. Fix candidate_k=100, metric k values, seed 42 and declared method weights/
   BM25 parameters. NumPy stays exhaustive reference. Qdrant needs separate
   backend/prefetch/ef/exact/filter settings and checked candidate rankings.
5. Load/warm before warmed timers; declare seeded query/method ordering. Cold
   load time is separate. Identify timing sessions on resume; use clean final
   passes if host conditions changed. Repeats are not new independent queries.
6. Capacity claims require a controlled concurrency/arrival-rate sweep: successful
   completed QPS over wall time, p95/p99, queueing, failures/timeouts/retries at
   declared load. Current sequential active QPS does not measure this.
7. Persist online/resource/cost evidence and within-dataset paired comparisons.
   Report quality deltas, speedup, index-size ratios and quality/latency/cost
   trade-offs without averaging incompatible dataset protocols or test tuning.

Minimum credible efficiency report for the current improvements: five main
quality metrics; actual search latency/QPS; online retrieval with rewrite/encoding
spans when used; index size, RAM/VRAM; producer time and measured usage/cost.
Serving-capacity testing is needed for a capacity claim. Generation TTFT and
generation tokens/s remain outside this campaign.

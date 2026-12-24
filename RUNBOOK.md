# VietRAGLab operational runbook

Read `AGENTS.md` and `docs/evaluation-pipeline.md` first. This file explains how
to execute and resume work; it does not redefine the scientific protocol.

## Active dataset scope

Run only the 10 datasets in [dataset-scope.md](docs/dataset-scope.md), with the
Table 10/11 grouping and source/profile mapping recorded there. UIT-ViQuAD uses
`UIT-ViQuAD2` locally. Build batch lists from that manifest, not folder discovery
or legacy configs. [Archived datasets](docs/archive-datasets.md) are excluded
from new runs and resumes unless the user explicitly requests them.

## 1. Preflight record — required before a run

Record these values in the task/log before starting:

```text
dataset and source files:
full corpus or explicit sample:
prepared dataset/corpus hashes:
output root:
query mode and reformulation artifact:
dense presets and weights:
representations and weights:
BM25 alpha/k1/b:
candidate_k:
reranker/model/top_k:
bootstrap samples/seed:
long-input and fallback policy:
```

For the default Full Solution these are: full corpus; extraction + anchors;
E5/OpenAI/AITeamVN/Jina at 0.25 each; reformulated query; dense/BM25 0.7/0.3;
`candidate_k=100`; Cohere `rerank-v4.0-pro`, top 50; bootstrap 10,000, seed 42.

Inspect existing manifests/status first. Reuse only artifacts whose dataset,
corpus, source, serialization, embedding and query hashes match.

## 2. Full Solution execution order

There is no generic Make target that guarantees all stages for every dataset.
Dataset scripts/targets are adapters; inspect them against this list.

### 2.1 Freeze data

Use `prepare`. Paired QA/corpus datasets must pass the contexts file and preserve
native parent IDs. Transformation should read the prepared dataset.

Expected evidence:

```text
dataset.json.gz
manifest.json
execution.status.json = SUCCEEDED
```

### 2.2 Transform the corpus

Run `transform --arm extraction-anchors` with the production tokenizer/model.
Use a paid smoke output root first when a new profile/prompt is introduced, then
run the complete frozen corpus. Do not call a smoke/full-sample “full corpus”.

Expected evidence: transform manifest/artifact, checkpoint/failure registry,
source/provenance hashes, usage and successful status.

### 2.3 Build eight indexes

For every preset `e5 openai aiteamvn jina`, build both `extraction` and
`anchors` with `transform-index`. Confirm all eight manifests and matching source
and serialization contracts. Keep each embedding space independent.

### 2.4 Reformulate once

Run `reformulate-dataset` and store one shared artifact under the experiment
root. It must match qids, original queries, order, dataset/corpus hash, model and
prompt hash. `FORCE=1` does not refresh it; refresh only by explicit decision.

#### Query-only Qwen branch (user decision, 2026-10-11)

Current continuation is v11 under the user's2026-10-12 last-candidate decision.
Use `eval/scripts/runners/run_paper_campaign_qwen_v5_background.sh`;
root `eval/outputs/jobs/paper-q1000-qwen-query-v5-2026-10-12/`, source snapshot
`eval/outputs/implementations/qwen-query-v5-2026-10-12/`, readiness root
`eval/outputs/jobs/qwen-query-model-v5-2026-10-12/`. Readiness reuses the previous
eight-case evidence after verifying identical generator/model/decoding and
preserving source provenance; no new model requests were made for this migration.
Source-aligned formatting preserves original spellings
for equivalent 1–10 cardinals at recognized units and ordinals after `thứ`.
Compound written numbers are never repaired using only their last word.
Raw output and correction spans remain recorded. Literal numeric multisets
and known source value/unit/ordinal constraints must match. A newly expanded
unit context can bind only to a spare identical source literal (`1th` → `1 tháng`).
Qwen gets at most two correction attempts with explicit validation feedback;
after three total attempts, the last usable query is accepted with
`ACCEPTED_LAST_CANDIDATE` and recorded warnings. All attempts' time/tokens enter
the component sample. No GPT/raw-query substitution is introduced. A missing
usable query can still be a technical failure; quality disagreements no longer
block retrieval. `process.json` separates accepted-last from unresolved counts.
Preserve v7/v8/v9/v10 evidence; do not silently relabel caches. Offline bindings remain
unchanged, while the new query contract has separate caches and results.
Inspect `preflight.json` and `activation/process.json` in the new root before
producer startup, then `process.json`, `STATUS.md` and `pipeline.log`.
`process.json` separates attempted, accepted, accepted-last and failed query counts;
`preparation.jsonl` and `pipeline.log` record individual query events without
raw query text. Unresolved technical failures mean BLOCKED; accepted-last quality
warnings are not unresolved failures. CSConDa's944 validated samples and17 final
candidates were derived with source hashes/contracts under `policy-adoption/`.
The deferred acceptance times are composed estimates; source model request
times and tokens remain recorded. Resume uses the new immutable v5 identity.

The sampled three-plan campaign now uses Qwen3-4B-Instruct-2507 for shared query
reformulation while retaining GPT for offline extraction, anchors and factual
audit. `OPENAI_LLM_MODEL` must remain unchanged. See
[migration scope and paths](eval/plans/retrieval-ablation-2026-10-10/MODEL_MIGRATION.md).
The new branch has separate rewrite/vector paths and a new job/campaign identity;
valid offline assets and original-query caches are reused.

The current launcher validates the frozen source snapshot before execution.
Do not invoke the subclass with the unpatched root source loader. It uses the
successful candidate-recovery report; older blocked repair attempts are evidence,
not instructions to repeat paid work.
The activation gate requires an inactive old producer, successful recovery,
unchanged offline GPT model and successful pinned-model smoke. If recovery/setup
fails, inspect its report/log; do not resume the old GPT-query launcher instead.

The original v7 roots and v1 source snapshot remain historical evidence;
use the current v11 paths above for operations. The snapshot manifest records
all Python source hashes, including the numeric-formatting implementation.
Query checkpoints and measured component timings survive interruption. Quality
fusion timing remains separate from actual online retrieval measurement.

### 2.5 Retrieve the primary solution

Run the primary method with all twelve index paths (four models × raw,
extraction, anchors), four equal dense weights, representation weights 1/3 each,
`query-mode reformulated`, BM25 alpha 0.7, `candidate-k 100`, and the standard
cutoffs. Campaign method id:
`p3-e5-openai-aiteamvn-jina-raw-extraction-anchors-reformulated-bm25`.
The primary changed from E+A to R+E+A on 2026-11-26 (user decision, post-hoc);
see `docs/evaluation-pipeline.md` Stage 4.

Expected evidence:

```text
artifact.json.gz
metrics.json
ranks.json
timing.json
usage.json
execution.status.json = SUCCEEDED
```

Run single-model/subset/dense-only/original-query variants only as explicitly
named ablations. They never replace the primary solution artifact.

### 2.6 Rerank

Run Cohere `rerank-v4.0-pro` on the primary artifact with `top_k=50`, bootstrap
10,000 and seed 42. Resume the rerank itself when interrupted; do not rebuild a
valid retrieval artifact.

Expected evidence adds:

```text
rerank/<label>/artifact.json.gz
rerank/<label>/metrics.json
rerank/<label>/comparison.json
rerank/<label>/rank_changes.csv
rerank/<label>/timing.json
rerank/<label>/execution.status.json = SUCCEEDED
```

For an all-experimental-methods benchmark, do not rerank as each retrieval run
finishes. Wait for all 31 retrieval methods, validate that they share the same
dataset/corpus/query hashes and candidate depth, then select the union of methods
that are best or tied-best on at least one of:

```text
P@1
R@10
MRR@10
nDCG@10
R@20
```

Only that union is reranked for the selected-winner benchmark. Do not use
`R@50`, `R@100`, or any other metric for selection. Write a selection JSON
before reranking with the fixed metric list, best value and all ties per metric,
selected run directories and source-artifact hashes. The rerank count is
variable. If the primary all-model dense+BM25 method is not selected, rerank it
separately when strict Full Solution completion is required; do not include that
extra primary rerank in the selected-winner count.

### 2.7 Verify and report

Inspect artifact metadata, not only file presence. Confirm four dense branches,
two transformed representations, query mode, BM25 settings, candidate depth,
reranker source hash/top-k, query/corpus hashes and complete query counts. Report
the completion label from the canonical taxonomy.

For selected-winner benchmarks, also verify that selection happened only after
all 31 retrieval methods succeeded and that every selected rerank points to the
exact artifact hash recorded in the selection JSON.

Offline completion checks live in `vietraglab.evaluation.verification`. Use its
`full` command for the primary transformed solution; the legacy
`eval/scripts/validation/verify_eval.py` checks only raw-corpus baseline matrices.
The generic runner lives at `eval/scripts/runners/run_full_methods.sh`;
`run_educoqa_full_best_rerank.sh` remains a compatibility entry point.
See [tool registry](eval/scripts/README.md) for selection and resume behavior.

## 3. Resume policy

- Resume only the first missing/failed stage and everything downstream of it.
- Reuse validated transform/index/reformulation/embedding caches.
- Do not delete successful paid artifacts to “start clean”.
- `FORCE=1` permits writing an existing location; it does not prove the command
  resumes safely and must not hide changed configuration.
- If transformation has failed parents, repair/recover them before indexing; do
  not silently index only the successes as a full run.
- If Cohere returns 429/transient errors, keep the retrieval artifact and resume
  the rerank checkpoint with the same settings.
- A terminal/tmux session existing does not mean the job is running. Check
  execution status/log and the actual process/container.

### 3.1 Three-plan research campaign: query-level restart

The `campaign-run` executor checkpoints cached retrieval, without creating paid
assets. Under `eval/outputs/campaigns/<campaign-id>/`, inspect:

| Evidence | Purpose |
|---|---|
| `process.json` | PID/host, stage, current dataset/method/attempt, completed/total query-repeat samples, update time and `resume_argv` |
| `execution.log.jsonl` | Append-only start, failure, interruption, resume, reuse and completion events |
| `datasets/<dataset>/<plan>/<method>/attempt-NNNN/checkpoint.sqlite` | Durable measured samples, rankings/scores and frozen input/implementation identity |
| `summary.csv`, `campaign.status.json` | Matrix-wide results; regenerate with `campaign-summary` after a crash |
| `shared-score-cache/<key>/scores.npy`, `metadata.json` | Validated exhaustive branch scores for the optional quality lane; completed branches survive interruption |

Choose `cached-query-search` for actual search timing, or `cached-score-fusion`
for faster quality sweeps that reuse parent-score matrices. The latter reports
`quality_fusion_*` time, excluding score generation; it is not retrieval latency.
Search timing always executes vector products/lexical scoring even if a score
cache exists. Both lanes reuse validated embedding/index/reformulation assets.

The user-requested paper-style paired subset has a separate
[quality config](eval/configs/research-campaign.paper-q1000-quality.json) and
audit/run commands.
It uses at most 1,000 query–document pairs, seed 42 and a deduplicated sampled
corpus. Do not mix its results with full-corpus v3 results or check off the v3
checklist using v4 evidence. Missing sampled indexes/query caches block their
methods; an available full-corpus Qdrant collection does not remove that gate.

```bash
make campaign-status
make campaign-summary
# Resume with the same campaign, assets and filters used before interruption:
make campaign-run CAMPAIGN_ASSETS=/path/to/verified-assets.json \
  CAMPAIGN_DATASET=EduCoQA CAMPAIGN_METHOD=p1-e5-bm25
```

The saved `resume_argv` uses the frozen `inputs.json` and preserves the original
filters. Run it from `working_directory` with `PYTHONPATH=src`; it is an argument
array, not a shell command. Valid completed methods are skipped. An interrupted
or failed method with a checkpoint resumes the same attempt and only measures
uncommitted samples. Even a fully measured method can regenerate missing result
files without searching again. A missing asset blocks that method and keeps its
checkpoint available; restore the same verified bytes before resuming.

Each completed query/repeat is committed to SQLite with `synchronous=FULL`.
SIGKILL can lose the in-flight, uncommitted query; earlier commits survive. The
kernel releases the writer lock on process exit, including SIGKILL. The lock
file remains by design: **do not delete it**. `campaign-status` probes the actual
lock and labels a saved RUNNING process without a writer as INTERRUPTED; a saved
PID or stale timestamp alone is not a liveness check. Ctrl-C/SIGTERM produce an
INTERRUPTED status; process SUCCEEDED means the selected methods finished, while
campaign SUCCEEDED still requires the entire frozen matrix.

Resume revalidates configuration, source/environment and input hashes. Changed
inputs or implementation are rejected; use a new campaign ID for a changed
experiment. This mechanism does not extend to legacy runners. Transformation
already has SQLite task/cache checkpoints; reranking already has its own
`checkpoint.jsonl`. Resume those stages using their original commands/settings.

Warmup is repeated outside measurements after restart when samples remain.
Search latency excludes checkpoint/progress IO. Search throughput uses the sum
of active query-iteration durations, excluding interruption gaps and persistence
IO, as declared in `timing.json.wall_time_boundary`. It is not process wall-clock
throughput or live inference latency. Mixed resumed samples are explicitly
identified by `resumed_sample_count` and execution events.

## 4. Failure handoff format

When blocked or partial, report:

```text
completed stages and evidence paths:
first missing/failed stage:
exact error/blocker:
artifacts safe to reuse:
next command/action:
actual classification (PARTIAL/BLOCKED/...):
```

Do not switch from reformulated to original query, from four models to a subset,
from hybrid to dense-only, or from transformed to raw corpus merely to obtain a
successful exit. Such alternatives are separate ablations and require clear
labels.

## 5. Legacy Baseline Matrix

For the separate three-plan research ablation campaign, use
[`eval/plans/retrieval-ablation-2026-10-10/README.md`](eval/plans/retrieval-ablation-2026-10-10/README.md)
and `make campaign-plan`, `make campaign-run`, `make campaign-summary`.
This explicitly scoped retrieval-only path has an immutable matrix, per-attempt
artifacts and validated cached-query search timing. It does not prepare paid
assets, measure live inference latency, or certify Full Solution completion.
The current v3 matrix contains 4,231 dataset/method rows: unchanged Plan 1
controls, independent single-model/single-representation branches and all
model/representation combinations. It uses 15 model subsets, seven representation
subsets, two query modes and dense-only/dense+BM25 lanes, with shared BM25 controls.
`make campaign-inventory` generates its pending checklist and coverage CSV.
The 251-row v2 shortlist remains historical; never relabel its outputs as v3.

Use this only when the user explicitly requests raw-corpus baselines/ablations:

```bash
make pipeline FORMULA_MODE=reformulated RERANK_MODE=none
make pipeline FORMULA_MODE=reformulated RERANK_MODE=cohere
make pipeline FORMULA_MODE=reformulated RERANK_MODE=all
```

The matrix contains 7 retrieval outputs; one reranker backend adds 3 hybrid
reranks (10 total), and all three add 9 (16 total). `pipeline.status.json` must
list exactly the selected set. This path is not Full Solution.

## 6. Existing adapters and known coverage

Audit scripts before use because they intentionally cover different subsets:

| Adapter/output | Coverage |
|---|---|
| `runners/run_full_methods.sh` | Batch transform with configurable workers + 31 transformed retrieval methods + five-metric winner-only Cohere rerank |
| `run_vinewsqa_full_retrieval.sh` | full transform + 4 dense + reformulation + BM25; stops before rerank |
| `run_vlogqa_retrieval_rerank.sh` | shared reformulation + transformed indexes + 4 dense/BM25 + Qdrant + rerank; writes new `*-reformulated` runs |
| `run_virhe4qa_retrieval_best_rerank.sh` | primary + single-model transformed retrievals; five-metric winner selection; not the 31-method matrix |
| Zalo transformed-multi Make targets | 2/4 dense transformed retrieval + rerank; no BM25/query reformulation |

Never infer missing stages from “full”, “multi”, or “pipeline” in a name.

## 7. Monitoring

```bash
make run-status RUN_STATUS_ROOT=eval/outputs/docker/<dataset>/<experiment>
make run-status-watch \
  RUN_STATUS_ROOT=eval/outputs/docker/<dataset>/<experiment> \
  RUN_STATUS_RERANK_LABEL=rerank-v4.0-pro-top50
```

Stage directories contain `execution.log.jsonl` and `execution.status.json`.
For long jobs, use a persistent session, but evidence files remain authoritative.

The current sampled Qwen v5 campaign has an external corpus continuation
supervisor. During repair, monitor
`eval/outputs/jobs/paper-q1000-qwen-query-v5-2026-10-12/corpus-continuation/process.json`,
its `execution.log.jsonl`, and `<dataset>/repair.log` in that directory. The main
job's `process.json` retains its previous BLOCKED evidence until the repaired
corpus artifact is published and the producer resumes; then `pipeline.log` and
the main `process.json` show producer progress again. The repair child holds
the main job's writer lock, not its own report-directory lock; probe the
supervisor lock for liveness and read child progress directly.

`continue_corpus_campaign.py` allows one bounded candidate-aware correction
round per dataset, only for failed parents under the exact frozen source/model
contract. Each parent gets at most three generation attempts, plus required
audit calls. Successful repair resumes automatically and preserves completed
transforms/indexes/queries. It does not accept unsupported corpus facts, skip
parents, repeat a prior paid repair round, or handle unrelated query/encoding
failures as corpus errors. An incomplete repair retains its report for review.

The2026-10-13 VlogQA citation trial uses
`eval/outputs/jobs/paper-q1000-qwen-query-v5-2026-10-12/transcript-recovery-v1/smoke/process.json`
and `transcript-recovery-v1/recovery.log`. Its five-parent smoke ended BLOCKED
with three missing-number failures, so the full sampled-corpus stage and producer
resume did not start. Preserve the new successful cache and rejected candidates;
do not run the unchanged policy again. A full stage requires an actually successful
matching smoke report, unchanged source hashes, semantic audit and encoder budgets.

The corrected2026-10-13 v6 workflow uses the new immutable parent-coverage
implementation. Monitor
`eval/outputs/jobs/paper-q1000-qwen-query-v6-2026-10-13/continuation/process.json`:
`stage_process` points to the active five-parent smoke, sampled-corpus recovery,
or main producer. Recovery details are in `parent-coverage-recovery/recovery.log`;
the main producer writes `process.json` and `pipeline.log` after recovery succeeds.
Current launcher: `eval/scripts/runners/run_reviewed_parent_coverage_v7_background.sh`.
The runner verifies the old/new snapshots, unchanged query contract and source
hashes, revalidates saved candidates, gates the1,000-parent corpus on smoke success,
then starts the new4,231-case producer. It preserves CSConDa/EduCoQA and shared
Qwen caches; only VlogQA transformed paths change. Old v5 BLOCKED files remain
historical evidence. Online retrieval timing is still a separate pending stage.

The source-only reviewed bundle for doc-000306 and doc-000101 is
`parent-coverage-recovery/reviewed-asr-corrections-v7.json`; its separate validation
stage is `reviewed-smoke-v7`. Explicit reviewed evidence is pinned to the rejected
file/parent/source SHA instead of selecting the newest retry. This smoke uses
`--reviewed-only`: real audit, no replacement generation on failure. A successful
five-parent report automatically starts `corpus` recovery and then the v6 producer.
Earlier failed smoke reports remain historical evidence. The helper also handles
an auditor response with omitted/duplicated verdicts: preserve the malformed cache
under `.cache/vietraglab/factual-audit/source-entailment-v1/invalid-verdicts`, then
retry the identical audit up to three validations. Negative content verdicts
remain blocking. Follow `continuation/process.json`, regardless of historical
stage names. Online retrieval timing is still pending separately.

## 8. Reporting checklist

Current continuation (2026-10-16):
`eval/scripts/runners/run_model_output_campaign_v9_background.sh`, job
`eval/outputs/jobs/paper-q1000-qwen-model-output-v9-2026-10-16`. v8 stopped on
EmbeddingGemma's gated-repository 401 because no Hugging Face token was available.
Configure `HF_TOKEN` in `.env` for an account with approved model access; never
paste tokens into chat or replace the gated weights with another model.

Verified update, 2026-10-16 10:02 UTC+07: authenticated access succeeded, the
exact Gemma revision was cached, and v9 resumed with zero deferred methods.
Evidence: job `repairs/embeddinggemma-prefetch-20261016.json`. Historical BLOCKED
attempts remain; inspect latest attempts for actual baseline completion.

The v9 controller keeps all 4,231 target cases and the exact v8 asset bindings.
It records the three unavailable Gemma baselines as BLOCKED (ALQAC: one; ViMedAQA:
two) in `deferred-methods.json` and the real campaign attempt statuses, prepares
the remaining dependencies, and evaluates available cases in dataset blocks.
Within each dataset execution retains paper → individual → combinations order.
The dependency-only manifest under `asset-preparation/` is not an experiment
matrix; the complete target is campaign v15. Use the same v9 runner after access
is configured to finish pending assets/cases and reuse validated successes.
Outputs remain PARTIAL while any required baseline is unavailable; no method is
silently removed or substituted. The native-output/no-manual-repair policy and
separate pending online-timing stage are unchanged. Follow current `process.json`
and `active_campaign`, plus campaign summary/status, rather than old v8 BLOCKED.

Current user-directed sampled campaign, 2026-10-13: launch
`eval/scripts/runners/run_model_output_campaign_v8_background.sh`. Monitor
`eval/outputs/jobs/paper-q1000-qwen-model-output-v8-2026-10-13/process.json`,
`STATUS.md`, `pipeline.log` and `preparation.jsonl`. The former v6 strict
continuation was interrupted intentionally when the user changed the policy;
its BLOCKED/INTERRUPTED files are historical, not current-job status. v7 was
superseded before execution after an empty-index serialization test found a bug.

The new `model-output-observational-v1` policy reuses native responses and existing
successful artifacts, records quality diagnostics, and proceeds without semantic
quality gating or manual edits. Query artifacts/raw indexes remain at their exact
existing paths. New transformation/index/result paths separate this experiment
from strict runs. Missing anchors are explicitly recorded, with no raw replacement
and no qrels filtering. Inspect `<dataset>-model-output-origins.json` and each
transform's `model-output-validation.json` for warnings/reuse/source hashes.
Resume the same runner; never restart the old semantic-repair workflow. The
4,231-case quality campaign proceeds after dataset assets are ready; online
retrieval timing remains a separate pending stage.

- Dataset/corpus/qrels identity, full/sample scope and counts.
- Query mode, reformulation model/prompt/hash and qualitative audit.
- Four embedding contracts/revisions, branch and representation weights.
- BM25 parameters, candidate depth and cutoffs.
- Reranker backend/model/top-k/window policy and source artifact hash.
- Pre/post metrics and paired-bootstrap confidence interval/p-value.
- Explicit classification: FULL, RETRIEVAL_ONLY, ORIGINAL_QUERY, DENSE_ONLY,
  MODEL_SUBSET, FALLBACK, LEGACY_BASELINE, PARTIAL or BLOCKED.
- Separate tables for incompatible protocols; no cross-dataset average unless a
  predefined aggregation protocol exists.

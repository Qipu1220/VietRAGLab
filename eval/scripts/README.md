# Evaluation tools

Default dataset run list: [10 active datasets — Table 10/11](../../docs/dataset-scope.md).
Archived adapters remain available, but new runs/resumes for datasets outside
that list require an explicit user request; see [archive](../../docs/archive-datasets.md).

Run from the repository root with the project Python environment. Active callers
use the grouped paths below. Old paths directly under `eval/scripts/` are small
compatibility entry points; they contain no independent experiment logic.

| Group | Main tools | Inputs / outputs / API use |
|---|---|---|
| `reporting/campaign_metrics_snapshot.py` | Point-in-time campaign quality report | Successful attempts → hash/provenance-checked HTML, metrics/status CSV and grouped MRR summary; read-only, no model/API calls; requires a fresh output directory |
| `reporting/campaign_paper_tables.py` | Paper-style presentation | Existing validated snapshot → One continuous 3-plan table × 10 datasets × five paper metrics, component labels and local-baseline deltas; HTML and wide CSV, no inference or metric refresh |
| `runners/run_experiment_campaign.py` | Three-plan retrieval research campaign | Explicit matrix + frozen assets → immutable attempts, query latency samples, status and CSV/JSON; exact NumPy with cached query vectors only, no API calls; [detailed plan](../plans/retrieval-ablation-2026-10-10/README.md) |
| `runners/run_online_mean_latency_background.sh` | Superseded bulk mean proposal | Never launched; do not run under the user's one-query authorization |
| `runners/run_single_query_latency_probe_background.sh` | Authorized bounded n=1 estimate | One query/encoder, exactly one OpenAI request with zero retries; local actual-search probes and existing Qwen mean; fills integrated table, preserves rough-estimate caveat |
| `runners/` | `run_full_methods.sh`, dataset adapters | Frozen datasets and caches → stage artifacts; may call OpenAI/Cohere and load models |
| `runners/benchmark_representations.py` | Raw vs extraction vs anchors, plus extraction+anchors control | Retained frozen queries/qrels, existing transformed indexes and query caches → separate exact NumPy retrieval artifacts; `--build-raw` may create paid OpenAI document embeddings; no LLM transform, query refresh or rerank |
| `runners/verify_representation_benchmark.py` | Representation ablation handoff | Checks completed artifacts, metrics, frozen scope and cache/index/source hashes; consolidates all 10 dataset statuses without running embeddings or paid stages |
| `runners/` | `benchmark.py` | JSON legacy/raw configs → baseline matrix; optional paid rerank |
| `runners/` | `rerank_union.py` | Canonical selection + source artifacts → selected reranks; Cohere only for pairs absent from checkpoint |
| `reporting/` | Summaries, report generator, paper exports | Saved artifacts → HTML/JSON/CSV; no model/API calls |
| `recovery/` | Failure recovery and VlogQA wrapper | Failure registry/cache → reusable responses; wrapper may run remaining transformation calls |
| `recovery/recover_transform_parents.py` | Targeted audited producer recovery | Explicit failed parent IDs + frozen job/bindings → bounded correction using unchanged source/prompt/model/validator/cache keys; requires producer lock; `--check` is API-free; execution may call generation/audit APIs and saves recovery status/report |
| `recovery/recover_transform_candidates.py`, `recovery/continue_candidate_recovery.py` | Candidate-aware recovery after terminal failures | Explicit failed parents + their rejected candidates → bounded GPT correction with unchanged source/schema/auditor; separate versioned cache/checkpoint and per-unit repair provenance; validated partial-parent artifact reused during full corpus assembly; Qwen resume only on success |
| `recovery/wait_and_recover_transform.py` | Deferred grouped recovery | Waits for the requested dataset's failed transformation to release its writer; inventories exact-contract failures, runs one bounded recovery round, requests producer resume only on success; unrelated failures/interruption and incomplete recovery stop safely |
| `recovery/prepare_qwen_query_campaign.py` | Query-only source snapshot and bindings | Creates a new frozen source snapshot, Qwen rewrite/vector paths and identical 4,231-case matrix; no model/API inference; preserves live frozen producer and GPT offline assets |
| `recovery/prepare_qwen_model.py`, `runners/run_qwen_query_model_setup_background.sh` | Qwen model readiness | Pinned public weights and eight local synthetic/dataset query checks; local-files-only supported; process/log/smoke evidence; no GPT request or benchmark completion claim |
| `recovery/adopt_qwen_query_policy.py` | Last-candidate policy derivation | Verifies identical generation/profile and old source hashes; derives validated samples/final candidates with provenance, retains request timings and marks deferred acceptance as composed estimate; no inference |
| `runners/run_paper_campaign_qwen_v5_background.sh` | Current sampled Qwen continuation | v11/2026-10-12 user decision: last usable candidate after three attempts; starts provenance-checked background producer using preserved offline assets |
| `recovery/continue_corpus_campaign.py`, `runners/run_corpus_campaign_continuation_background.sh` | Automatic corpus repair and resume | Only exact-contract failed corpus parents; one candidate-aware repair round per dataset, at most three generation attempts per parent; resumes the unchanged frozen producer after success; genuine failures preserve evidence and stop. Monitor `corpus-continuation/process.json` and the dataset's `repair.log` |
| `recovery/finalize_corpus_correction.py`, `runners/run_reviewed_corpus_continuation_background.sh` | Finalize a reviewed source correction | Reuses validated response caches plus explicit before/after correction; verifies frozen/source/rejected hashes, unchanged semantic audit and all encoder budgets; zero generation requests, audit cache misses may call GPT; preserves failed report and resumes via explicit successful `--completed-repair` |
| `recovery/recover_transcript_corpus.py`, `runners/run_transcript_corpus_recovery_background.sh` | VlogQA transcript citation trial | Exact local source spans under a separate policy/cache; unchanged grounding checks; five-parent smoke gates sampled-corpus work and resume. The2026-10-13 smoke failed3/5, so this is not a proven fix; preserve evidence and do not rerun unchanged |
| `recovery/recover_transcript_parent_coverage.py`, `recovery/continue_parent_coverage_campaign.py`, `runners/run_parent_coverage_recovery_background.sh` | Corrected VlogQA validation and v6 continuation | Verified four-file source migration; local numeric support plus complete parent numeric coverage and unchanged semantic audit; source-only numeric checklist; revalidate saved candidates; smoke then sampled corpus then new producer, with old artifacts preserved |
| `recovery/activate_qwen_query_campaign.py`, `runners/run_paper_campaign_qwen_background.sh` | Safe Qwen-query activation | Requires completed grouped offline repair, unchanged GPT model, intact snapshot and successful model smoke; then audited offline GPT preparation and Qwen shared queries under a new job/campaign identity |
| `tuning/` | Fusion grid searches and saved-score mixing | Dataset and saved scores/indexes/cache → tuning metrics; embedding cache misses may require model/API work |
| `status/` | `run_status.py`, `batch_status.py` | Stage roots or OpenAI Batch state → progress; Batch status may query provider |
| `validation/` | `verify_eval.py`, `docker_smoke.py` | Legacy matrix evidence or Elasticsearch fixture → verification; smoke changes only its test index |
| `common/` | Stage checks and reformulation subset tool | Existing evidence/reformulations → validated reuse/subset; no paid inference |

Production Full Solution checks and selection are package modules:

```bash
python -m vietraglab.evaluation.selection --runs-dir RUNS \
  --reformulations REWRITES --output NEW_SELECTION.json
python -m vietraglab.evaluation.verification full \
  --dataset-dir DATASET --transform TRANSFORM --indexes INDEX_ROOT \
  --reformulations REWRITES --primary PRIMARY_RUN --output NEW_VERIFICATION.json
```

Canonical selection requires all 31 methods and exactly the five protocol metrics.
ViRHE4QA's 11-method primary/single-model ablation uses the explicit
`--mode primary-single-model-ablations`; it is not the full matrix.
Union reranking defaults to `--mode selected --selection MANIFEST`; historical
all-hybrid behavior is available only as explicit `--mode all-hybrid`.
The VlogQA reporter has the same modes and keeps extra primary reranking outside
the selected-winner count.

Selection manifests are immutable once written. When switching from historical
six-metric/all-hybrid settings, use the new five-metric manifest and selected-union
checkpoint paths; preserve the previous files. Stage checks exit 1 for a missing
stage and 2 for invalid existing evidence. The shell helper stops on exit 2:
missing historical status must not trigger a paid rerun or a fabricated success.

Tuning is separate from canonical evaluation. Use a declared validation split;
never tune on held-out test qrels then report the score as independent evidence.
See [protocol](../../docs/evaluation-pipeline.md) and [runbook](../../RUNBOOK.md).

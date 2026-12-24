# Paper-subset background run

2026-10-11 update: this v5 job was safely interrupted to fix transformed token
handling and factual validation. Its evidence is preserved. The replacement v6
job/launcher/monitoring paths and audit are in
Transformation fixes.
The user's performance scope is online retrieval only; the replacement prepares
audited assets and quality cases, leaving actual online timing explicitly pending.

Started 2026-10-10 in persistent tmux session `vietraglab-paper-q1000`.
The user explicitly requested background preparation/execution and an immediate
handoff after startup, without waiting for job completion.

Scope: ten active paired samples, at most 1,000 pairs/seed 42, original and shared
reformulated queries, E5/OpenAI/AITeamVN/Jina on raw/extraction/anchors, complete
4,231-method matrix including targeted Plan 1 encoders, no reranking. Equal model
and representation weights; hybrid dense/BM25 0.7/0.3; candidate_k=100.

Execution order: validated reusable assets → missing raw/query embeddings →
grounded E/A transformation/reuse → E/A indexes → shared rewrites and query
vectors → all quality methods in Plan 1/2/3 order → all actual-search methods.
Quality uses complete cached parent scores. Actual search disables score reuse,
uses five passes/50 warmups, batch/concurrency one, seed 42, CPU/BLAS threads eight.
Complete online latency/resource/cost benchmarking remains a separate pending
stage; the job cannot certify that stage or Full Solution.

## Monitoring

Root: `eval/outputs/jobs/paper-q1000-2026-10-10/`.

| File | Purpose |
|---|---|
| `STATUS.md` | Human-readable heartbeat, stage, dataset/branch, progress and ETA |
| `process.json` | Machine-readable heartbeat, PID, progress, measured stage speed/ETA, errors; refreshed every five seconds |
| `pipeline.log` | Model/producer output and exceptions |
| `events/execution.log.jsonl` | Dataset/stage transitions and terminal state |
| `preparation.jsonl` | Completed embedding batches, reuse counts, usage and producer-stage evidence |
| `job.json` | Frozen producer/source/configuration/hardware identity |

```bash
make campaign-status CAMPAIGN_DIR=eval/outputs/jobs/paper-q1000-2026-10-10
watch -n 5 'make campaign-status CAMPAIGN_DIR=eval/outputs/jobs/paper-q1000-2026-10-10'
tail -f eval/outputs/jobs/paper-q1000-2026-10-10/pipeline.log
tmux attach -t vietraglab-paper-q1000
```

Kernel status distinguishes active writers from stale RUNNING snapshots. Do not
delete `.writer.lock`. A live tmux session is not proof of experiment completion.

Campaign roots:

- `eval/outputs/campaigns/retrieval-ablation-paper-q1000-2026-10-10-v5-background-quality/`
- `eval/outputs/campaigns/retrieval-ablation-paper-q1000-2026-10-10-v5-background-search/`

Each has its own query-level `process.json`, event log, immutable matrix and
`summary.csv`. They begin after preparation succeeds. Earlier v4 results are
preserved; v5 bindings explicitly include extra Plan 1 encoders that v4 bindings
lacked. Ten existing BM25 score caches were copied into v5 for validated reuse.

## Resume and estimates

Embedding chunks persist in the existing role/model/text/contract-keyed cache.
The next launch reuses compatible rows, preserving query/parent order. Grounded
transformations reuse only matching LLM/profile/schema/source/evidence and use
the existing SQLite checkpoints. Rewrite batches persist independently and
matching earlier rewrites retain source provenance. Complete indexes install
through staging directories. Incomplete/corrupt staging evidence is preserved
and blocks automatic installation for inspection. Missing/gated models or API
errors stop the job with the exact failing stage; no stage is silently skipped.

After an interruption, rerun the same launcher in tmux once kernel status confirms
no writer. Changes to producer/config/environment require a new job identity.

```bash
tmux new-session -d -s vietraglab-paper-q1000 \
  'bash eval/scripts/runners/run_paper_campaign_background.sh'
```

Stage ETA starts after the first measured encoding chunk, or from recent completed
method attempts. It is an extrapolation and may change with input lengths and
larger fusion configurations. Full ETA remains unavailable until enough workload
has been calibrated. With CPU-only embedding and 4,231 methods in each of two
lanes, plan for a multi-day workload; search uses five passes and can dominate.
Do not interpret cached fusion throughput as full-system throughput.

Validation: five focused offline tests, Ruff and shell syntax passed before
launch. The broader offline suite subsequently passed 167 tests in 114.843
seconds. No wait for experiment completion is required.

# Evaluation workspace

This directory contains datasets, experiment adapters/configs and generated
artifacts. The protocol is defined outside this directory:

- `../AGENTS.md`
- [`../docs/evaluation-pipeline.md`](../docs/evaluation-pipeline.md)
- [`../RUNBOOK.md`](../RUNBOOK.md)

## Dataset scope

The default run list is limited to the [10 active datasets — Table 10/11](../docs/dataset-scope.md).
[Archived datasets](../docs/archive-datasets.md) remain available as historical
resources but are excluded from new runs and resumes unless explicitly requested.
Legacy configs and dataset folder discovery are not the current batch run list.

## Layout

| Location | Purpose |
|---|---|
| [plans/](plans/README.md) | Reviewed experiment plans, method inventories and execution checklists |
| `configs/` | Machine-readable campaign/runner settings and asset-binding schemas |
| [scripts/](scripts/README.md) | Execution, reporting, status, recovery and validation entry points |
| `datasets/` | Source data and qrels; preserve native IDs and declared scope |
| reports/ | Result snapshots and audits; never proof of current completion by filename |
| `outputs/` | Generated datasets, indexes, artifacts, metrics, timing and execution status; Git-ignored |

## Important naming warning

`make pipeline`, `make retrieval`, `make benchmark-multi` and the legacy JSON configs
implement the **Legacy Baseline Matrix** on raw corpus data. They do not perform
grounded corpus transformation and are not the project’s Full Solution pipeline.

Full Solution requires:

```text
prepared full data
→ extraction + anchors transform
→ E5/OpenAI/AITeamVN/Jina indexes for both arms
→ one reformulated query artifact
→ all-model dense + BM25 retrieval
→ Cohere Pro rerank
→ verification and report
```

Dataset adapters under `scripts/` and specialized Make targets cover different
subsets. Read their commands and compare them with the canonical checklist; a
zero exit code only proves that the adapter’s own subset completed.

## Artifact evidence

Every stage should write `execution.log.jsonl` and `execution.status.json` where
supported. Retrieval completion requires artifact, metrics, ranks, timing and
usage. Rerank completion additionally requires its artifact, metrics,
`comparison.json`, rank changes, timing and successful status. Inspect metadata
for hashes/settings; filenames alone are not validation.

## Legacy baseline commands

Use only for explicitly requested raw-corpus baselines:

```bash
make pipeline FORMULA_MODE=reformulated RERANK_MODE=none
make pipeline FORMULA_MODE=reformulated RERANK_MODE=cohere
make benchmark-multi MULTI_CONFIG=eval/configs/benchmark.multi-vector.example.json
```

The legacy matrix has 7 retrieval outputs, 10 outputs with one reranker backend,
and 16 with all three. Only `e5-hybrid`, `openai-hybrid` and `multi-hybrid` are
reranked.

## Status and results

```bash
make run-status RUN_STATUS_ROOT=eval/outputs/docker/<dataset>/<experiment>
make run-status-watch RUN_STATUS_ROOT=eval/outputs/docker/<dataset>/<experiment>
```

Result snapshots under `reports/` are descriptive and dated. They must not be
used to infer current completion without checking the underlying artifacts.

## Research campaign navigation

Current research campaign:
[three-plan design](plans/retrieval-ablation-2026-10-10/README.md),
[4,231-experiment checklist](plans/retrieval-ablation-2026-10-10/CHECKLIST.md),
[exact CSV inventory](plans/retrieval-ablation-2026-10-10/methods.csv).
Paper comparison documents are grouped in reports/eacl-2026/.

Keep generated run evidence under `outputs/`; keep reviewed documentation and
small inventories in `plans/` or `reports/`. The checklist is a manual progress
aid; verify artifacts, hashes and status before checking an experiment off.

Use `make campaign-status` to inspect process liveness and query progress.
`process.json`, `execution.log.jsonl` and per-attempt `checkpoint.sqlite` make
`campaign-run` resumable after errors or process kills. Follow the
[runbook](../RUNBOOK.md#31-three-plan-research-campaign-query-level-restart) and
rerun the same command with unchanged verified assets.

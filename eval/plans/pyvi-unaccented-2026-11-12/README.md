# Unaccented query-input robustness campaign

Current execution,2026-11-18: [accelerated two-dataset continuation](../pyvi-accelerated-2026-11-18/README.md).
Historical artifacts/settings below remain evidence; use the new launcher/status
root to continue the missing cases.

Authorized on 2026-11-12: rerun all 4,231 baseline and system cases from the
completed sampled paper campaign. Apply `pyvi.ViUtils.remove_accents` to each
incoming query, then let Qwen rewrite that input normally. Do not strip Qwen's
output and do not reuse rewrites generated from accented input.

This is **sampled, observational, retrieval-only**. It does not add reranking or
online latency measurements to the source quality experiment.

| Setting | Frozen value |
|---|---|
| Datasets | All ten active datasets, same sampled pairs as source v15 |
| Queries | 9,041; 9,024 change under PyVi |
| Corpus/qrels | Original accented documents, parent IDs, query IDs and gold lists unchanged |
| Sampling | At most 1,000 pairs/dataset; seed 42; existing deduplicated samples |
| Dense models | E5, OpenAI, AITeamVN, Jina; same baseline-only champion models as source |
| Dense subsets/representations | Exact original 4,231 rows, raw/extraction/anchors combinations |
| Weights | Equal within model and representation subsets; dense/BM25 0.7/0.3 |
| BM25 | k1=1.5, b=0.75; original accented corpus |
| Search | Exact NumPy, top 100; score matrices reused only within this new campaign |
| Metrics | P@1, R@10/20/50/100, MRR@10, nDCG@10 |
| Query mode | Original = unaccented input; reformulated = Qwen output from that input |
| Rewrite | Existing pinned Qwen3-4B-Instruct-2507 config and acceptance policy |
| Reranker/top-k/bootstrap | None, matching the authorized source quality matrix |

The prior transformation omissions and observational diagnostics are retained;
this run does not certify grounded `FULL`. The source methods retain their
original IDs, so compare within dataset and exact method rather than published
paper scores or a newly selected best method. Do not average across datasets.

## Evidence and execution

- Source: `eval/outputs/campaigns/retrieval-ablation-paper-q1000-2026-10-16-v15-model-output-quality/`.
- New campaign: `eval/outputs/campaigns/retrieval-ablation-paper-q1000-pyvi-unaccented-2026-11-12/`.
- New data/query assets: `eval/outputs/pyvi-unaccented-q1000-seed42-2026-11-12/`.
- Controller job: `eval/outputs/jobs/pyvi-unaccented-2026-11-12/`.
- Implementation: `eval/outputs/implementations/pyvi-unaccented-2026-11-12-v2/`;
  copies the v9 implementation and adds only `unaccented_campaign.py`.
- Dependency installed in `.venv`: `python -m pip install pyvi==0.1.1`.

Launch/resume from the repository root:

```bash
bash eval/scripts/runners/run_pyvi_unaccented_campaign_background.sh
```

The controller processes each dataset's original methods first, then its shared
rewrite and reformulated methods. It uses the existing embedding cache by exact
query-text/encoder contract; changed text cannot reuse accented vectors. Query
generation persists one checkpoint per distinct unaccented input. No corpus
generation or document embedding API calls are scheduled. New OpenAI **query**
embeddings are required where exact-text caches are absent.

Inspect the job's `process.json` and `STATUS.md`, plus the campaign's
`process.json`, `execution.log.jsonl`, `summary.json`, and `summary.csv`.
`pipeline.log` retains the initial preflight failure on unused champion-model
transformed paths; v2 validates only dependencies actually required by the exact
matrix. No required method was removed. The original failed snapshot remains.

## Stage checklist

- [x] Freeze all ten unaccented datasets; validate source and derived hashes.
- [x] Preserve unchanged corpus/qrels and each original input in per-dataset
  `query-perturbation.json`.
- [x] Freeze exact matrix and protocol in new campaign `campaign.json`.
- [x] Freeze input paths, tool hash/version and query contract in job
  `assets.json` and `preflight.json`.
- [x] Validate three meaningful unit tests, all ten query/corpus hashes, ASCII
  query strings, snapshot source hashes, and CSConDa's twelve existing indexes.
- [x] Validate first actual result: CSConDa BM25, including artifact hashes,
  recomputed metrics and paired query/corpus/qrels checks. MRR@10 is
  0.2813083333333333 on accented input and 0.09185753968253968 on unaccented input.
- [ ] Finish new original-input query vectors and all original-mode results.
- [ ] Finish one shared Qwen rewrite and new reformulated vectors per dataset.
- [ ] Finish all 4,231 quality artifacts/metrics/statuses; validate exact hashes,
  Qwen contract and query provenance using the frozen result validator.
- [ ] Export comparisons to the same methods on accented input, per dataset.

Launch is not completion. Recheck actual artifacts and worker liveness before
updating this checklist or claiming the results are complete.

## Kernel restart continuation, 2026-11-13

The original worker completed46 cases before interruption. Resume after restart
was correctly blocked because WSL kernel changed6.18.54.1→6.18.58.1. Frozen
retrieval source hashes and all other environment settings remain identical.
Keep the old runtime/attempt evidence intact. Use the new launcher:

```bash
bash eval/scripts/runners/run_pyvi_unaccented_kernel_continuation_background.sh
```

Active job is now `eval/outputs/jobs/pyvi-unaccented-kernel-continuation-2026-11-13/`;
campaign is `eval/outputs/campaigns/retrieval-ablation-paper-q1000-pyvi-unaccented-kernel-continuation-2026-11-13/`.
Its `previous-results.json` references46 verified old successes with original
artifact hashes and runtime. Run only the4,185 missing cases. Existing dataset,
rewrite and query-vector paths are reused; no new paid query embedding is needed
for already valid text/contract caches. Preserve the interrupted partial case
under the old campaign and rerun that case under the new runtime contract.

The continuation's raw campaign summary intentionally has46 externally covered
cells still PLANNED. Combined completion requires job `completion.json` with
exactly4,231 unique validated results across the two declared runtime segments.
Do not pool or describe quality-fusion timings as an online latency comparison.

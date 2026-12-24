# Accelerated continuation of the unaccented-input quality campaign

User request,2026-11-18: increase CPU use or evaluate multiple datasets at once.
The old worker was one sequential experiment process with8 model threads;
Python parent fusion still used repeated per-parent loops and list membership.

The new snapshot adds a vectorized path for identically ordered, unique parent
lists, retaining the general alignment path for all other inputs. Normalization,
weights, missing `-inf` evidence, stable ranking ties and floating arithmetic
order are preserved. This is a new implementation segment, not an edit to an
active frozen producer.

## Frozen experiment contract

- Same4,231 dataset/method cases and ten active datasets, sampled pairs with
  max1,000 pairs/dataset, seed42. No new datasets or document preparation.
- PyVi0.1.1 strips incoming query accents before the unchanged pinned Qwen
  rewrite. Each dataset retains its existing shared query artifacts/cache.
- Same original/reformulated modes, all dense subsets, raw/extraction/anchors,
  model/representation subset weights, dense/BM25.7/.3, BM25k1=1.5/b=.75.
- Candidate100, cutoffs1/10/20/50/100, exact NumPy; observational retrieval-only.
  No reranker, statistical bootstrap or new online latency benchmark.
- Preserve1,859 previously successful cases as explicit external references:
  CSConDa423, EduCoQA423, VlogQA424, ViRe4MRC424, ViRHE4QA165. Only2,372
  missing cases are scheduled. The old interrupted attempt retains945 committed
  query samples; new implementation checkpoints use a separate output root.

## Verification before switching

Randomized tests compare the vectorized path with the unchanged general path
for float32/64, missing/constant channels, available-weight normalization, zero
and invalid weights, reordered/duplicate parents and stable ties.42 transformation
and fusion tests passed;7 additional resource/query tests passed under the actual
snapshot (49 unique tests, with overlapping focused commands).

Real saved four-model, raw/extraction/anchor hybrid artifacts on CSConDa,
EduCoQA, VlogQA and ViRe4MRC provide3,511 queries. Optimized scores, rankings and
all stored metrics match exactly. Evidence:
`eval/reports/pyvi-fusion-performance-2026-11-18/equivalence.json`.

Unprofiled eight-query microbenchmarks show roughly61–197× faster cached quality
fusion on these four representative cases. Full optimized passes took about
3.9–4.0seconds/1,000 queries (1.1seconds for511 EduCoQA queries). Evidence:
`timing-unprofiled.json` in that report directory. These are hot-cache fusion
measurements, not overall pipeline speedups or online latency.

Reproduce without inference, preserving previous evidence:

```bash
PYTHONPATH=eval/outputs/implementations/pyvi-unaccented-kernel-continuation-2026-11-13/src \
  .venv/bin/python eval/scripts/validation/verify_aligned_fusion.py --output NEW_OUTPUT.json
```

## Scheduling and resource limits

At most two **processes for independent datasets**,8 model threads per process.
Each dataset has a separate campaign/writer/checkpoint; the manager owns only
the composite status. Model loads and embedding cache writes use shared locks.
Qwen requires at least24GiB available RAM before loading. Workers release Python
and allocator memory between stages. A second model waits if RAM is insufficient.
New paid work is only missing query embeddings; no document transformation or
document embedding rerun is scheduled.

Old atomic score arrays are reused as read-only links under derived manifests,
after SHA256 validation and an AST check that `max_pool_parent_scores` is unchanged.
The only relevant cache source-hash update is the proven fusion implementation.
Derived metadata records original array/metadata hashes and equivalence evidence.
Original result/runtime metadata is retained; concurrent quality timings must
not be pooled with previous timings or represented as online measurements.

First real accelerated ViRHE4QA result also passed frozen artifact/metric
validation and matched all945 committed old query checkpoint samples exactly.
All6 atomic channels were cache hits; see `first-new-case.json` in the performance
report. Its full attempt took64.19seconds, illustrating persistence/report work
outside the roughly4-second/1,000-query heavy fusion microbenchmark.

## Launch, status and completion

```bash
bash eval/scripts/runners/run_pyvi_accelerated_background.sh
watch -n 5 cat eval/outputs/jobs/pyvi-accelerated-2026-11-18/STATUS.md
```

Use the launcher only when no manager already holds the job lock. Root:
`eval/outputs/jobs/pyvi-accelerated-2026-11-18/`. Snapshot:
`eval/outputs/implementations/pyvi-accelerated-2026-11-18/`.
The previous PID212384 was stopped with checkpoint preservation. Its report-only
final rescan was separately interrupted after the attempt status/checkpoint were
already committed. Handoff evidence is `old-worker-handoff.json`.

The initial stage rechecks all previous required output hashes, stored runtime/
method metadata, query/corpus/qrels and current input hashes. It preserves stored
metrics; this handoff does not claim every prior metric was recomputed again.
`reference-progress.json` reports dataset progress while `references.json` is
being frozen. Existing failed/partial records remain in their original roots.

Each worker has `workers/<dataset>/process.json`, `pipeline.log`, and a campaign
under `campaigns/pyvi-fast-2026-11-18-<dataset>/`. A raw worker campaign retains
PLANNED cells externally covered by prior references. Count completion from the
manager's composite `process.json`/`STATUS.md`; final `completion.json` must cover
all4,231 unique cases, followed by each worker's successful final validation.

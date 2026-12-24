# EduCoQA parent-title context — results (2026-11-26)

**Label:** EduCoQA, transformed (title-context serialization of v8), reformulated,
all-model (E5/OpenAI/AITeamVN/Jina), dense+BM25, **retrieval-only** (rerank skipped
by user decision). **Not FULL. Exploratory, post-hoc**; never report it as the
pre-registered primary system. Accented and unaccented results are separate groups
and must not be averaged.

Plan and preflight: [README.md](README.md). Raw numbers: [comparison.json](comparison.json).

## Stage checklist

| Stage | Status | Evidence (experiment host, repo-relative) |
|---|---|---|
| Derived transform (no LLM) | done | `eval/outputs/paper-q1000-seed42-2026-10-10/EduCoQA/assets/transform-model-output-v8-titlectx-v1/` (`derivation.json`, `titles.json`); 1,133/1,346 units and 1,840/2,002 anchors got a title; record counts are unchanged |
| 8 indexes | done | `.../EduCoQA/assets/{e5,openai,aiteamvn,jina}-{extraction,anchors}-model-output-v8-titlectx-v1/manifest.json`; `eval/outputs/experiments/educoqa-titlectx-2026-11-26/index.log` |
| Asset bindings | done | `eval/configs/research-assets.educoqa-titlectx-{accented,unaccented}-2026-11-26.json` |
| Retrieval, 4 attempts | SUCCEEDED | `eval/outputs/experiments/educoqa-titlectx-2026-11-26/campaigns/educoqa-titlectx-{accented,unaccented}-2026-11-26/datasets/EduCoQA/combinations/<method>/attempt-0001/` (`artifact.json.gz`, `metrics.json`, `execution.status.json`) |
| Rerank | skipped (user) | — |
| Comparison | done | `eval/outputs/experiments/educoqa-titlectx-2026-11-26/comparison.json`; `eval/scripts/experiments/educoqa_titlectx_compare.py` |

The campaign-level `campaign.status.json` reads `PARTIAL / RETRIEVAL_ONLY` because
only 2 of the 423 planned methods were requested. That is expected.

Checks passed for all 4 pairs against the v8 attempt:
- `qids`, `questions`, `original_questions`, `gold_lists`, `doc_ids` and `dataset_identity` are equal.
- `query_reformulation` is equal and non-empty.
- `query_mode=reformulated`.
- `original_questions` is populated.
- `candidate_k=100`, `vector_search_backend=numpy`, `exact=true`.
- Recomputed metrics match the stored `metrics.json`.

## Results (paired bootstrap, 10,000 resamples, seed 42; points ×100)

v8 baselines:
- accented: `retrieval-ablation-paper-q1000-2026-10-16-v15-model-output-quality`;
- unaccented: `retrieval-ablation-paper-q1000-pyvi-unaccented-kernel-continuation-2026-11-13`.

### Accented queries

| Method | Metric | v8 | title-ctx | Δ | 95% CI |
|---|---|---|---|---|---|
| E+A + BM25 | P@1 | 18.98 | 22.50 | +3.52 | [+0.98, +6.07] |
| | R@10 | 57.73 | 59.88 | +2.15 | [+0.00, +4.31] |
| | MRR@10 | 30.14 | 33.59 | **+3.45** | [+1.78, +5.19] |
| | nDCG@10 | 36.68 | 39.85 | +3.16 | [+1.69, +4.67] |
| | R@20 | 66.93 | 69.86 | +2.94 | [+1.17, +4.70] |
| R+E+A + BM25 | P@1 | 22.70 | 24.66 | +1.96 | [−0.39, +4.31] |
| | R@10 | 59.30 | 60.08 | +0.78 | [−0.98, +2.54] |
| | MRR@10 | 33.39 | 35.12 | **+1.73** | [+0.34, +3.16] |
| | nDCG@10 | 39.55 | 41.05 | +1.50 | [+0.32, +2.70] |
| | R@20 | 68.88 | 70.06 | +1.17 | [−0.20, +2.54] |

### Unaccented queries (pyvi)

| Method | Metric | v8 | title-ctx | Δ | 95% CI |
|---|---|---|---|---|---|
| E+A + BM25 | P@1 | 16.44 | 20.16 | +3.72 | [+1.17, +6.46] |
| | R@10 | 53.03 | 54.40 | +1.37 | [−0.78, +3.72] |
| | MRR@10 | 26.55 | 29.81 | **+3.26** | [+1.55, +5.04] |
| | nDCG@10 | 32.78 | 35.61 | +2.83 | [+1.31, +4.34] |
| | R@20 | 62.43 | 65.17 | +2.74 | [+0.78, +4.89] |
| R+E+A + BM25 | P@1 | 20.16 | 20.94 | +0.78 | [−1.17, +2.74] |
| | R@10 | 55.19 | 54.79 | −0.39 | [−2.35, +1.57] |
| | MRR@10 | 29.77 | 30.67 | +0.90 | [−0.33, +2.15] |
| | nDCG@10 | 35.76 | 36.39 | +0.63 | [−0.47, +1.74] |
| | R@20 | 64.77 | 65.95 | +1.17 | [+0.00, +2.54] |

## Reading

- **E+A:** the title context gives a significant gain of about +3.3–3.5 MRR@10 in both query sets. This confirms the diagnosis: v8 units and anchors had lost the parent subject (faculty or program).
- **R+E+A:** the gain is smaller, because the raw dense view already carries the subject. It is significant for accented queries (+1.73 MRR@10) but not for unaccented ones (+0.90, CI crosses 0).
- **Probe vs pipeline:** the E5-only probe predicted a larger E+A gain (+6.2). In the 4-model fusion with BM25, the gain is about half of that.
- **Raw still wins:** R+E+A remains the best EduCoQA configuration.
- **Remaining limitation:** there are only 171 distinct titles for 260 parents, and chunks whose first line is content get no useful title. Better titles are a separate follow-up.

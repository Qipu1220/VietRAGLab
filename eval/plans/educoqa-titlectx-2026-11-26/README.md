# EduCoQA parent-title context — full-pipeline rerun plan (approved; results in RESULTS.md)

Status: APPROVED 2026-11-26 with rerank removed by the user — retrieval-only.

## Why

The v8 EduCoQA transformation (`gpt-6-luna`, `grounded-extraction-v3-domain`) has
empty `context` on 100% of units/anchors; most anchors do not name their
faculty/program and 404/2,002 are duplicates. A free E5-only probe
(`~/tmp/educoqa-ctx-test/` on the experiment host, reproduced v15 E5 MRR@10 within 0.2pp)
showed prefixing a deterministic parent title lifts E+A MRR@10 25.96 → 32.16.
This plan tests the same fix in the real pipeline, 4 models, accented and
unaccented queries, retrieval-only (no rerank, user decision). Evidence: `.memory/knowledge/pitfalls.md`.

This is a post-hoc fix designed after inspecting test results. Report it as an
exploratory serialization variant, never as the pre-registered primary system.

## Preflight record

| Item | Value |
|---|---|
| Dataset | EduCoQA, all 511 queries / 260 parents (the frozen paper-q1000 sample) |
| Accented dataset | `eval/outputs/paper-q1000-seed42-2026-10-10/EduCoQA/dataset.json.gz` |
| Unaccented dataset | `eval/outputs/pyvi-unaccented-q1000-seed42-2026-11-12/EduCoQA/dataset.json.gz` (same corpus/qrels, unaccented queries) |
| Transformation | Reuse v8 `assets/transform-model-output-v8` units/anchors unchanged — **no LLM calls** |
| New serialization | `parent-title-context-v1`: deterministic parent title placed in record context for extraction and anchors only; raw records unchanged |
| Query mode | reformulated; reuse existing Qwen3-4B artifacts (accented `assets/qwen-query-9b496dc549240dd8`, unaccented from the pyvi root) — **no refresh** |
| Dense presets | E5, OpenAI, AITeamVN, Jina at 0.25 each |
| Representations | Primary E+A 0.5/0.5; ablation R+E+A 1/3 each |
| BM25 | raw parents, dense/BM25 0.7/0.3, k1 1.5, b 0.75 |
| candidate_k | 100, NumPy exact backend (same as v15/pyvi) |
| Reranker | none (user decision 2026-11-26: no rerank) |
| Bootstrap | 10,000, seed 42, paired vs the v8 counterpart |
| Output root | `eval/outputs/experiments/educoqa-titlectx-2026-11-26/` (new; nothing overwritten) |

## Title rule (frozen before running)

Same rule as the probe: first non-empty parent line; if it is generic
(`Giới thiệu`, a numbered heading, or ≤2 words) append the first 12 words of
line 2; cap at 120 characters. Skip the prefix when the record already contains
the title. Titles are written to `titles.json` with a hash and recorded in the
serialization identity. No tuning against metrics.

Known weakness: only 171 distinct titles for 260 parents. Improving titles is a
separate follow-up, not part of this run.

## Steps

1. **Code (needs review/merge before running).**
   - Add an opt-in title policy to serialization so `_source_context` supplies
     the derived title for extraction/anchor records only, with
     `context_policy` + title hash in the serialization identity (forces new
     index cache keys; old v8 indexes untouched).
   - Unit tests: raw records byte-identical to v8; extraction/anchor
     `embedding_text` gains the title; identity hash changes.
2. **Derived transform dir** `assets/transform-model-output-v8-titlectx-v1`:
   copy v8 units/anchors/catalog verbatim + `titles.json`; verify unit/anchor
   hashes equal v8.
3. **8 new indexes** (`transform-index`, 4 presets × extraction/anchors).
   Local CPU on the experiment host for E5/AITeamVN/Jina (~2–5 min each per the probe);
   OpenAI `text-embedding-3-large` is a **paid** call over ~3,350 short texts.
4. **Retrieval, 4 runs** with the campaign fusion code used by v15/pyvi
   (cached-score fusion, NumPy exact), reusing existing query vectors:
   - accented × {E+A, R+E+A}
   - unaccented × {E+A, R+E+A}
5. **Rerank: skipped** by user decision (2026-11-26).
6. **Verify + report:** status files, query/corpus/qrels hashes equal to v8,
   `query_mode=reformulated`, populated `original_questions`; paired bootstrap new vs v8 for each query set; per-view table; short
   report in this folder. Accented and unaccented stay in separate groups.

## Paid work and cost exposure

| Stage | Provider | Volume |
|---|---|---|
| Re-embed E/A | OpenAI embeddings | ~3,350 texts (≤512 tokens each) |
| Transformation / reformulation | — | none (reused) |

## Completion label

If every step passes: EduCoQA, transformed (title-context serialization of v8),
reformulated, all-model, dense+BM25, **retrieval-only** (rerank skipped by user
decision) — not FULL; exploratory. Any skipped stage → BLOCKED/PARTIAL with the missing stage named.

## Decisions

- Rerank: skipped (user).
- R+E+A ablation: included (free).
- Title rule: probe rule kept unchanged.

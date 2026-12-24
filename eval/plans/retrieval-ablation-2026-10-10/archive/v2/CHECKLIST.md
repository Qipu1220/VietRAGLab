> Historical v2 snapshot (251 rows), superseded by the [complete v3 matrix](../../README.md). Do not execute this shortlist as the current campaign.

# Experiment checklist — three-plan retrieval campaign

Campaign: `retrieval-ablation-2026-10-10-v2`. Prepared on 2026-10-10.
**Status: all 251 experiment items are unchecked; no production run is inferred from historical reports.**

Sources: [detailed plan](README.md), [exact inventory](methods.csv),
[configuration](../../../../configs/research-campaign.v2.json),
[canonical protocol](../../../../../docs/evaluation-pipeline.md).

## How to use this checklist

Each checkbox identifies one dataset/method pair. Check it only after the matching
campaign attempt has `execution.status.json=SUCCEEDED`, validated `artifact.json.gz`,
`metrics.json`, `timing.json`, `latency.jsonl`, `ranks.json`, `usage.json` and result/input hashes.
Check query/corpus/qrels identity and the method configuration; rewritten runs need
the shared reformulation metadata and populated `original_questions`. Record the
validated attempt path beside the checkbox. Keep failed/blocked items unchecked and
add their exact blocker; absence is not a zero score. The campaign summary is evidence,
while this file is a manual progress aid. Historical artifacts do not automatically check new runs.

Output: `eval/outputs/campaigns/retrieval-ablation-2026-10-10-v2/datasets/<dataset>/<plan>/<method>/attempt-NNNN/`.

All methods exclude reranking. Main metrics: P@1, R@10, MRR@10, nDCG@10, R@20.
Cached search: candidate 100; three timed passes; ten untimed warmups; batch/concurrency 1; seed 42.
Cached-search timing excludes query encoding and live reformulation. Completing these
checkboxes does not complete the separately planned live-latency/offline-cost lanes or Full Solution.

## Before execution

- Freeze the intended full/sample scope, original query IDs, native parent IDs, qrels and dataset/corpus hashes.
- Bind all intended prepared datasets, indexes and original/reformulated query caches; validate before paid preparation.
- Prepare missing assets explicitly; preserve validated caches and use one shared rewrite file for all Q methods.
- Audit model/tokenizer/TF-IDF/RRF contracts; record hardware, NumPy/BLAS thread settings and vector precision.
- Check that the E5+BM25 raw/original control exists before interpreting individual/composite improvements.
- Recheck missing raw/original-query caches, extra paper encoders and UIT-ViQuAD assets; do not replace a blocked method.
- Inspect `process.json` / `make campaign-status`; after interruption, rerun the same command to resume query checkpoints. See [RUNBOOK](../../../../../RUNBOOK.md#31-three-plan-research-campaign-query-level-restart). Keep the kernel lock file and completed artifacts.

## Method conventions

Q = query reformulation; E = grounded extraction; A = grounded anchors; M = four-model fusion.
Without M, improvements use E5. With M, E5/OpenAI/AITeamVN/Jina have weight 0.25 each.
BM25 always searches frozen raw documents. Alpha hybrids use dense/lexical 0.7/0.3;
extraction+anchors use 0.5/0.5. RRF constant 60, component depth 100.
Plan 2/3 control is `p1-e5-bm25`; do not select a new backbone using held-out test scores.

| Plan | Scope | Experiment items |
|---|---|---:|
| 1 | Nine representative controls × 10 datasets + 11 targeted published-winner runs | 101 |
| 2 | Q, E, A, M individually × 10 datasets | 40 |
| 3 | Six pairs, four triples and all four factors × 10 datasets | 110 |
| **Total** | **10 active datasets; retrieval only** | **251** |

## Plan 1 — Paper-method controls — 101 experiments

Raw corpus and original queries. The core nine methods run on all ten datasets.
Targeted TF-IDF/RRF/BGE-M3/EmbeddingGemma/Snowflake additions appear only on
their designated datasets. These are local paper-method controls until exact
paper sample/preprocessing parity is established.

### Table 10

#### CSConDa — 10 experiments

- [ ] `CSConDa/p1-bm25` — No dense encoder; raw; original query; BM25 / none. Evidence: _pending_.
- [ ] `CSConDa/p1-e5-dense` — E5; raw; original query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p1-e5-bm25` — E5; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p1-openai-dense` — OpenAI; raw; original query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p1-openai-bm25` — OpenAI; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p1-aiteamvn-dense` — AITeamVN; raw; original query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p1-aiteamvn-bm25` — AITeamVN; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p1-jina-dense` — Jina; raw; original query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p1-jina-bm25` — Jina; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p1-jina-tfidf-alpha` — Jina; raw; original query; TFIDF / alpha. Evidence: _pending_.

#### EduCoQA — 10 experiments

- [ ] `EduCoQA/p1-bm25` — No dense encoder; raw; original query; BM25 / none. Evidence: _pending_.
- [ ] `EduCoQA/p1-e5-dense` — E5; raw; original query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p1-e5-bm25` — E5; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p1-openai-dense` — OpenAI; raw; original query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p1-openai-bm25` — OpenAI; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p1-aiteamvn-dense` — AITeamVN; raw; original query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p1-aiteamvn-bm25` — AITeamVN; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p1-jina-dense` — Jina; raw; original query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p1-jina-bm25` — Jina; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p1-e5-tfidf-alpha` — E5; raw; original query; TFIDF / alpha. Evidence: _pending_.

#### VlogQA — 11 experiments

- [ ] `VlogQA/p1-bm25` — No dense encoder; raw; original query; BM25 / none. Evidence: _pending_.
- [ ] `VlogQA/p1-e5-dense` — E5; raw; original query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p1-e5-bm25` — E5; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p1-openai-dense` — OpenAI; raw; original query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p1-openai-bm25` — OpenAI; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p1-aiteamvn-dense` — AITeamVN; raw; original query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p1-aiteamvn-bm25` — AITeamVN; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p1-jina-dense` — Jina; raw; original query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p1-jina-bm25` — Jina; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p1-snowflake-bm25-alpha` — Snowflake; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p1-jina-bm25-rrf` — Jina; raw; original query; BM25 / rrf. Evidence: _pending_.

#### ViRe4MRC — 11 experiments

- [ ] `ViRe4MRC/p1-bm25` — No dense encoder; raw; original query; BM25 / none. Evidence: _pending_.
- [ ] `ViRe4MRC/p1-e5-dense` — E5; raw; original query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p1-e5-bm25` — E5; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p1-openai-dense` — OpenAI; raw; original query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p1-openai-bm25` — OpenAI; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p1-aiteamvn-dense` — AITeamVN; raw; original query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p1-aiteamvn-bm25` — AITeamVN; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p1-jina-dense` — Jina; raw; original query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p1-jina-bm25` — Jina; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p1-bge-m3-bm25-alpha` — BGE-M3; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p1-aiteamvn-bm25-rrf` — AITeamVN; raw; original query; BM25 / rrf. Evidence: _pending_.

### Table 11

#### ViRHE4QA — 9 experiments

- [ ] `ViRHE4QA/p1-bm25` — No dense encoder; raw; original query; BM25 / none. Evidence: _pending_.
- [ ] `ViRHE4QA/p1-e5-dense` — E5; raw; original query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p1-e5-bm25` — E5; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p1-openai-dense` — OpenAI; raw; original query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p1-openai-bm25` — OpenAI; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p1-aiteamvn-dense` — AITeamVN; raw; original query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p1-aiteamvn-bm25` — AITeamVN; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p1-jina-dense` — Jina; raw; original query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p1-jina-bm25` — Jina; raw; original query; BM25 / alpha. Evidence: _pending_.

#### ALQAC — 11 experiments

- [ ] `ALQAC/p1-bm25` — No dense encoder; raw; original query; BM25 / none. Evidence: _pending_.
- [ ] `ALQAC/p1-e5-dense` — E5; raw; original query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p1-e5-bm25` — E5; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p1-openai-dense` — OpenAI; raw; original query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p1-openai-bm25` — OpenAI; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p1-aiteamvn-dense` — AITeamVN; raw; original query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p1-aiteamvn-bm25` — AITeamVN; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p1-jina-dense` — Jina; raw; original query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p1-jina-bm25` — Jina; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p1-bge-m3-bm25-alpha` — BGE-M3; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p1-embeddinggemma-bm25-alpha` — EmbeddingGemma; raw; original query; BM25 / alpha. Evidence: _pending_.

#### ZaloLegalQA — 10 experiments

- [ ] `ZaloLegalQA/p1-bm25` — No dense encoder; raw; original query; BM25 / none. Evidence: _pending_.
- [ ] `ZaloLegalQA/p1-e5-dense` — E5; raw; original query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p1-e5-bm25` — E5; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p1-openai-dense` — OpenAI; raw; original query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p1-openai-bm25` — OpenAI; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p1-aiteamvn-dense` — AITeamVN; raw; original query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p1-aiteamvn-bm25` — AITeamVN; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p1-jina-dense` — Jina; raw; original query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p1-jina-bm25` — Jina; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p1-jina-tfidf-alpha` — Jina; raw; original query; TFIDF / alpha. Evidence: _pending_.

#### ViNewsQA — 9 experiments

- [ ] `ViNewsQA/p1-bm25` — No dense encoder; raw; original query; BM25 / none. Evidence: _pending_.
- [ ] `ViNewsQA/p1-e5-dense` — E5; raw; original query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p1-e5-bm25` — E5; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p1-openai-dense` — OpenAI; raw; original query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p1-openai-bm25` — OpenAI; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p1-aiteamvn-dense` — AITeamVN; raw; original query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p1-aiteamvn-bm25` — AITeamVN; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p1-jina-dense` — Jina; raw; original query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p1-jina-bm25` — Jina; raw; original query; BM25 / alpha. Evidence: _pending_.

#### ViMedAQA — 11 experiments

- [ ] `ViMedAQA/p1-bm25` — No dense encoder; raw; original query; BM25 / none. Evidence: _pending_.
- [ ] `ViMedAQA/p1-e5-dense` — E5; raw; original query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p1-e5-bm25` — E5; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p1-openai-dense` — OpenAI; raw; original query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p1-openai-bm25` — OpenAI; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p1-aiteamvn-dense` — AITeamVN; raw; original query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p1-aiteamvn-bm25` — AITeamVN; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p1-jina-dense` — Jina; raw; original query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p1-jina-bm25` — Jina; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p1-embeddinggemma-bm25-alpha` — EmbeddingGemma; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p1-embeddinggemma-tfidf-alpha` — EmbeddingGemma; raw; original query; TFIDF / alpha. Evidence: _pending_.

#### UIT-ViQuAD — 9 experiments

- [ ] `UIT-ViQuAD/p1-bm25` — No dense encoder; raw; original query; BM25 / none. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p1-e5-dense` — E5; raw; original query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p1-e5-bm25` — E5; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p1-openai-dense` — OpenAI; raw; original query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p1-openai-bm25` — OpenAI; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p1-aiteamvn-dense` — AITeamVN; raw; original query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p1-aiteamvn-bm25` — AITeamVN; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p1-jina-dense` — Jina; raw; original query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p1-jina-bm25` — Jina; raw; original query; BM25 / alpha. Evidence: _pending_.

## Plan 2 — Individual improvements — 40 experiments

Enable one improvement at a time against the fixed raw/original E5+BM25 control.

### Table 10

#### CSConDa — 4 experiments

- [ ] `CSConDa/p2-q` — E5; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p2-e` — E5; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p2-a` — E5; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p2-m` — E5 + OpenAI + AITeamVN + Jina; raw; original query; BM25 / alpha. Evidence: _pending_.

#### EduCoQA — 4 experiments

- [ ] `EduCoQA/p2-q` — E5; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p2-e` — E5; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p2-a` — E5; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p2-m` — E5 + OpenAI + AITeamVN + Jina; raw; original query; BM25 / alpha. Evidence: _pending_.

#### VlogQA — 4 experiments

- [ ] `VlogQA/p2-q` — E5; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p2-e` — E5; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p2-a` — E5; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p2-m` — E5 + OpenAI + AITeamVN + Jina; raw; original query; BM25 / alpha. Evidence: _pending_.

#### ViRe4MRC — 4 experiments

- [ ] `ViRe4MRC/p2-q` — E5; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p2-e` — E5; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p2-a` — E5; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p2-m` — E5 + OpenAI + AITeamVN + Jina; raw; original query; BM25 / alpha. Evidence: _pending_.

### Table 11

#### ViRHE4QA — 4 experiments

- [ ] `ViRHE4QA/p2-q` — E5; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p2-e` — E5; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p2-a` — E5; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p2-m` — E5 + OpenAI + AITeamVN + Jina; raw; original query; BM25 / alpha. Evidence: _pending_.

#### ALQAC — 4 experiments

- [ ] `ALQAC/p2-q` — E5; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p2-e` — E5; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p2-a` — E5; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p2-m` — E5 + OpenAI + AITeamVN + Jina; raw; original query; BM25 / alpha. Evidence: _pending_.

#### ZaloLegalQA — 4 experiments

- [ ] `ZaloLegalQA/p2-q` — E5; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p2-e` — E5; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p2-a` — E5; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p2-m` — E5 + OpenAI + AITeamVN + Jina; raw; original query; BM25 / alpha. Evidence: _pending_.

#### ViNewsQA — 4 experiments

- [ ] `ViNewsQA/p2-q` — E5; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p2-e` — E5; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p2-a` — E5; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p2-m` — E5 + OpenAI + AITeamVN + Jina; raw; original query; BM25 / alpha. Evidence: _pending_.

#### ViMedAQA — 4 experiments

- [ ] `ViMedAQA/p2-q` — E5; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p2-e` — E5; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p2-a` — E5; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p2-m` — E5 + OpenAI + AITeamVN + Jina; raw; original query; BM25 / alpha. Evidence: _pending_.

#### UIT-ViQuAD — 4 experiments

- [ ] `UIT-ViQuAD/p2-q` — E5; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p2-e` — E5; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p2-a` — E5; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p2-m` — E5 + OpenAI + AITeamVN + Jina; raw; original query; BM25 / alpha. Evidence: _pending_.

## Plan 3 — Combined improvements — 110 experiments

Run QE, QA, QM, EA, EM, AM, QEA, QEM, QAM, EAM and QEAM.
The QEAM row is primary transformed retrieval before rerank; it remains RETRIEVAL_ONLY.

### Table 10

#### CSConDa — 11 experiments

- [ ] `CSConDa/p3-q-e` — E5; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-q-a` — E5; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-q-m` — E5 + OpenAI + AITeamVN + Jina; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-e-a` — E5; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-e-m` — E5 + OpenAI + AITeamVN + Jina; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-a-m` — E5 + OpenAI + AITeamVN + Jina; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-q-e-a` — E5; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-q-e-m` — E5 + OpenAI + AITeamVN + Jina; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-q-a-m` — E5 + OpenAI + AITeamVN + Jina; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-e-a-m` — E5 + OpenAI + AITeamVN + Jina; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-q-e-a-m` — E5 + OpenAI + AITeamVN + Jina; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.

#### EduCoQA — 11 experiments

- [ ] `EduCoQA/p3-q-e` — E5; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-q-a` — E5; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-q-m` — E5 + OpenAI + AITeamVN + Jina; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-e-a` — E5; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-e-m` — E5 + OpenAI + AITeamVN + Jina; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-a-m` — E5 + OpenAI + AITeamVN + Jina; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-q-e-a` — E5; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-q-e-m` — E5 + OpenAI + AITeamVN + Jina; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-q-a-m` — E5 + OpenAI + AITeamVN + Jina; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-e-a-m` — E5 + OpenAI + AITeamVN + Jina; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-q-e-a-m` — E5 + OpenAI + AITeamVN + Jina; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.

#### VlogQA — 11 experiments

- [ ] `VlogQA/p3-q-e` — E5; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-q-a` — E5; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-q-m` — E5 + OpenAI + AITeamVN + Jina; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-e-a` — E5; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-e-m` — E5 + OpenAI + AITeamVN + Jina; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-a-m` — E5 + OpenAI + AITeamVN + Jina; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-q-e-a` — E5; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-q-e-m` — E5 + OpenAI + AITeamVN + Jina; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-q-a-m` — E5 + OpenAI + AITeamVN + Jina; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-e-a-m` — E5 + OpenAI + AITeamVN + Jina; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-q-e-a-m` — E5 + OpenAI + AITeamVN + Jina; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.

#### ViRe4MRC — 11 experiments

- [ ] `ViRe4MRC/p3-q-e` — E5; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-q-a` — E5; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-q-m` — E5 + OpenAI + AITeamVN + Jina; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e-a` — E5; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e-m` — E5 + OpenAI + AITeamVN + Jina; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-a-m` — E5 + OpenAI + AITeamVN + Jina; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-q-e-a` — E5; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-q-e-m` — E5 + OpenAI + AITeamVN + Jina; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-q-a-m` — E5 + OpenAI + AITeamVN + Jina; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e-a-m` — E5 + OpenAI + AITeamVN + Jina; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-q-e-a-m` — E5 + OpenAI + AITeamVN + Jina; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.

### Table 11

#### ViRHE4QA — 11 experiments

- [ ] `ViRHE4QA/p3-q-e` — E5; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-q-a` — E5; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-q-m` — E5 + OpenAI + AITeamVN + Jina; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e-a` — E5; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e-m` — E5 + OpenAI + AITeamVN + Jina; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-a-m` — E5 + OpenAI + AITeamVN + Jina; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-q-e-a` — E5; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-q-e-m` — E5 + OpenAI + AITeamVN + Jina; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-q-a-m` — E5 + OpenAI + AITeamVN + Jina; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e-a-m` — E5 + OpenAI + AITeamVN + Jina; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-q-e-a-m` — E5 + OpenAI + AITeamVN + Jina; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.

#### ALQAC — 11 experiments

- [ ] `ALQAC/p3-q-e` — E5; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-q-a` — E5; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-q-m` — E5 + OpenAI + AITeamVN + Jina; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-e-a` — E5; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-e-m` — E5 + OpenAI + AITeamVN + Jina; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-a-m` — E5 + OpenAI + AITeamVN + Jina; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-q-e-a` — E5; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-q-e-m` — E5 + OpenAI + AITeamVN + Jina; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-q-a-m` — E5 + OpenAI + AITeamVN + Jina; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-e-a-m` — E5 + OpenAI + AITeamVN + Jina; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-q-e-a-m` — E5 + OpenAI + AITeamVN + Jina; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.

#### ZaloLegalQA — 11 experiments

- [ ] `ZaloLegalQA/p3-q-e` — E5; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-q-a` — E5; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-q-m` — E5 + OpenAI + AITeamVN + Jina; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e-a` — E5; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e-m` — E5 + OpenAI + AITeamVN + Jina; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-a-m` — E5 + OpenAI + AITeamVN + Jina; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-q-e-a` — E5; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-q-e-m` — E5 + OpenAI + AITeamVN + Jina; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-q-a-m` — E5 + OpenAI + AITeamVN + Jina; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e-a-m` — E5 + OpenAI + AITeamVN + Jina; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-q-e-a-m` — E5 + OpenAI + AITeamVN + Jina; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.

#### ViNewsQA — 11 experiments

- [ ] `ViNewsQA/p3-q-e` — E5; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-q-a` — E5; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-q-m` — E5 + OpenAI + AITeamVN + Jina; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e-a` — E5; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e-m` — E5 + OpenAI + AITeamVN + Jina; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-a-m` — E5 + OpenAI + AITeamVN + Jina; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-q-e-a` — E5; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-q-e-m` — E5 + OpenAI + AITeamVN + Jina; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-q-a-m` — E5 + OpenAI + AITeamVN + Jina; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e-a-m` — E5 + OpenAI + AITeamVN + Jina; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-q-e-a-m` — E5 + OpenAI + AITeamVN + Jina; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.

#### ViMedAQA — 11 experiments

- [ ] `ViMedAQA/p3-q-e` — E5; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-q-a` — E5; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-q-m` — E5 + OpenAI + AITeamVN + Jina; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e-a` — E5; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e-m` — E5 + OpenAI + AITeamVN + Jina; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-a-m` — E5 + OpenAI + AITeamVN + Jina; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-q-e-a` — E5; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-q-e-m` — E5 + OpenAI + AITeamVN + Jina; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-q-a-m` — E5 + OpenAI + AITeamVN + Jina; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e-a-m` — E5 + OpenAI + AITeamVN + Jina; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-q-e-a-m` — E5 + OpenAI + AITeamVN + Jina; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.

#### UIT-ViQuAD — 11 experiments

- [ ] `UIT-ViQuAD/p3-q-e` — E5; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-q-a` — E5; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-q-m` — E5 + OpenAI + AITeamVN + Jina; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e-a` — E5; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e-m` — E5 + OpenAI + AITeamVN + Jina; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-a-m` — E5 + OpenAI + AITeamVN + Jina; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-q-e-a` — E5; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-q-e-m` — E5 + OpenAI + AITeamVN + Jina; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-q-a-m` — E5 + OpenAI + AITeamVN + Jina; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e-a-m` — E5 + OpenAI + AITeamVN + Jina; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-q-e-a-m` — E5 + OpenAI + AITeamVN + Jina; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.

## After the three plans

- Regenerate campaign summaries and inspect required files/hashes; preserve every missing/blocked/invalid row.
- Report metrics per dataset and protocol group; do not average incompatible datasets or blend historical runs.
- Measure offline preparation wall time, usage and cache reuse from producer stages separately.
- Use a separately declared and budgeted live-query lane for encoding/reformulation latency; unmeasured values stay null.
- Add paired comparisons for predeclared contrasts on the same original qids; keep 10,000 bootstrap samples and seed 42.
- Keep any change to scope, bindings, code/environment or weights in a new campaign ID.

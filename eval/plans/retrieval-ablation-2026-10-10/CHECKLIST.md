# Experiment checklist — complete retrieval cross-product

Campaign: `retrieval-ablation-2026-10-10-v3`. Matrix: `cross-product-v3`.
**PLANNED: 4,231 unchecked dataset/method items; no production completion is inferred.**

Sources: [design](README.md), [execution inventory](methods.csv), [core coverage](coverage.csv).

## Completion and resume

Check a row only after validating its attempt's successful execution status, artifact, metrics,
timing, latency samples, ranks, usage, input/output hashes and query provenance. Record the
validated attempt path. Keep blocked/failed/interrupted rows unchecked; missing scores are not zero.
`process.json`, `execution.log.jsonl` and per-attempt `checkpoint.sqlite` retain progress.
Rerun the same command with unchanged bindings/code/environment to resume committed samples.
Keep `.writer.lock`; use `make campaign-status` to probe actual writer liveness.

All rows exclude reranking. BM25 always uses the frozen raw parent corpus and the same query
mode as dense retrieval. Dense/BM25 weights: 0.7/0.3; each selected model/representation has
equal weight. Explicit raw+transformed channels are declared experiments, never raw fallback.
Cached search excludes live inference, checkpoint IO and interruption gaps. Quality completion
does not certify Full Solution, live latency or offline producer-cost measurement.

## Coverage and reuse

Per dataset: 15 non-empty model subsets × 7 non-empty representation subsets × 2 query modes
× 2 retrieval lanes = 420 dense cells, plus BM25-only original/reformulated = 422 core cells.
Plan 2's independent single-model/single-representation grid has 48 cells: eight raw/original
cells reuse the exact Plan 1 dense/hybrid controls. Plan 2 therefore executes 40 additional
dense cells plus one reformulated BM25-only control. These references are explicit in coverage.csv.

| Plan | Items |
|---|---:|
| 1 — paper controls | 101 |
| 2 — independent branches | 410 |
| 3 — model/representation combinations | 3,720 |
| Total | 4,231 |

## Plan 1 — paper-method controls — 101 experiments

### Table 10

#### CSConDa — 10 experiments

##### No dense encoder

- [ ] `CSConDa/p1-bm25` — No dense encoder; raw; original query; BM25 / none. Evidence: _pending_.
##### E5

- [ ] `CSConDa/p1-e5-dense` — E5; raw; original query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p1-e5-bm25` — E5; raw; original query; BM25 / alpha. Evidence: _pending_.
##### OpenAI

- [ ] `CSConDa/p1-openai-dense` — OpenAI; raw; original query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p1-openai-bm25` — OpenAI; raw; original query; BM25 / alpha. Evidence: _pending_.
##### AITeamVN

- [ ] `CSConDa/p1-aiteamvn-dense` — AITeamVN; raw; original query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p1-aiteamvn-bm25` — AITeamVN; raw; original query; BM25 / alpha. Evidence: _pending_.
##### Jina

- [ ] `CSConDa/p1-jina-dense` — Jina; raw; original query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p1-jina-bm25` — Jina; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p1-jina-tfidf-alpha` — Jina; raw; original query; TFIDF / alpha. Evidence: _pending_.

#### EduCoQA — 10 experiments

##### No dense encoder

- [ ] `EduCoQA/p1-bm25` — No dense encoder; raw; original query; BM25 / none. Evidence: _pending_.
##### E5

- [ ] `EduCoQA/p1-e5-dense` — E5; raw; original query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p1-e5-bm25` — E5; raw; original query; BM25 / alpha. Evidence: _pending_.
##### OpenAI

- [ ] `EduCoQA/p1-openai-dense` — OpenAI; raw; original query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p1-openai-bm25` — OpenAI; raw; original query; BM25 / alpha. Evidence: _pending_.
##### AITeamVN

- [ ] `EduCoQA/p1-aiteamvn-dense` — AITeamVN; raw; original query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p1-aiteamvn-bm25` — AITeamVN; raw; original query; BM25 / alpha. Evidence: _pending_.
##### Jina

- [ ] `EduCoQA/p1-jina-dense` — Jina; raw; original query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p1-jina-bm25` — Jina; raw; original query; BM25 / alpha. Evidence: _pending_.
##### E5

- [ ] `EduCoQA/p1-e5-tfidf-alpha` — E5; raw; original query; TFIDF / alpha. Evidence: _pending_.

#### VlogQA — 11 experiments

##### No dense encoder

- [ ] `VlogQA/p1-bm25` — No dense encoder; raw; original query; BM25 / none. Evidence: _pending_.
##### E5

- [ ] `VlogQA/p1-e5-dense` — E5; raw; original query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p1-e5-bm25` — E5; raw; original query; BM25 / alpha. Evidence: _pending_.
##### OpenAI

- [ ] `VlogQA/p1-openai-dense` — OpenAI; raw; original query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p1-openai-bm25` — OpenAI; raw; original query; BM25 / alpha. Evidence: _pending_.
##### AITeamVN

- [ ] `VlogQA/p1-aiteamvn-dense` — AITeamVN; raw; original query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p1-aiteamvn-bm25` — AITeamVN; raw; original query; BM25 / alpha. Evidence: _pending_.
##### Jina

- [ ] `VlogQA/p1-jina-dense` — Jina; raw; original query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p1-jina-bm25` — Jina; raw; original query; BM25 / alpha. Evidence: _pending_.
##### snowflake

- [ ] `VlogQA/p1-snowflake-bm25-alpha` — snowflake; raw; original query; BM25 / alpha. Evidence: _pending_.
##### Jina

- [ ] `VlogQA/p1-jina-bm25-rrf` — Jina; raw; original query; BM25 / rrf. Evidence: _pending_.

#### ViRe4MRC — 11 experiments

##### No dense encoder

- [ ] `ViRe4MRC/p1-bm25` — No dense encoder; raw; original query; BM25 / none. Evidence: _pending_.
##### E5

- [ ] `ViRe4MRC/p1-e5-dense` — E5; raw; original query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p1-e5-bm25` — E5; raw; original query; BM25 / alpha. Evidence: _pending_.
##### OpenAI

- [ ] `ViRe4MRC/p1-openai-dense` — OpenAI; raw; original query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p1-openai-bm25` — OpenAI; raw; original query; BM25 / alpha. Evidence: _pending_.
##### AITeamVN

- [ ] `ViRe4MRC/p1-aiteamvn-dense` — AITeamVN; raw; original query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p1-aiteamvn-bm25` — AITeamVN; raw; original query; BM25 / alpha. Evidence: _pending_.
##### Jina

- [ ] `ViRe4MRC/p1-jina-dense` — Jina; raw; original query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p1-jina-bm25` — Jina; raw; original query; BM25 / alpha. Evidence: _pending_.
##### bge-m3

- [ ] `ViRe4MRC/p1-bge-m3-bm25-alpha` — bge-m3; raw; original query; BM25 / alpha. Evidence: _pending_.
##### AITeamVN

- [ ] `ViRe4MRC/p1-aiteamvn-bm25-rrf` — AITeamVN; raw; original query; BM25 / rrf. Evidence: _pending_.

### Table 11

#### ViRHE4QA — 9 experiments

##### No dense encoder

- [ ] `ViRHE4QA/p1-bm25` — No dense encoder; raw; original query; BM25 / none. Evidence: _pending_.
##### E5

- [ ] `ViRHE4QA/p1-e5-dense` — E5; raw; original query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p1-e5-bm25` — E5; raw; original query; BM25 / alpha. Evidence: _pending_.
##### OpenAI

- [ ] `ViRHE4QA/p1-openai-dense` — OpenAI; raw; original query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p1-openai-bm25` — OpenAI; raw; original query; BM25 / alpha. Evidence: _pending_.
##### AITeamVN

- [ ] `ViRHE4QA/p1-aiteamvn-dense` — AITeamVN; raw; original query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p1-aiteamvn-bm25` — AITeamVN; raw; original query; BM25 / alpha. Evidence: _pending_.
##### Jina

- [ ] `ViRHE4QA/p1-jina-dense` — Jina; raw; original query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p1-jina-bm25` — Jina; raw; original query; BM25 / alpha. Evidence: _pending_.

#### ALQAC — 11 experiments

##### No dense encoder

- [ ] `ALQAC/p1-bm25` — No dense encoder; raw; original query; BM25 / none. Evidence: _pending_.
##### E5

- [ ] `ALQAC/p1-e5-dense` — E5; raw; original query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p1-e5-bm25` — E5; raw; original query; BM25 / alpha. Evidence: _pending_.
##### OpenAI

- [ ] `ALQAC/p1-openai-dense` — OpenAI; raw; original query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p1-openai-bm25` — OpenAI; raw; original query; BM25 / alpha. Evidence: _pending_.
##### AITeamVN

- [ ] `ALQAC/p1-aiteamvn-dense` — AITeamVN; raw; original query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p1-aiteamvn-bm25` — AITeamVN; raw; original query; BM25 / alpha. Evidence: _pending_.
##### Jina

- [ ] `ALQAC/p1-jina-dense` — Jina; raw; original query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p1-jina-bm25` — Jina; raw; original query; BM25 / alpha. Evidence: _pending_.
##### bge-m3

- [ ] `ALQAC/p1-bge-m3-bm25-alpha` — bge-m3; raw; original query; BM25 / alpha. Evidence: _pending_.
##### embeddinggemma

- [ ] `ALQAC/p1-embeddinggemma-bm25-alpha` — embeddinggemma; raw; original query; BM25 / alpha. Evidence: _pending_.

#### ZaloLegalQA — 10 experiments

##### No dense encoder

- [ ] `ZaloLegalQA/p1-bm25` — No dense encoder; raw; original query; BM25 / none. Evidence: _pending_.
##### E5

- [ ] `ZaloLegalQA/p1-e5-dense` — E5; raw; original query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p1-e5-bm25` — E5; raw; original query; BM25 / alpha. Evidence: _pending_.
##### OpenAI

- [ ] `ZaloLegalQA/p1-openai-dense` — OpenAI; raw; original query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p1-openai-bm25` — OpenAI; raw; original query; BM25 / alpha. Evidence: _pending_.
##### AITeamVN

- [ ] `ZaloLegalQA/p1-aiteamvn-dense` — AITeamVN; raw; original query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p1-aiteamvn-bm25` — AITeamVN; raw; original query; BM25 / alpha. Evidence: _pending_.
##### Jina

- [ ] `ZaloLegalQA/p1-jina-dense` — Jina; raw; original query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p1-jina-bm25` — Jina; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p1-jina-tfidf-alpha` — Jina; raw; original query; TFIDF / alpha. Evidence: _pending_.

#### ViNewsQA — 9 experiments

##### No dense encoder

- [ ] `ViNewsQA/p1-bm25` — No dense encoder; raw; original query; BM25 / none. Evidence: _pending_.
##### E5

- [ ] `ViNewsQA/p1-e5-dense` — E5; raw; original query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p1-e5-bm25` — E5; raw; original query; BM25 / alpha. Evidence: _pending_.
##### OpenAI

- [ ] `ViNewsQA/p1-openai-dense` — OpenAI; raw; original query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p1-openai-bm25` — OpenAI; raw; original query; BM25 / alpha. Evidence: _pending_.
##### AITeamVN

- [ ] `ViNewsQA/p1-aiteamvn-dense` — AITeamVN; raw; original query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p1-aiteamvn-bm25` — AITeamVN; raw; original query; BM25 / alpha. Evidence: _pending_.
##### Jina

- [ ] `ViNewsQA/p1-jina-dense` — Jina; raw; original query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p1-jina-bm25` — Jina; raw; original query; BM25 / alpha. Evidence: _pending_.

#### ViMedAQA — 11 experiments

##### No dense encoder

- [ ] `ViMedAQA/p1-bm25` — No dense encoder; raw; original query; BM25 / none. Evidence: _pending_.
##### E5

- [ ] `ViMedAQA/p1-e5-dense` — E5; raw; original query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p1-e5-bm25` — E5; raw; original query; BM25 / alpha. Evidence: _pending_.
##### OpenAI

- [ ] `ViMedAQA/p1-openai-dense` — OpenAI; raw; original query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p1-openai-bm25` — OpenAI; raw; original query; BM25 / alpha. Evidence: _pending_.
##### AITeamVN

- [ ] `ViMedAQA/p1-aiteamvn-dense` — AITeamVN; raw; original query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p1-aiteamvn-bm25` — AITeamVN; raw; original query; BM25 / alpha. Evidence: _pending_.
##### Jina

- [ ] `ViMedAQA/p1-jina-dense` — Jina; raw; original query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p1-jina-bm25` — Jina; raw; original query; BM25 / alpha. Evidence: _pending_.
##### embeddinggemma

- [ ] `ViMedAQA/p1-embeddinggemma-bm25-alpha` — embeddinggemma; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p1-embeddinggemma-tfidf-alpha` — embeddinggemma; raw; original query; TFIDF / alpha. Evidence: _pending_.

#### UIT-ViQuAD — 9 experiments

##### No dense encoder

- [ ] `UIT-ViQuAD/p1-bm25` — No dense encoder; raw; original query; BM25 / none. Evidence: _pending_.
##### E5

- [ ] `UIT-ViQuAD/p1-e5-dense` — E5; raw; original query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p1-e5-bm25` — E5; raw; original query; BM25 / alpha. Evidence: _pending_.
##### OpenAI

- [ ] `UIT-ViQuAD/p1-openai-dense` — OpenAI; raw; original query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p1-openai-bm25` — OpenAI; raw; original query; BM25 / alpha. Evidence: _pending_.
##### AITeamVN

- [ ] `UIT-ViQuAD/p1-aiteamvn-dense` — AITeamVN; raw; original query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p1-aiteamvn-bm25` — AITeamVN; raw; original query; BM25 / alpha. Evidence: _pending_.
##### Jina

- [ ] `UIT-ViQuAD/p1-jina-dense` — Jina; raw; original query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p1-jina-bm25` — Jina; raw; original query; BM25 / alpha. Evidence: _pending_.

## Plan 2 — independent branches — 410 experiments

### Table 10

#### CSConDa — 41 experiments

##### No dense encoder

- [ ] `CSConDa/p2-bm25-reformulated` — No dense encoder; raw; reformulated query; BM25 / none. Evidence: _pending_.
##### E5

- [ ] `CSConDa/p2-e5-raw-reformulated-dense` — E5; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p2-e5-raw-reformulated-bm25` — E5; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p2-e5-extraction-original-dense` — E5; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p2-e5-extraction-original-bm25` — E5; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p2-e5-extraction-reformulated-dense` — E5; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p2-e5-extraction-reformulated-bm25` — E5; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p2-e5-anchors-original-dense` — E5; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p2-e5-anchors-original-bm25` — E5; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p2-e5-anchors-reformulated-dense` — E5; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p2-e5-anchors-reformulated-bm25` — E5; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### OpenAI

- [ ] `CSConDa/p2-openai-raw-reformulated-dense` — OpenAI; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p2-openai-raw-reformulated-bm25` — OpenAI; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p2-openai-extraction-original-dense` — OpenAI; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p2-openai-extraction-original-bm25` — OpenAI; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p2-openai-extraction-reformulated-dense` — OpenAI; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p2-openai-extraction-reformulated-bm25` — OpenAI; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p2-openai-anchors-original-dense` — OpenAI; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p2-openai-anchors-original-bm25` — OpenAI; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p2-openai-anchors-reformulated-dense` — OpenAI; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p2-openai-anchors-reformulated-bm25` — OpenAI; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### AITeamVN

- [ ] `CSConDa/p2-aiteamvn-raw-reformulated-dense` — AITeamVN; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p2-aiteamvn-raw-reformulated-bm25` — AITeamVN; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p2-aiteamvn-extraction-original-dense` — AITeamVN; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p2-aiteamvn-extraction-original-bm25` — AITeamVN; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p2-aiteamvn-extraction-reformulated-dense` — AITeamVN; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p2-aiteamvn-extraction-reformulated-bm25` — AITeamVN; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p2-aiteamvn-anchors-original-dense` — AITeamVN; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p2-aiteamvn-anchors-original-bm25` — AITeamVN; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p2-aiteamvn-anchors-reformulated-dense` — AITeamVN; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p2-aiteamvn-anchors-reformulated-bm25` — AITeamVN; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### Jina

- [ ] `CSConDa/p2-jina-raw-reformulated-dense` — Jina; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p2-jina-raw-reformulated-bm25` — Jina; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p2-jina-extraction-original-dense` — Jina; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p2-jina-extraction-original-bm25` — Jina; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p2-jina-extraction-reformulated-dense` — Jina; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p2-jina-extraction-reformulated-bm25` — Jina; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p2-jina-anchors-original-dense` — Jina; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p2-jina-anchors-original-bm25` — Jina; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p2-jina-anchors-reformulated-dense` — Jina; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p2-jina-anchors-reformulated-bm25` — Jina; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.

#### EduCoQA — 41 experiments

##### No dense encoder

- [ ] `EduCoQA/p2-bm25-reformulated` — No dense encoder; raw; reformulated query; BM25 / none. Evidence: _pending_.
##### E5

- [ ] `EduCoQA/p2-e5-raw-reformulated-dense` — E5; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p2-e5-raw-reformulated-bm25` — E5; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p2-e5-extraction-original-dense` — E5; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p2-e5-extraction-original-bm25` — E5; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p2-e5-extraction-reformulated-dense` — E5; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p2-e5-extraction-reformulated-bm25` — E5; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p2-e5-anchors-original-dense` — E5; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p2-e5-anchors-original-bm25` — E5; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p2-e5-anchors-reformulated-dense` — E5; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p2-e5-anchors-reformulated-bm25` — E5; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### OpenAI

- [ ] `EduCoQA/p2-openai-raw-reformulated-dense` — OpenAI; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p2-openai-raw-reformulated-bm25` — OpenAI; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p2-openai-extraction-original-dense` — OpenAI; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p2-openai-extraction-original-bm25` — OpenAI; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p2-openai-extraction-reformulated-dense` — OpenAI; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p2-openai-extraction-reformulated-bm25` — OpenAI; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p2-openai-anchors-original-dense` — OpenAI; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p2-openai-anchors-original-bm25` — OpenAI; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p2-openai-anchors-reformulated-dense` — OpenAI; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p2-openai-anchors-reformulated-bm25` — OpenAI; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### AITeamVN

- [ ] `EduCoQA/p2-aiteamvn-raw-reformulated-dense` — AITeamVN; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p2-aiteamvn-raw-reformulated-bm25` — AITeamVN; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p2-aiteamvn-extraction-original-dense` — AITeamVN; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p2-aiteamvn-extraction-original-bm25` — AITeamVN; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p2-aiteamvn-extraction-reformulated-dense` — AITeamVN; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p2-aiteamvn-extraction-reformulated-bm25` — AITeamVN; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p2-aiteamvn-anchors-original-dense` — AITeamVN; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p2-aiteamvn-anchors-original-bm25` — AITeamVN; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p2-aiteamvn-anchors-reformulated-dense` — AITeamVN; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p2-aiteamvn-anchors-reformulated-bm25` — AITeamVN; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### Jina

- [ ] `EduCoQA/p2-jina-raw-reformulated-dense` — Jina; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p2-jina-raw-reformulated-bm25` — Jina; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p2-jina-extraction-original-dense` — Jina; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p2-jina-extraction-original-bm25` — Jina; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p2-jina-extraction-reformulated-dense` — Jina; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p2-jina-extraction-reformulated-bm25` — Jina; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p2-jina-anchors-original-dense` — Jina; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p2-jina-anchors-original-bm25` — Jina; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p2-jina-anchors-reformulated-dense` — Jina; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p2-jina-anchors-reformulated-bm25` — Jina; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.

#### VlogQA — 41 experiments

##### No dense encoder

- [ ] `VlogQA/p2-bm25-reformulated` — No dense encoder; raw; reformulated query; BM25 / none. Evidence: _pending_.
##### E5

- [ ] `VlogQA/p2-e5-raw-reformulated-dense` — E5; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p2-e5-raw-reformulated-bm25` — E5; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p2-e5-extraction-original-dense` — E5; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p2-e5-extraction-original-bm25` — E5; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p2-e5-extraction-reformulated-dense` — E5; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p2-e5-extraction-reformulated-bm25` — E5; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p2-e5-anchors-original-dense` — E5; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p2-e5-anchors-original-bm25` — E5; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p2-e5-anchors-reformulated-dense` — E5; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p2-e5-anchors-reformulated-bm25` — E5; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### OpenAI

- [ ] `VlogQA/p2-openai-raw-reformulated-dense` — OpenAI; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p2-openai-raw-reformulated-bm25` — OpenAI; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p2-openai-extraction-original-dense` — OpenAI; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p2-openai-extraction-original-bm25` — OpenAI; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p2-openai-extraction-reformulated-dense` — OpenAI; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p2-openai-extraction-reformulated-bm25` — OpenAI; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p2-openai-anchors-original-dense` — OpenAI; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p2-openai-anchors-original-bm25` — OpenAI; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p2-openai-anchors-reformulated-dense` — OpenAI; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p2-openai-anchors-reformulated-bm25` — OpenAI; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### AITeamVN

- [ ] `VlogQA/p2-aiteamvn-raw-reformulated-dense` — AITeamVN; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p2-aiteamvn-raw-reformulated-bm25` — AITeamVN; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p2-aiteamvn-extraction-original-dense` — AITeamVN; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p2-aiteamvn-extraction-original-bm25` — AITeamVN; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p2-aiteamvn-extraction-reformulated-dense` — AITeamVN; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p2-aiteamvn-extraction-reformulated-bm25` — AITeamVN; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p2-aiteamvn-anchors-original-dense` — AITeamVN; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p2-aiteamvn-anchors-original-bm25` — AITeamVN; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p2-aiteamvn-anchors-reformulated-dense` — AITeamVN; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p2-aiteamvn-anchors-reformulated-bm25` — AITeamVN; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### Jina

- [ ] `VlogQA/p2-jina-raw-reformulated-dense` — Jina; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p2-jina-raw-reformulated-bm25` — Jina; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p2-jina-extraction-original-dense` — Jina; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p2-jina-extraction-original-bm25` — Jina; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p2-jina-extraction-reformulated-dense` — Jina; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p2-jina-extraction-reformulated-bm25` — Jina; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p2-jina-anchors-original-dense` — Jina; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p2-jina-anchors-original-bm25` — Jina; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p2-jina-anchors-reformulated-dense` — Jina; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p2-jina-anchors-reformulated-bm25` — Jina; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.

#### ViRe4MRC — 41 experiments

##### No dense encoder

- [ ] `ViRe4MRC/p2-bm25-reformulated` — No dense encoder; raw; reformulated query; BM25 / none. Evidence: _pending_.
##### E5

- [ ] `ViRe4MRC/p2-e5-raw-reformulated-dense` — E5; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p2-e5-raw-reformulated-bm25` — E5; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p2-e5-extraction-original-dense` — E5; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p2-e5-extraction-original-bm25` — E5; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p2-e5-extraction-reformulated-dense` — E5; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p2-e5-extraction-reformulated-bm25` — E5; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p2-e5-anchors-original-dense` — E5; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p2-e5-anchors-original-bm25` — E5; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p2-e5-anchors-reformulated-dense` — E5; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p2-e5-anchors-reformulated-bm25` — E5; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### OpenAI

- [ ] `ViRe4MRC/p2-openai-raw-reformulated-dense` — OpenAI; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p2-openai-raw-reformulated-bm25` — OpenAI; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p2-openai-extraction-original-dense` — OpenAI; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p2-openai-extraction-original-bm25` — OpenAI; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p2-openai-extraction-reformulated-dense` — OpenAI; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p2-openai-extraction-reformulated-bm25` — OpenAI; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p2-openai-anchors-original-dense` — OpenAI; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p2-openai-anchors-original-bm25` — OpenAI; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p2-openai-anchors-reformulated-dense` — OpenAI; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p2-openai-anchors-reformulated-bm25` — OpenAI; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### AITeamVN

- [ ] `ViRe4MRC/p2-aiteamvn-raw-reformulated-dense` — AITeamVN; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p2-aiteamvn-raw-reformulated-bm25` — AITeamVN; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p2-aiteamvn-extraction-original-dense` — AITeamVN; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p2-aiteamvn-extraction-original-bm25` — AITeamVN; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p2-aiteamvn-extraction-reformulated-dense` — AITeamVN; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p2-aiteamvn-extraction-reformulated-bm25` — AITeamVN; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p2-aiteamvn-anchors-original-dense` — AITeamVN; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p2-aiteamvn-anchors-original-bm25` — AITeamVN; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p2-aiteamvn-anchors-reformulated-dense` — AITeamVN; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p2-aiteamvn-anchors-reformulated-bm25` — AITeamVN; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### Jina

- [ ] `ViRe4MRC/p2-jina-raw-reformulated-dense` — Jina; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p2-jina-raw-reformulated-bm25` — Jina; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p2-jina-extraction-original-dense` — Jina; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p2-jina-extraction-original-bm25` — Jina; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p2-jina-extraction-reformulated-dense` — Jina; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p2-jina-extraction-reformulated-bm25` — Jina; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p2-jina-anchors-original-dense` — Jina; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p2-jina-anchors-original-bm25` — Jina; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p2-jina-anchors-reformulated-dense` — Jina; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p2-jina-anchors-reformulated-bm25` — Jina; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.

### Table 11

#### ViRHE4QA — 41 experiments

##### No dense encoder

- [ ] `ViRHE4QA/p2-bm25-reformulated` — No dense encoder; raw; reformulated query; BM25 / none. Evidence: _pending_.
##### E5

- [ ] `ViRHE4QA/p2-e5-raw-reformulated-dense` — E5; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p2-e5-raw-reformulated-bm25` — E5; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p2-e5-extraction-original-dense` — E5; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p2-e5-extraction-original-bm25` — E5; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p2-e5-extraction-reformulated-dense` — E5; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p2-e5-extraction-reformulated-bm25` — E5; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p2-e5-anchors-original-dense` — E5; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p2-e5-anchors-original-bm25` — E5; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p2-e5-anchors-reformulated-dense` — E5; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p2-e5-anchors-reformulated-bm25` — E5; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### OpenAI

- [ ] `ViRHE4QA/p2-openai-raw-reformulated-dense` — OpenAI; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p2-openai-raw-reformulated-bm25` — OpenAI; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p2-openai-extraction-original-dense` — OpenAI; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p2-openai-extraction-original-bm25` — OpenAI; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p2-openai-extraction-reformulated-dense` — OpenAI; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p2-openai-extraction-reformulated-bm25` — OpenAI; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p2-openai-anchors-original-dense` — OpenAI; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p2-openai-anchors-original-bm25` — OpenAI; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p2-openai-anchors-reformulated-dense` — OpenAI; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p2-openai-anchors-reformulated-bm25` — OpenAI; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### AITeamVN

- [ ] `ViRHE4QA/p2-aiteamvn-raw-reformulated-dense` — AITeamVN; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p2-aiteamvn-raw-reformulated-bm25` — AITeamVN; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p2-aiteamvn-extraction-original-dense` — AITeamVN; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p2-aiteamvn-extraction-original-bm25` — AITeamVN; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p2-aiteamvn-extraction-reformulated-dense` — AITeamVN; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p2-aiteamvn-extraction-reformulated-bm25` — AITeamVN; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p2-aiteamvn-anchors-original-dense` — AITeamVN; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p2-aiteamvn-anchors-original-bm25` — AITeamVN; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p2-aiteamvn-anchors-reformulated-dense` — AITeamVN; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p2-aiteamvn-anchors-reformulated-bm25` — AITeamVN; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### Jina

- [ ] `ViRHE4QA/p2-jina-raw-reformulated-dense` — Jina; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p2-jina-raw-reformulated-bm25` — Jina; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p2-jina-extraction-original-dense` — Jina; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p2-jina-extraction-original-bm25` — Jina; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p2-jina-extraction-reformulated-dense` — Jina; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p2-jina-extraction-reformulated-bm25` — Jina; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p2-jina-anchors-original-dense` — Jina; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p2-jina-anchors-original-bm25` — Jina; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p2-jina-anchors-reformulated-dense` — Jina; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p2-jina-anchors-reformulated-bm25` — Jina; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.

#### ALQAC — 41 experiments

##### No dense encoder

- [ ] `ALQAC/p2-bm25-reformulated` — No dense encoder; raw; reformulated query; BM25 / none. Evidence: _pending_.
##### E5

- [ ] `ALQAC/p2-e5-raw-reformulated-dense` — E5; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p2-e5-raw-reformulated-bm25` — E5; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p2-e5-extraction-original-dense` — E5; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p2-e5-extraction-original-bm25` — E5; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p2-e5-extraction-reformulated-dense` — E5; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p2-e5-extraction-reformulated-bm25` — E5; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p2-e5-anchors-original-dense` — E5; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p2-e5-anchors-original-bm25` — E5; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p2-e5-anchors-reformulated-dense` — E5; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p2-e5-anchors-reformulated-bm25` — E5; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### OpenAI

- [ ] `ALQAC/p2-openai-raw-reformulated-dense` — OpenAI; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p2-openai-raw-reformulated-bm25` — OpenAI; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p2-openai-extraction-original-dense` — OpenAI; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p2-openai-extraction-original-bm25` — OpenAI; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p2-openai-extraction-reformulated-dense` — OpenAI; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p2-openai-extraction-reformulated-bm25` — OpenAI; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p2-openai-anchors-original-dense` — OpenAI; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p2-openai-anchors-original-bm25` — OpenAI; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p2-openai-anchors-reformulated-dense` — OpenAI; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p2-openai-anchors-reformulated-bm25` — OpenAI; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### AITeamVN

- [ ] `ALQAC/p2-aiteamvn-raw-reformulated-dense` — AITeamVN; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p2-aiteamvn-raw-reformulated-bm25` — AITeamVN; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p2-aiteamvn-extraction-original-dense` — AITeamVN; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p2-aiteamvn-extraction-original-bm25` — AITeamVN; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p2-aiteamvn-extraction-reformulated-dense` — AITeamVN; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p2-aiteamvn-extraction-reformulated-bm25` — AITeamVN; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p2-aiteamvn-anchors-original-dense` — AITeamVN; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p2-aiteamvn-anchors-original-bm25` — AITeamVN; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p2-aiteamvn-anchors-reformulated-dense` — AITeamVN; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p2-aiteamvn-anchors-reformulated-bm25` — AITeamVN; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### Jina

- [ ] `ALQAC/p2-jina-raw-reformulated-dense` — Jina; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p2-jina-raw-reformulated-bm25` — Jina; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p2-jina-extraction-original-dense` — Jina; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p2-jina-extraction-original-bm25` — Jina; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p2-jina-extraction-reformulated-dense` — Jina; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p2-jina-extraction-reformulated-bm25` — Jina; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p2-jina-anchors-original-dense` — Jina; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p2-jina-anchors-original-bm25` — Jina; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p2-jina-anchors-reformulated-dense` — Jina; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p2-jina-anchors-reformulated-bm25` — Jina; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.

#### ZaloLegalQA — 41 experiments

##### No dense encoder

- [ ] `ZaloLegalQA/p2-bm25-reformulated` — No dense encoder; raw; reformulated query; BM25 / none. Evidence: _pending_.
##### E5

- [ ] `ZaloLegalQA/p2-e5-raw-reformulated-dense` — E5; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p2-e5-raw-reformulated-bm25` — E5; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p2-e5-extraction-original-dense` — E5; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p2-e5-extraction-original-bm25` — E5; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p2-e5-extraction-reformulated-dense` — E5; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p2-e5-extraction-reformulated-bm25` — E5; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p2-e5-anchors-original-dense` — E5; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p2-e5-anchors-original-bm25` — E5; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p2-e5-anchors-reformulated-dense` — E5; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p2-e5-anchors-reformulated-bm25` — E5; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### OpenAI

- [ ] `ZaloLegalQA/p2-openai-raw-reformulated-dense` — OpenAI; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p2-openai-raw-reformulated-bm25` — OpenAI; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p2-openai-extraction-original-dense` — OpenAI; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p2-openai-extraction-original-bm25` — OpenAI; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p2-openai-extraction-reformulated-dense` — OpenAI; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p2-openai-extraction-reformulated-bm25` — OpenAI; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p2-openai-anchors-original-dense` — OpenAI; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p2-openai-anchors-original-bm25` — OpenAI; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p2-openai-anchors-reformulated-dense` — OpenAI; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p2-openai-anchors-reformulated-bm25` — OpenAI; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### AITeamVN

- [ ] `ZaloLegalQA/p2-aiteamvn-raw-reformulated-dense` — AITeamVN; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p2-aiteamvn-raw-reformulated-bm25` — AITeamVN; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p2-aiteamvn-extraction-original-dense` — AITeamVN; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p2-aiteamvn-extraction-original-bm25` — AITeamVN; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p2-aiteamvn-extraction-reformulated-dense` — AITeamVN; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p2-aiteamvn-extraction-reformulated-bm25` — AITeamVN; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p2-aiteamvn-anchors-original-dense` — AITeamVN; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p2-aiteamvn-anchors-original-bm25` — AITeamVN; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p2-aiteamvn-anchors-reformulated-dense` — AITeamVN; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p2-aiteamvn-anchors-reformulated-bm25` — AITeamVN; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### Jina

- [ ] `ZaloLegalQA/p2-jina-raw-reformulated-dense` — Jina; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p2-jina-raw-reformulated-bm25` — Jina; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p2-jina-extraction-original-dense` — Jina; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p2-jina-extraction-original-bm25` — Jina; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p2-jina-extraction-reformulated-dense` — Jina; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p2-jina-extraction-reformulated-bm25` — Jina; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p2-jina-anchors-original-dense` — Jina; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p2-jina-anchors-original-bm25` — Jina; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p2-jina-anchors-reformulated-dense` — Jina; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p2-jina-anchors-reformulated-bm25` — Jina; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.

#### ViNewsQA — 41 experiments

##### No dense encoder

- [ ] `ViNewsQA/p2-bm25-reformulated` — No dense encoder; raw; reformulated query; BM25 / none. Evidence: _pending_.
##### E5

- [ ] `ViNewsQA/p2-e5-raw-reformulated-dense` — E5; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p2-e5-raw-reformulated-bm25` — E5; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p2-e5-extraction-original-dense` — E5; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p2-e5-extraction-original-bm25` — E5; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p2-e5-extraction-reformulated-dense` — E5; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p2-e5-extraction-reformulated-bm25` — E5; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p2-e5-anchors-original-dense` — E5; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p2-e5-anchors-original-bm25` — E5; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p2-e5-anchors-reformulated-dense` — E5; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p2-e5-anchors-reformulated-bm25` — E5; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### OpenAI

- [ ] `ViNewsQA/p2-openai-raw-reformulated-dense` — OpenAI; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p2-openai-raw-reformulated-bm25` — OpenAI; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p2-openai-extraction-original-dense` — OpenAI; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p2-openai-extraction-original-bm25` — OpenAI; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p2-openai-extraction-reformulated-dense` — OpenAI; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p2-openai-extraction-reformulated-bm25` — OpenAI; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p2-openai-anchors-original-dense` — OpenAI; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p2-openai-anchors-original-bm25` — OpenAI; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p2-openai-anchors-reformulated-dense` — OpenAI; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p2-openai-anchors-reformulated-bm25` — OpenAI; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### AITeamVN

- [ ] `ViNewsQA/p2-aiteamvn-raw-reformulated-dense` — AITeamVN; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p2-aiteamvn-raw-reformulated-bm25` — AITeamVN; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p2-aiteamvn-extraction-original-dense` — AITeamVN; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p2-aiteamvn-extraction-original-bm25` — AITeamVN; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p2-aiteamvn-extraction-reformulated-dense` — AITeamVN; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p2-aiteamvn-extraction-reformulated-bm25` — AITeamVN; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p2-aiteamvn-anchors-original-dense` — AITeamVN; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p2-aiteamvn-anchors-original-bm25` — AITeamVN; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p2-aiteamvn-anchors-reformulated-dense` — AITeamVN; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p2-aiteamvn-anchors-reformulated-bm25` — AITeamVN; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### Jina

- [ ] `ViNewsQA/p2-jina-raw-reformulated-dense` — Jina; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p2-jina-raw-reformulated-bm25` — Jina; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p2-jina-extraction-original-dense` — Jina; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p2-jina-extraction-original-bm25` — Jina; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p2-jina-extraction-reformulated-dense` — Jina; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p2-jina-extraction-reformulated-bm25` — Jina; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p2-jina-anchors-original-dense` — Jina; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p2-jina-anchors-original-bm25` — Jina; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p2-jina-anchors-reformulated-dense` — Jina; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p2-jina-anchors-reformulated-bm25` — Jina; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.

#### ViMedAQA — 41 experiments

##### No dense encoder

- [ ] `ViMedAQA/p2-bm25-reformulated` — No dense encoder; raw; reformulated query; BM25 / none. Evidence: _pending_.
##### E5

- [ ] `ViMedAQA/p2-e5-raw-reformulated-dense` — E5; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p2-e5-raw-reformulated-bm25` — E5; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p2-e5-extraction-original-dense` — E5; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p2-e5-extraction-original-bm25` — E5; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p2-e5-extraction-reformulated-dense` — E5; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p2-e5-extraction-reformulated-bm25` — E5; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p2-e5-anchors-original-dense` — E5; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p2-e5-anchors-original-bm25` — E5; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p2-e5-anchors-reformulated-dense` — E5; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p2-e5-anchors-reformulated-bm25` — E5; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### OpenAI

- [ ] `ViMedAQA/p2-openai-raw-reformulated-dense` — OpenAI; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p2-openai-raw-reformulated-bm25` — OpenAI; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p2-openai-extraction-original-dense` — OpenAI; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p2-openai-extraction-original-bm25` — OpenAI; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p2-openai-extraction-reformulated-dense` — OpenAI; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p2-openai-extraction-reformulated-bm25` — OpenAI; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p2-openai-anchors-original-dense` — OpenAI; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p2-openai-anchors-original-bm25` — OpenAI; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p2-openai-anchors-reformulated-dense` — OpenAI; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p2-openai-anchors-reformulated-bm25` — OpenAI; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### AITeamVN

- [ ] `ViMedAQA/p2-aiteamvn-raw-reformulated-dense` — AITeamVN; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p2-aiteamvn-raw-reformulated-bm25` — AITeamVN; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p2-aiteamvn-extraction-original-dense` — AITeamVN; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p2-aiteamvn-extraction-original-bm25` — AITeamVN; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p2-aiteamvn-extraction-reformulated-dense` — AITeamVN; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p2-aiteamvn-extraction-reformulated-bm25` — AITeamVN; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p2-aiteamvn-anchors-original-dense` — AITeamVN; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p2-aiteamvn-anchors-original-bm25` — AITeamVN; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p2-aiteamvn-anchors-reformulated-dense` — AITeamVN; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p2-aiteamvn-anchors-reformulated-bm25` — AITeamVN; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### Jina

- [ ] `ViMedAQA/p2-jina-raw-reformulated-dense` — Jina; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p2-jina-raw-reformulated-bm25` — Jina; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p2-jina-extraction-original-dense` — Jina; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p2-jina-extraction-original-bm25` — Jina; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p2-jina-extraction-reformulated-dense` — Jina; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p2-jina-extraction-reformulated-bm25` — Jina; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p2-jina-anchors-original-dense` — Jina; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p2-jina-anchors-original-bm25` — Jina; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p2-jina-anchors-reformulated-dense` — Jina; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p2-jina-anchors-reformulated-bm25` — Jina; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.

#### UIT-ViQuAD — 41 experiments

##### No dense encoder

- [ ] `UIT-ViQuAD/p2-bm25-reformulated` — No dense encoder; raw; reformulated query; BM25 / none. Evidence: _pending_.
##### E5

- [ ] `UIT-ViQuAD/p2-e5-raw-reformulated-dense` — E5; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p2-e5-raw-reformulated-bm25` — E5; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p2-e5-extraction-original-dense` — E5; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p2-e5-extraction-original-bm25` — E5; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p2-e5-extraction-reformulated-dense` — E5; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p2-e5-extraction-reformulated-bm25` — E5; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p2-e5-anchors-original-dense` — E5; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p2-e5-anchors-original-bm25` — E5; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p2-e5-anchors-reformulated-dense` — E5; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p2-e5-anchors-reformulated-bm25` — E5; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### OpenAI

- [ ] `UIT-ViQuAD/p2-openai-raw-reformulated-dense` — OpenAI; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p2-openai-raw-reformulated-bm25` — OpenAI; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p2-openai-extraction-original-dense` — OpenAI; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p2-openai-extraction-original-bm25` — OpenAI; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p2-openai-extraction-reformulated-dense` — OpenAI; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p2-openai-extraction-reformulated-bm25` — OpenAI; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p2-openai-anchors-original-dense` — OpenAI; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p2-openai-anchors-original-bm25` — OpenAI; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p2-openai-anchors-reformulated-dense` — OpenAI; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p2-openai-anchors-reformulated-bm25` — OpenAI; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### AITeamVN

- [ ] `UIT-ViQuAD/p2-aiteamvn-raw-reformulated-dense` — AITeamVN; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p2-aiteamvn-raw-reformulated-bm25` — AITeamVN; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p2-aiteamvn-extraction-original-dense` — AITeamVN; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p2-aiteamvn-extraction-original-bm25` — AITeamVN; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p2-aiteamvn-extraction-reformulated-dense` — AITeamVN; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p2-aiteamvn-extraction-reformulated-bm25` — AITeamVN; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p2-aiteamvn-anchors-original-dense` — AITeamVN; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p2-aiteamvn-anchors-original-bm25` — AITeamVN; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p2-aiteamvn-anchors-reformulated-dense` — AITeamVN; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p2-aiteamvn-anchors-reformulated-bm25` — AITeamVN; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### Jina

- [ ] `UIT-ViQuAD/p2-jina-raw-reformulated-dense` — Jina; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p2-jina-raw-reformulated-bm25` — Jina; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p2-jina-extraction-original-dense` — Jina; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p2-jina-extraction-original-bm25` — Jina; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p2-jina-extraction-reformulated-dense` — Jina; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p2-jina-extraction-reformulated-bm25` — Jina; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p2-jina-anchors-original-dense` — Jina; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p2-jina-anchors-original-bm25` — Jina; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p2-jina-anchors-reformulated-dense` — Jina; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p2-jina-anchors-reformulated-bm25` — Jina; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.

## Plan 3 — complete combinations — 3,720 experiments

### Table 10

#### CSConDa — 372 experiments

##### E5

- [ ] `CSConDa/p3-e5-raw-extraction-original-dense` — E5; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-raw-extraction-original-bm25` — E5; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-raw-extraction-reformulated-dense` — E5; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-raw-extraction-reformulated-bm25` — E5; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-raw-anchors-original-dense` — E5; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-raw-anchors-original-bm25` — E5; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-raw-anchors-reformulated-dense` — E5; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-raw-anchors-reformulated-bm25` — E5; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-extraction-anchors-original-dense` — E5; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-extraction-anchors-original-bm25` — E5; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-extraction-anchors-reformulated-dense` — E5; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-extraction-anchors-reformulated-bm25` — E5; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-raw-extraction-anchors-original-dense` — E5; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-raw-extraction-anchors-original-bm25` — E5; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-raw-extraction-anchors-reformulated-dense` — E5; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-raw-extraction-anchors-reformulated-bm25` — E5; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### OpenAI

- [ ] `CSConDa/p3-openai-raw-extraction-original-dense` — OpenAI; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-openai-raw-extraction-original-bm25` — OpenAI; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-openai-raw-extraction-reformulated-dense` — OpenAI; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-openai-raw-extraction-reformulated-bm25` — OpenAI; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-openai-raw-anchors-original-dense` — OpenAI; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-openai-raw-anchors-original-bm25` — OpenAI; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-openai-raw-anchors-reformulated-dense` — OpenAI; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-openai-raw-anchors-reformulated-bm25` — OpenAI; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-openai-extraction-anchors-original-dense` — OpenAI; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-openai-extraction-anchors-original-bm25` — OpenAI; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-openai-extraction-anchors-reformulated-dense` — OpenAI; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-openai-extraction-anchors-reformulated-bm25` — OpenAI; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-openai-raw-extraction-anchors-original-dense` — OpenAI; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-openai-raw-extraction-anchors-original-bm25` — OpenAI; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-openai-raw-extraction-anchors-reformulated-dense` — OpenAI; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-openai-raw-extraction-anchors-reformulated-bm25` — OpenAI; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### AITeamVN

- [ ] `CSConDa/p3-aiteamvn-raw-extraction-original-dense` — AITeamVN; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-aiteamvn-raw-extraction-original-bm25` — AITeamVN; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-aiteamvn-raw-extraction-reformulated-dense` — AITeamVN; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-aiteamvn-raw-extraction-reformulated-bm25` — AITeamVN; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-aiteamvn-raw-anchors-original-dense` — AITeamVN; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-aiteamvn-raw-anchors-original-bm25` — AITeamVN; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-aiteamvn-raw-anchors-reformulated-dense` — AITeamVN; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-aiteamvn-raw-anchors-reformulated-bm25` — AITeamVN; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-aiteamvn-extraction-anchors-original-dense` — AITeamVN; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-aiteamvn-extraction-anchors-original-bm25` — AITeamVN; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-aiteamvn-extraction-anchors-reformulated-dense` — AITeamVN; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-aiteamvn-extraction-anchors-reformulated-bm25` — AITeamVN; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-aiteamvn-raw-extraction-anchors-original-dense` — AITeamVN; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-aiteamvn-raw-extraction-anchors-original-bm25` — AITeamVN; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-aiteamvn-raw-extraction-anchors-reformulated-dense` — AITeamVN; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-aiteamvn-raw-extraction-anchors-reformulated-bm25` — AITeamVN; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### Jina

- [ ] `CSConDa/p3-jina-raw-extraction-original-dense` — Jina; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-jina-raw-extraction-original-bm25` — Jina; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-jina-raw-extraction-reformulated-dense` — Jina; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-jina-raw-extraction-reformulated-bm25` — Jina; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-jina-raw-anchors-original-dense` — Jina; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-jina-raw-anchors-original-bm25` — Jina; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-jina-raw-anchors-reformulated-dense` — Jina; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-jina-raw-anchors-reformulated-bm25` — Jina; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-jina-extraction-anchors-original-dense` — Jina; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-jina-extraction-anchors-original-bm25` — Jina; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-jina-extraction-anchors-reformulated-dense` — Jina; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-jina-extraction-anchors-reformulated-bm25` — Jina; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-jina-raw-extraction-anchors-original-dense` — Jina; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-jina-raw-extraction-anchors-original-bm25` — Jina; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-jina-raw-extraction-anchors-reformulated-dense` — Jina; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-jina-raw-extraction-anchors-reformulated-bm25` — Jina; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### E5 + OpenAI

- [ ] `CSConDa/p3-e5-openai-raw-original-dense` — E5 + OpenAI; raw; original query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-openai-raw-original-bm25` — E5 + OpenAI; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-openai-raw-reformulated-dense` — E5 + OpenAI; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-openai-raw-reformulated-bm25` — E5 + OpenAI; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-openai-extraction-original-dense` — E5 + OpenAI; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-openai-extraction-original-bm25` — E5 + OpenAI; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-openai-extraction-reformulated-dense` — E5 + OpenAI; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-openai-extraction-reformulated-bm25` — E5 + OpenAI; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-openai-anchors-original-dense` — E5 + OpenAI; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-openai-anchors-original-bm25` — E5 + OpenAI; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-openai-anchors-reformulated-dense` — E5 + OpenAI; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-openai-anchors-reformulated-bm25` — E5 + OpenAI; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-openai-raw-extraction-original-dense` — E5 + OpenAI; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-openai-raw-extraction-original-bm25` — E5 + OpenAI; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-openai-raw-extraction-reformulated-dense` — E5 + OpenAI; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-openai-raw-extraction-reformulated-bm25` — E5 + OpenAI; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-openai-raw-anchors-original-dense` — E5 + OpenAI; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-openai-raw-anchors-original-bm25` — E5 + OpenAI; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-openai-raw-anchors-reformulated-dense` — E5 + OpenAI; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-openai-raw-anchors-reformulated-bm25` — E5 + OpenAI; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-openai-extraction-anchors-original-dense` — E5 + OpenAI; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-openai-extraction-anchors-original-bm25` — E5 + OpenAI; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-openai-extraction-anchors-reformulated-dense` — E5 + OpenAI; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-openai-extraction-anchors-reformulated-bm25` — E5 + OpenAI; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-openai-raw-extraction-anchors-original-dense` — E5 + OpenAI; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-openai-raw-extraction-anchors-original-bm25` — E5 + OpenAI; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-openai-raw-extraction-anchors-reformulated-dense` — E5 + OpenAI; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-openai-raw-extraction-anchors-reformulated-bm25` — E5 + OpenAI; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### E5 + AITeamVN

- [ ] `CSConDa/p3-e5-aiteamvn-raw-original-dense` — E5 + AITeamVN; raw; original query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-aiteamvn-raw-original-bm25` — E5 + AITeamVN; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-aiteamvn-raw-reformulated-dense` — E5 + AITeamVN; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-aiteamvn-raw-reformulated-bm25` — E5 + AITeamVN; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-aiteamvn-extraction-original-dense` — E5 + AITeamVN; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-aiteamvn-extraction-original-bm25` — E5 + AITeamVN; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-aiteamvn-extraction-reformulated-dense` — E5 + AITeamVN; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-aiteamvn-extraction-reformulated-bm25` — E5 + AITeamVN; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-aiteamvn-anchors-original-dense` — E5 + AITeamVN; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-aiteamvn-anchors-original-bm25` — E5 + AITeamVN; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-aiteamvn-anchors-reformulated-dense` — E5 + AITeamVN; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-aiteamvn-anchors-reformulated-bm25` — E5 + AITeamVN; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-aiteamvn-raw-extraction-original-dense` — E5 + AITeamVN; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-aiteamvn-raw-extraction-original-bm25` — E5 + AITeamVN; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-aiteamvn-raw-extraction-reformulated-dense` — E5 + AITeamVN; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-aiteamvn-raw-extraction-reformulated-bm25` — E5 + AITeamVN; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-aiteamvn-raw-anchors-original-dense` — E5 + AITeamVN; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-aiteamvn-raw-anchors-original-bm25` — E5 + AITeamVN; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-aiteamvn-raw-anchors-reformulated-dense` — E5 + AITeamVN; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-aiteamvn-raw-anchors-reformulated-bm25` — E5 + AITeamVN; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-aiteamvn-extraction-anchors-original-dense` — E5 + AITeamVN; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-aiteamvn-extraction-anchors-original-bm25` — E5 + AITeamVN; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-aiteamvn-extraction-anchors-reformulated-dense` — E5 + AITeamVN; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-aiteamvn-extraction-anchors-reformulated-bm25` — E5 + AITeamVN; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-aiteamvn-raw-extraction-anchors-original-dense` — E5 + AITeamVN; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-aiteamvn-raw-extraction-anchors-original-bm25` — E5 + AITeamVN; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-aiteamvn-raw-extraction-anchors-reformulated-dense` — E5 + AITeamVN; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-aiteamvn-raw-extraction-anchors-reformulated-bm25` — E5 + AITeamVN; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### E5 + Jina

- [ ] `CSConDa/p3-e5-jina-raw-original-dense` — E5 + Jina; raw; original query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-jina-raw-original-bm25` — E5 + Jina; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-jina-raw-reformulated-dense` — E5 + Jina; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-jina-raw-reformulated-bm25` — E5 + Jina; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-jina-extraction-original-dense` — E5 + Jina; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-jina-extraction-original-bm25` — E5 + Jina; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-jina-extraction-reformulated-dense` — E5 + Jina; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-jina-extraction-reformulated-bm25` — E5 + Jina; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-jina-anchors-original-dense` — E5 + Jina; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-jina-anchors-original-bm25` — E5 + Jina; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-jina-anchors-reformulated-dense` — E5 + Jina; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-jina-anchors-reformulated-bm25` — E5 + Jina; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-jina-raw-extraction-original-dense` — E5 + Jina; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-jina-raw-extraction-original-bm25` — E5 + Jina; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-jina-raw-extraction-reformulated-dense` — E5 + Jina; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-jina-raw-extraction-reformulated-bm25` — E5 + Jina; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-jina-raw-anchors-original-dense` — E5 + Jina; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-jina-raw-anchors-original-bm25` — E5 + Jina; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-jina-raw-anchors-reformulated-dense` — E5 + Jina; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-jina-raw-anchors-reformulated-bm25` — E5 + Jina; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-jina-extraction-anchors-original-dense` — E5 + Jina; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-jina-extraction-anchors-original-bm25` — E5 + Jina; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-jina-extraction-anchors-reformulated-dense` — E5 + Jina; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-jina-extraction-anchors-reformulated-bm25` — E5 + Jina; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-jina-raw-extraction-anchors-original-dense` — E5 + Jina; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-jina-raw-extraction-anchors-original-bm25` — E5 + Jina; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-jina-raw-extraction-anchors-reformulated-dense` — E5 + Jina; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-jina-raw-extraction-anchors-reformulated-bm25` — E5 + Jina; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### OpenAI + AITeamVN

- [ ] `CSConDa/p3-openai-aiteamvn-raw-original-dense` — OpenAI + AITeamVN; raw; original query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-openai-aiteamvn-raw-original-bm25` — OpenAI + AITeamVN; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-openai-aiteamvn-raw-reformulated-dense` — OpenAI + AITeamVN; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-openai-aiteamvn-raw-reformulated-bm25` — OpenAI + AITeamVN; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-openai-aiteamvn-extraction-original-dense` — OpenAI + AITeamVN; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-openai-aiteamvn-extraction-original-bm25` — OpenAI + AITeamVN; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-openai-aiteamvn-extraction-reformulated-dense` — OpenAI + AITeamVN; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-openai-aiteamvn-extraction-reformulated-bm25` — OpenAI + AITeamVN; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-openai-aiteamvn-anchors-original-dense` — OpenAI + AITeamVN; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-openai-aiteamvn-anchors-original-bm25` — OpenAI + AITeamVN; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-openai-aiteamvn-anchors-reformulated-dense` — OpenAI + AITeamVN; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-openai-aiteamvn-anchors-reformulated-bm25` — OpenAI + AITeamVN; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-openai-aiteamvn-raw-extraction-original-dense` — OpenAI + AITeamVN; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-openai-aiteamvn-raw-extraction-original-bm25` — OpenAI + AITeamVN; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-openai-aiteamvn-raw-extraction-reformulated-dense` — OpenAI + AITeamVN; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-openai-aiteamvn-raw-extraction-reformulated-bm25` — OpenAI + AITeamVN; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-openai-aiteamvn-raw-anchors-original-dense` — OpenAI + AITeamVN; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-openai-aiteamvn-raw-anchors-original-bm25` — OpenAI + AITeamVN; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-openai-aiteamvn-raw-anchors-reformulated-dense` — OpenAI + AITeamVN; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-openai-aiteamvn-raw-anchors-reformulated-bm25` — OpenAI + AITeamVN; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-openai-aiteamvn-extraction-anchors-original-dense` — OpenAI + AITeamVN; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-openai-aiteamvn-extraction-anchors-original-bm25` — OpenAI + AITeamVN; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-openai-aiteamvn-extraction-anchors-reformulated-dense` — OpenAI + AITeamVN; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-openai-aiteamvn-extraction-anchors-reformulated-bm25` — OpenAI + AITeamVN; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-openai-aiteamvn-raw-extraction-anchors-original-dense` — OpenAI + AITeamVN; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-openai-aiteamvn-raw-extraction-anchors-original-bm25` — OpenAI + AITeamVN; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-openai-aiteamvn-raw-extraction-anchors-reformulated-dense` — OpenAI + AITeamVN; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-openai-aiteamvn-raw-extraction-anchors-reformulated-bm25` — OpenAI + AITeamVN; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### OpenAI + Jina

- [ ] `CSConDa/p3-openai-jina-raw-original-dense` — OpenAI + Jina; raw; original query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-openai-jina-raw-original-bm25` — OpenAI + Jina; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-openai-jina-raw-reformulated-dense` — OpenAI + Jina; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-openai-jina-raw-reformulated-bm25` — OpenAI + Jina; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-openai-jina-extraction-original-dense` — OpenAI + Jina; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-openai-jina-extraction-original-bm25` — OpenAI + Jina; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-openai-jina-extraction-reformulated-dense` — OpenAI + Jina; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-openai-jina-extraction-reformulated-bm25` — OpenAI + Jina; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-openai-jina-anchors-original-dense` — OpenAI + Jina; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-openai-jina-anchors-original-bm25` — OpenAI + Jina; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-openai-jina-anchors-reformulated-dense` — OpenAI + Jina; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-openai-jina-anchors-reformulated-bm25` — OpenAI + Jina; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-openai-jina-raw-extraction-original-dense` — OpenAI + Jina; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-openai-jina-raw-extraction-original-bm25` — OpenAI + Jina; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-openai-jina-raw-extraction-reformulated-dense` — OpenAI + Jina; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-openai-jina-raw-extraction-reformulated-bm25` — OpenAI + Jina; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-openai-jina-raw-anchors-original-dense` — OpenAI + Jina; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-openai-jina-raw-anchors-original-bm25` — OpenAI + Jina; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-openai-jina-raw-anchors-reformulated-dense` — OpenAI + Jina; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-openai-jina-raw-anchors-reformulated-bm25` — OpenAI + Jina; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-openai-jina-extraction-anchors-original-dense` — OpenAI + Jina; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-openai-jina-extraction-anchors-original-bm25` — OpenAI + Jina; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-openai-jina-extraction-anchors-reformulated-dense` — OpenAI + Jina; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-openai-jina-extraction-anchors-reformulated-bm25` — OpenAI + Jina; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-openai-jina-raw-extraction-anchors-original-dense` — OpenAI + Jina; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-openai-jina-raw-extraction-anchors-original-bm25` — OpenAI + Jina; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-openai-jina-raw-extraction-anchors-reformulated-dense` — OpenAI + Jina; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-openai-jina-raw-extraction-anchors-reformulated-bm25` — OpenAI + Jina; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### AITeamVN + Jina

- [ ] `CSConDa/p3-aiteamvn-jina-raw-original-dense` — AITeamVN + Jina; raw; original query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-aiteamvn-jina-raw-original-bm25` — AITeamVN + Jina; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-aiteamvn-jina-raw-reformulated-dense` — AITeamVN + Jina; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-aiteamvn-jina-raw-reformulated-bm25` — AITeamVN + Jina; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-aiteamvn-jina-extraction-original-dense` — AITeamVN + Jina; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-aiteamvn-jina-extraction-original-bm25` — AITeamVN + Jina; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-aiteamvn-jina-extraction-reformulated-dense` — AITeamVN + Jina; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-aiteamvn-jina-extraction-reformulated-bm25` — AITeamVN + Jina; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-aiteamvn-jina-anchors-original-dense` — AITeamVN + Jina; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-aiteamvn-jina-anchors-original-bm25` — AITeamVN + Jina; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-aiteamvn-jina-anchors-reformulated-dense` — AITeamVN + Jina; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-aiteamvn-jina-anchors-reformulated-bm25` — AITeamVN + Jina; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-aiteamvn-jina-raw-extraction-original-dense` — AITeamVN + Jina; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-aiteamvn-jina-raw-extraction-original-bm25` — AITeamVN + Jina; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-aiteamvn-jina-raw-extraction-reformulated-dense` — AITeamVN + Jina; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-aiteamvn-jina-raw-extraction-reformulated-bm25` — AITeamVN + Jina; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-aiteamvn-jina-raw-anchors-original-dense` — AITeamVN + Jina; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-aiteamvn-jina-raw-anchors-original-bm25` — AITeamVN + Jina; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-aiteamvn-jina-raw-anchors-reformulated-dense` — AITeamVN + Jina; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-aiteamvn-jina-raw-anchors-reformulated-bm25` — AITeamVN + Jina; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-aiteamvn-jina-extraction-anchors-original-dense` — AITeamVN + Jina; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-aiteamvn-jina-extraction-anchors-original-bm25` — AITeamVN + Jina; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-aiteamvn-jina-extraction-anchors-reformulated-dense` — AITeamVN + Jina; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-aiteamvn-jina-extraction-anchors-reformulated-bm25` — AITeamVN + Jina; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-aiteamvn-jina-raw-extraction-anchors-original-dense` — AITeamVN + Jina; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-aiteamvn-jina-raw-extraction-anchors-original-bm25` — AITeamVN + Jina; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-aiteamvn-jina-raw-extraction-anchors-reformulated-dense` — AITeamVN + Jina; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-aiteamvn-jina-raw-extraction-anchors-reformulated-bm25` — AITeamVN + Jina; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### E5 + OpenAI + AITeamVN

- [ ] `CSConDa/p3-e5-openai-aiteamvn-raw-original-dense` — E5 + OpenAI + AITeamVN; raw; original query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-openai-aiteamvn-raw-original-bm25` — E5 + OpenAI + AITeamVN; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-openai-aiteamvn-raw-reformulated-dense` — E5 + OpenAI + AITeamVN; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-openai-aiteamvn-raw-reformulated-bm25` — E5 + OpenAI + AITeamVN; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-openai-aiteamvn-extraction-original-dense` — E5 + OpenAI + AITeamVN; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-openai-aiteamvn-extraction-original-bm25` — E5 + OpenAI + AITeamVN; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-openai-aiteamvn-extraction-reformulated-dense` — E5 + OpenAI + AITeamVN; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-openai-aiteamvn-extraction-reformulated-bm25` — E5 + OpenAI + AITeamVN; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-openai-aiteamvn-anchors-original-dense` — E5 + OpenAI + AITeamVN; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-openai-aiteamvn-anchors-original-bm25` — E5 + OpenAI + AITeamVN; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-openai-aiteamvn-anchors-reformulated-dense` — E5 + OpenAI + AITeamVN; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-openai-aiteamvn-anchors-reformulated-bm25` — E5 + OpenAI + AITeamVN; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-openai-aiteamvn-raw-extraction-original-dense` — E5 + OpenAI + AITeamVN; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-openai-aiteamvn-raw-extraction-original-bm25` — E5 + OpenAI + AITeamVN; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-openai-aiteamvn-raw-extraction-reformulated-dense` — E5 + OpenAI + AITeamVN; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-openai-aiteamvn-raw-extraction-reformulated-bm25` — E5 + OpenAI + AITeamVN; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-openai-aiteamvn-raw-anchors-original-dense` — E5 + OpenAI + AITeamVN; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-openai-aiteamvn-raw-anchors-original-bm25` — E5 + OpenAI + AITeamVN; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-openai-aiteamvn-raw-anchors-reformulated-dense` — E5 + OpenAI + AITeamVN; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-openai-aiteamvn-raw-anchors-reformulated-bm25` — E5 + OpenAI + AITeamVN; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-openai-aiteamvn-extraction-anchors-original-dense` — E5 + OpenAI + AITeamVN; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-openai-aiteamvn-extraction-anchors-original-bm25` — E5 + OpenAI + AITeamVN; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-openai-aiteamvn-extraction-anchors-reformulated-dense` — E5 + OpenAI + AITeamVN; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-openai-aiteamvn-extraction-anchors-reformulated-bm25` — E5 + OpenAI + AITeamVN; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-openai-aiteamvn-raw-extraction-anchors-original-dense` — E5 + OpenAI + AITeamVN; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-openai-aiteamvn-raw-extraction-anchors-original-bm25` — E5 + OpenAI + AITeamVN; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-openai-aiteamvn-raw-extraction-anchors-reformulated-dense` — E5 + OpenAI + AITeamVN; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-openai-aiteamvn-raw-extraction-anchors-reformulated-bm25` — E5 + OpenAI + AITeamVN; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### E5 + OpenAI + Jina

- [ ] `CSConDa/p3-e5-openai-jina-raw-original-dense` — E5 + OpenAI + Jina; raw; original query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-openai-jina-raw-original-bm25` — E5 + OpenAI + Jina; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-openai-jina-raw-reformulated-dense` — E5 + OpenAI + Jina; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-openai-jina-raw-reformulated-bm25` — E5 + OpenAI + Jina; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-openai-jina-extraction-original-dense` — E5 + OpenAI + Jina; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-openai-jina-extraction-original-bm25` — E5 + OpenAI + Jina; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-openai-jina-extraction-reformulated-dense` — E5 + OpenAI + Jina; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-openai-jina-extraction-reformulated-bm25` — E5 + OpenAI + Jina; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-openai-jina-anchors-original-dense` — E5 + OpenAI + Jina; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-openai-jina-anchors-original-bm25` — E5 + OpenAI + Jina; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-openai-jina-anchors-reformulated-dense` — E5 + OpenAI + Jina; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-openai-jina-anchors-reformulated-bm25` — E5 + OpenAI + Jina; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-openai-jina-raw-extraction-original-dense` — E5 + OpenAI + Jina; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-openai-jina-raw-extraction-original-bm25` — E5 + OpenAI + Jina; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-openai-jina-raw-extraction-reformulated-dense` — E5 + OpenAI + Jina; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-openai-jina-raw-extraction-reformulated-bm25` — E5 + OpenAI + Jina; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-openai-jina-raw-anchors-original-dense` — E5 + OpenAI + Jina; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-openai-jina-raw-anchors-original-bm25` — E5 + OpenAI + Jina; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-openai-jina-raw-anchors-reformulated-dense` — E5 + OpenAI + Jina; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-openai-jina-raw-anchors-reformulated-bm25` — E5 + OpenAI + Jina; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-openai-jina-extraction-anchors-original-dense` — E5 + OpenAI + Jina; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-openai-jina-extraction-anchors-original-bm25` — E5 + OpenAI + Jina; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-openai-jina-extraction-anchors-reformulated-dense` — E5 + OpenAI + Jina; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-openai-jina-extraction-anchors-reformulated-bm25` — E5 + OpenAI + Jina; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-openai-jina-raw-extraction-anchors-original-dense` — E5 + OpenAI + Jina; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-openai-jina-raw-extraction-anchors-original-bm25` — E5 + OpenAI + Jina; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-openai-jina-raw-extraction-anchors-reformulated-dense` — E5 + OpenAI + Jina; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-openai-jina-raw-extraction-anchors-reformulated-bm25` — E5 + OpenAI + Jina; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### E5 + AITeamVN + Jina

- [ ] `CSConDa/p3-e5-aiteamvn-jina-raw-original-dense` — E5 + AITeamVN + Jina; raw; original query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-aiteamvn-jina-raw-original-bm25` — E5 + AITeamVN + Jina; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-aiteamvn-jina-raw-reformulated-dense` — E5 + AITeamVN + Jina; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-aiteamvn-jina-raw-reformulated-bm25` — E5 + AITeamVN + Jina; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-aiteamvn-jina-extraction-original-dense` — E5 + AITeamVN + Jina; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-aiteamvn-jina-extraction-original-bm25` — E5 + AITeamVN + Jina; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-aiteamvn-jina-extraction-reformulated-dense` — E5 + AITeamVN + Jina; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-aiteamvn-jina-extraction-reformulated-bm25` — E5 + AITeamVN + Jina; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-aiteamvn-jina-anchors-original-dense` — E5 + AITeamVN + Jina; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-aiteamvn-jina-anchors-original-bm25` — E5 + AITeamVN + Jina; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-aiteamvn-jina-anchors-reformulated-dense` — E5 + AITeamVN + Jina; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-aiteamvn-jina-anchors-reformulated-bm25` — E5 + AITeamVN + Jina; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-aiteamvn-jina-raw-extraction-original-dense` — E5 + AITeamVN + Jina; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-aiteamvn-jina-raw-extraction-original-bm25` — E5 + AITeamVN + Jina; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-aiteamvn-jina-raw-extraction-reformulated-dense` — E5 + AITeamVN + Jina; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-aiteamvn-jina-raw-extraction-reformulated-bm25` — E5 + AITeamVN + Jina; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-aiteamvn-jina-raw-anchors-original-dense` — E5 + AITeamVN + Jina; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-aiteamvn-jina-raw-anchors-original-bm25` — E5 + AITeamVN + Jina; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-aiteamvn-jina-raw-anchors-reformulated-dense` — E5 + AITeamVN + Jina; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-aiteamvn-jina-raw-anchors-reformulated-bm25` — E5 + AITeamVN + Jina; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-aiteamvn-jina-extraction-anchors-original-dense` — E5 + AITeamVN + Jina; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-aiteamvn-jina-extraction-anchors-original-bm25` — E5 + AITeamVN + Jina; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-aiteamvn-jina-extraction-anchors-reformulated-dense` — E5 + AITeamVN + Jina; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-aiteamvn-jina-extraction-anchors-reformulated-bm25` — E5 + AITeamVN + Jina; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-aiteamvn-jina-raw-extraction-anchors-original-dense` — E5 + AITeamVN + Jina; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-aiteamvn-jina-raw-extraction-anchors-original-bm25` — E5 + AITeamVN + Jina; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-aiteamvn-jina-raw-extraction-anchors-reformulated-dense` — E5 + AITeamVN + Jina; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-aiteamvn-jina-raw-extraction-anchors-reformulated-bm25` — E5 + AITeamVN + Jina; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### OpenAI + AITeamVN + Jina

- [ ] `CSConDa/p3-openai-aiteamvn-jina-raw-original-dense` — OpenAI + AITeamVN + Jina; raw; original query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-openai-aiteamvn-jina-raw-original-bm25` — OpenAI + AITeamVN + Jina; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-openai-aiteamvn-jina-raw-reformulated-dense` — OpenAI + AITeamVN + Jina; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-openai-aiteamvn-jina-raw-reformulated-bm25` — OpenAI + AITeamVN + Jina; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-openai-aiteamvn-jina-extraction-original-dense` — OpenAI + AITeamVN + Jina; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-openai-aiteamvn-jina-extraction-original-bm25` — OpenAI + AITeamVN + Jina; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-openai-aiteamvn-jina-extraction-reformulated-dense` — OpenAI + AITeamVN + Jina; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-openai-aiteamvn-jina-extraction-reformulated-bm25` — OpenAI + AITeamVN + Jina; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-openai-aiteamvn-jina-anchors-original-dense` — OpenAI + AITeamVN + Jina; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-openai-aiteamvn-jina-anchors-original-bm25` — OpenAI + AITeamVN + Jina; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-openai-aiteamvn-jina-anchors-reformulated-dense` — OpenAI + AITeamVN + Jina; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-openai-aiteamvn-jina-anchors-reformulated-bm25` — OpenAI + AITeamVN + Jina; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-openai-aiteamvn-jina-raw-extraction-original-dense` — OpenAI + AITeamVN + Jina; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-openai-aiteamvn-jina-raw-extraction-original-bm25` — OpenAI + AITeamVN + Jina; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-openai-aiteamvn-jina-raw-extraction-reformulated-dense` — OpenAI + AITeamVN + Jina; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-openai-aiteamvn-jina-raw-extraction-reformulated-bm25` — OpenAI + AITeamVN + Jina; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-openai-aiteamvn-jina-raw-anchors-original-dense` — OpenAI + AITeamVN + Jina; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-openai-aiteamvn-jina-raw-anchors-original-bm25` — OpenAI + AITeamVN + Jina; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-openai-aiteamvn-jina-raw-anchors-reformulated-dense` — OpenAI + AITeamVN + Jina; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-openai-aiteamvn-jina-raw-anchors-reformulated-bm25` — OpenAI + AITeamVN + Jina; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-openai-aiteamvn-jina-extraction-anchors-original-dense` — OpenAI + AITeamVN + Jina; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-openai-aiteamvn-jina-extraction-anchors-original-bm25` — OpenAI + AITeamVN + Jina; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-openai-aiteamvn-jina-extraction-anchors-reformulated-dense` — OpenAI + AITeamVN + Jina; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-openai-aiteamvn-jina-extraction-anchors-reformulated-bm25` — OpenAI + AITeamVN + Jina; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-openai-aiteamvn-jina-raw-extraction-anchors-original-dense` — OpenAI + AITeamVN + Jina; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-openai-aiteamvn-jina-raw-extraction-anchors-original-bm25` — OpenAI + AITeamVN + Jina; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-openai-aiteamvn-jina-raw-extraction-anchors-reformulated-dense` — OpenAI + AITeamVN + Jina; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-openai-aiteamvn-jina-raw-extraction-anchors-reformulated-bm25` — OpenAI + AITeamVN + Jina; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### E5 + OpenAI + AITeamVN + Jina

- [ ] `CSConDa/p3-e5-openai-aiteamvn-jina-raw-original-dense` — E5 + OpenAI + AITeamVN + Jina; raw; original query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-openai-aiteamvn-jina-raw-original-bm25` — E5 + OpenAI + AITeamVN + Jina; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-openai-aiteamvn-jina-raw-reformulated-dense` — E5 + OpenAI + AITeamVN + Jina; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-openai-aiteamvn-jina-raw-reformulated-bm25` — E5 + OpenAI + AITeamVN + Jina; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-openai-aiteamvn-jina-extraction-original-dense` — E5 + OpenAI + AITeamVN + Jina; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-openai-aiteamvn-jina-extraction-original-bm25` — E5 + OpenAI + AITeamVN + Jina; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-openai-aiteamvn-jina-extraction-reformulated-dense` — E5 + OpenAI + AITeamVN + Jina; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-openai-aiteamvn-jina-extraction-reformulated-bm25` — E5 + OpenAI + AITeamVN + Jina; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-openai-aiteamvn-jina-anchors-original-dense` — E5 + OpenAI + AITeamVN + Jina; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-openai-aiteamvn-jina-anchors-original-bm25` — E5 + OpenAI + AITeamVN + Jina; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-openai-aiteamvn-jina-anchors-reformulated-dense` — E5 + OpenAI + AITeamVN + Jina; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-openai-aiteamvn-jina-anchors-reformulated-bm25` — E5 + OpenAI + AITeamVN + Jina; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-openai-aiteamvn-jina-raw-extraction-original-dense` — E5 + OpenAI + AITeamVN + Jina; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-openai-aiteamvn-jina-raw-extraction-original-bm25` — E5 + OpenAI + AITeamVN + Jina; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-openai-aiteamvn-jina-raw-extraction-reformulated-dense` — E5 + OpenAI + AITeamVN + Jina; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-openai-aiteamvn-jina-raw-extraction-reformulated-bm25` — E5 + OpenAI + AITeamVN + Jina; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-openai-aiteamvn-jina-raw-anchors-original-dense` — E5 + OpenAI + AITeamVN + Jina; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-openai-aiteamvn-jina-raw-anchors-original-bm25` — E5 + OpenAI + AITeamVN + Jina; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-openai-aiteamvn-jina-raw-anchors-reformulated-dense` — E5 + OpenAI + AITeamVN + Jina; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-openai-aiteamvn-jina-raw-anchors-reformulated-bm25` — E5 + OpenAI + AITeamVN + Jina; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-openai-aiteamvn-jina-extraction-anchors-original-dense` — E5 + OpenAI + AITeamVN + Jina; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-openai-aiteamvn-jina-extraction-anchors-original-bm25` — E5 + OpenAI + AITeamVN + Jina; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-openai-aiteamvn-jina-extraction-anchors-reformulated-dense` — E5 + OpenAI + AITeamVN + Jina; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-openai-aiteamvn-jina-extraction-anchors-reformulated-bm25` — E5 + OpenAI + AITeamVN + Jina; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-openai-aiteamvn-jina-raw-extraction-anchors-original-dense` — E5 + OpenAI + AITeamVN + Jina; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-openai-aiteamvn-jina-raw-extraction-anchors-original-bm25` — E5 + OpenAI + AITeamVN + Jina; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-openai-aiteamvn-jina-raw-extraction-anchors-reformulated-dense` — E5 + OpenAI + AITeamVN + Jina; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `CSConDa/p3-e5-openai-aiteamvn-jina-raw-extraction-anchors-reformulated-bm25` — E5 + OpenAI + AITeamVN + Jina; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.

#### EduCoQA — 372 experiments

##### E5

- [ ] `EduCoQA/p3-e5-raw-extraction-original-dense` — E5; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-raw-extraction-original-bm25` — E5; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-raw-extraction-reformulated-dense` — E5; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-raw-extraction-reformulated-bm25` — E5; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-raw-anchors-original-dense` — E5; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-raw-anchors-original-bm25` — E5; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-raw-anchors-reformulated-dense` — E5; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-raw-anchors-reformulated-bm25` — E5; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-extraction-anchors-original-dense` — E5; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-extraction-anchors-original-bm25` — E5; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-extraction-anchors-reformulated-dense` — E5; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-extraction-anchors-reformulated-bm25` — E5; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-raw-extraction-anchors-original-dense` — E5; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-raw-extraction-anchors-original-bm25` — E5; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-raw-extraction-anchors-reformulated-dense` — E5; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-raw-extraction-anchors-reformulated-bm25` — E5; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### OpenAI

- [ ] `EduCoQA/p3-openai-raw-extraction-original-dense` — OpenAI; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-openai-raw-extraction-original-bm25` — OpenAI; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-openai-raw-extraction-reformulated-dense` — OpenAI; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-openai-raw-extraction-reformulated-bm25` — OpenAI; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-openai-raw-anchors-original-dense` — OpenAI; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-openai-raw-anchors-original-bm25` — OpenAI; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-openai-raw-anchors-reformulated-dense` — OpenAI; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-openai-raw-anchors-reformulated-bm25` — OpenAI; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-openai-extraction-anchors-original-dense` — OpenAI; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-openai-extraction-anchors-original-bm25` — OpenAI; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-openai-extraction-anchors-reformulated-dense` — OpenAI; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-openai-extraction-anchors-reformulated-bm25` — OpenAI; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-openai-raw-extraction-anchors-original-dense` — OpenAI; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-openai-raw-extraction-anchors-original-bm25` — OpenAI; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-openai-raw-extraction-anchors-reformulated-dense` — OpenAI; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-openai-raw-extraction-anchors-reformulated-bm25` — OpenAI; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### AITeamVN

- [ ] `EduCoQA/p3-aiteamvn-raw-extraction-original-dense` — AITeamVN; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-aiteamvn-raw-extraction-original-bm25` — AITeamVN; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-aiteamvn-raw-extraction-reformulated-dense` — AITeamVN; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-aiteamvn-raw-extraction-reformulated-bm25` — AITeamVN; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-aiteamvn-raw-anchors-original-dense` — AITeamVN; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-aiteamvn-raw-anchors-original-bm25` — AITeamVN; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-aiteamvn-raw-anchors-reformulated-dense` — AITeamVN; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-aiteamvn-raw-anchors-reformulated-bm25` — AITeamVN; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-aiteamvn-extraction-anchors-original-dense` — AITeamVN; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-aiteamvn-extraction-anchors-original-bm25` — AITeamVN; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-aiteamvn-extraction-anchors-reformulated-dense` — AITeamVN; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-aiteamvn-extraction-anchors-reformulated-bm25` — AITeamVN; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-aiteamvn-raw-extraction-anchors-original-dense` — AITeamVN; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-aiteamvn-raw-extraction-anchors-original-bm25` — AITeamVN; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-aiteamvn-raw-extraction-anchors-reformulated-dense` — AITeamVN; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-aiteamvn-raw-extraction-anchors-reformulated-bm25` — AITeamVN; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### Jina

- [ ] `EduCoQA/p3-jina-raw-extraction-original-dense` — Jina; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-jina-raw-extraction-original-bm25` — Jina; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-jina-raw-extraction-reformulated-dense` — Jina; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-jina-raw-extraction-reformulated-bm25` — Jina; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-jina-raw-anchors-original-dense` — Jina; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-jina-raw-anchors-original-bm25` — Jina; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-jina-raw-anchors-reformulated-dense` — Jina; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-jina-raw-anchors-reformulated-bm25` — Jina; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-jina-extraction-anchors-original-dense` — Jina; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-jina-extraction-anchors-original-bm25` — Jina; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-jina-extraction-anchors-reformulated-dense` — Jina; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-jina-extraction-anchors-reformulated-bm25` — Jina; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-jina-raw-extraction-anchors-original-dense` — Jina; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-jina-raw-extraction-anchors-original-bm25` — Jina; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-jina-raw-extraction-anchors-reformulated-dense` — Jina; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-jina-raw-extraction-anchors-reformulated-bm25` — Jina; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### E5 + OpenAI

- [ ] `EduCoQA/p3-e5-openai-raw-original-dense` — E5 + OpenAI; raw; original query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-openai-raw-original-bm25` — E5 + OpenAI; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-openai-raw-reformulated-dense` — E5 + OpenAI; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-openai-raw-reformulated-bm25` — E5 + OpenAI; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-openai-extraction-original-dense` — E5 + OpenAI; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-openai-extraction-original-bm25` — E5 + OpenAI; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-openai-extraction-reformulated-dense` — E5 + OpenAI; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-openai-extraction-reformulated-bm25` — E5 + OpenAI; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-openai-anchors-original-dense` — E5 + OpenAI; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-openai-anchors-original-bm25` — E5 + OpenAI; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-openai-anchors-reformulated-dense` — E5 + OpenAI; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-openai-anchors-reformulated-bm25` — E5 + OpenAI; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-openai-raw-extraction-original-dense` — E5 + OpenAI; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-openai-raw-extraction-original-bm25` — E5 + OpenAI; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-openai-raw-extraction-reformulated-dense` — E5 + OpenAI; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-openai-raw-extraction-reformulated-bm25` — E5 + OpenAI; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-openai-raw-anchors-original-dense` — E5 + OpenAI; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-openai-raw-anchors-original-bm25` — E5 + OpenAI; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-openai-raw-anchors-reformulated-dense` — E5 + OpenAI; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-openai-raw-anchors-reformulated-bm25` — E5 + OpenAI; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-openai-extraction-anchors-original-dense` — E5 + OpenAI; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-openai-extraction-anchors-original-bm25` — E5 + OpenAI; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-openai-extraction-anchors-reformulated-dense` — E5 + OpenAI; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-openai-extraction-anchors-reformulated-bm25` — E5 + OpenAI; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-openai-raw-extraction-anchors-original-dense` — E5 + OpenAI; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-openai-raw-extraction-anchors-original-bm25` — E5 + OpenAI; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-openai-raw-extraction-anchors-reformulated-dense` — E5 + OpenAI; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-openai-raw-extraction-anchors-reformulated-bm25` — E5 + OpenAI; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### E5 + AITeamVN

- [ ] `EduCoQA/p3-e5-aiteamvn-raw-original-dense` — E5 + AITeamVN; raw; original query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-aiteamvn-raw-original-bm25` — E5 + AITeamVN; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-aiteamvn-raw-reformulated-dense` — E5 + AITeamVN; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-aiteamvn-raw-reformulated-bm25` — E5 + AITeamVN; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-aiteamvn-extraction-original-dense` — E5 + AITeamVN; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-aiteamvn-extraction-original-bm25` — E5 + AITeamVN; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-aiteamvn-extraction-reformulated-dense` — E5 + AITeamVN; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-aiteamvn-extraction-reformulated-bm25` — E5 + AITeamVN; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-aiteamvn-anchors-original-dense` — E5 + AITeamVN; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-aiteamvn-anchors-original-bm25` — E5 + AITeamVN; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-aiteamvn-anchors-reformulated-dense` — E5 + AITeamVN; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-aiteamvn-anchors-reformulated-bm25` — E5 + AITeamVN; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-aiteamvn-raw-extraction-original-dense` — E5 + AITeamVN; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-aiteamvn-raw-extraction-original-bm25` — E5 + AITeamVN; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-aiteamvn-raw-extraction-reformulated-dense` — E5 + AITeamVN; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-aiteamvn-raw-extraction-reformulated-bm25` — E5 + AITeamVN; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-aiteamvn-raw-anchors-original-dense` — E5 + AITeamVN; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-aiteamvn-raw-anchors-original-bm25` — E5 + AITeamVN; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-aiteamvn-raw-anchors-reformulated-dense` — E5 + AITeamVN; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-aiteamvn-raw-anchors-reformulated-bm25` — E5 + AITeamVN; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-aiteamvn-extraction-anchors-original-dense` — E5 + AITeamVN; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-aiteamvn-extraction-anchors-original-bm25` — E5 + AITeamVN; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-aiteamvn-extraction-anchors-reformulated-dense` — E5 + AITeamVN; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-aiteamvn-extraction-anchors-reformulated-bm25` — E5 + AITeamVN; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-aiteamvn-raw-extraction-anchors-original-dense` — E5 + AITeamVN; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-aiteamvn-raw-extraction-anchors-original-bm25` — E5 + AITeamVN; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-aiteamvn-raw-extraction-anchors-reformulated-dense` — E5 + AITeamVN; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-aiteamvn-raw-extraction-anchors-reformulated-bm25` — E5 + AITeamVN; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### E5 + Jina

- [ ] `EduCoQA/p3-e5-jina-raw-original-dense` — E5 + Jina; raw; original query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-jina-raw-original-bm25` — E5 + Jina; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-jina-raw-reformulated-dense` — E5 + Jina; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-jina-raw-reformulated-bm25` — E5 + Jina; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-jina-extraction-original-dense` — E5 + Jina; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-jina-extraction-original-bm25` — E5 + Jina; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-jina-extraction-reformulated-dense` — E5 + Jina; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-jina-extraction-reformulated-bm25` — E5 + Jina; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-jina-anchors-original-dense` — E5 + Jina; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-jina-anchors-original-bm25` — E5 + Jina; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-jina-anchors-reformulated-dense` — E5 + Jina; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-jina-anchors-reformulated-bm25` — E5 + Jina; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-jina-raw-extraction-original-dense` — E5 + Jina; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-jina-raw-extraction-original-bm25` — E5 + Jina; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-jina-raw-extraction-reformulated-dense` — E5 + Jina; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-jina-raw-extraction-reformulated-bm25` — E5 + Jina; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-jina-raw-anchors-original-dense` — E5 + Jina; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-jina-raw-anchors-original-bm25` — E5 + Jina; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-jina-raw-anchors-reformulated-dense` — E5 + Jina; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-jina-raw-anchors-reformulated-bm25` — E5 + Jina; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-jina-extraction-anchors-original-dense` — E5 + Jina; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-jina-extraction-anchors-original-bm25` — E5 + Jina; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-jina-extraction-anchors-reformulated-dense` — E5 + Jina; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-jina-extraction-anchors-reformulated-bm25` — E5 + Jina; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-jina-raw-extraction-anchors-original-dense` — E5 + Jina; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-jina-raw-extraction-anchors-original-bm25` — E5 + Jina; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-jina-raw-extraction-anchors-reformulated-dense` — E5 + Jina; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-jina-raw-extraction-anchors-reformulated-bm25` — E5 + Jina; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### OpenAI + AITeamVN

- [ ] `EduCoQA/p3-openai-aiteamvn-raw-original-dense` — OpenAI + AITeamVN; raw; original query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-openai-aiteamvn-raw-original-bm25` — OpenAI + AITeamVN; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-openai-aiteamvn-raw-reformulated-dense` — OpenAI + AITeamVN; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-openai-aiteamvn-raw-reformulated-bm25` — OpenAI + AITeamVN; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-openai-aiteamvn-extraction-original-dense` — OpenAI + AITeamVN; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-openai-aiteamvn-extraction-original-bm25` — OpenAI + AITeamVN; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-openai-aiteamvn-extraction-reformulated-dense` — OpenAI + AITeamVN; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-openai-aiteamvn-extraction-reformulated-bm25` — OpenAI + AITeamVN; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-openai-aiteamvn-anchors-original-dense` — OpenAI + AITeamVN; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-openai-aiteamvn-anchors-original-bm25` — OpenAI + AITeamVN; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-openai-aiteamvn-anchors-reformulated-dense` — OpenAI + AITeamVN; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-openai-aiteamvn-anchors-reformulated-bm25` — OpenAI + AITeamVN; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-openai-aiteamvn-raw-extraction-original-dense` — OpenAI + AITeamVN; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-openai-aiteamvn-raw-extraction-original-bm25` — OpenAI + AITeamVN; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-openai-aiteamvn-raw-extraction-reformulated-dense` — OpenAI + AITeamVN; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-openai-aiteamvn-raw-extraction-reformulated-bm25` — OpenAI + AITeamVN; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-openai-aiteamvn-raw-anchors-original-dense` — OpenAI + AITeamVN; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-openai-aiteamvn-raw-anchors-original-bm25` — OpenAI + AITeamVN; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-openai-aiteamvn-raw-anchors-reformulated-dense` — OpenAI + AITeamVN; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-openai-aiteamvn-raw-anchors-reformulated-bm25` — OpenAI + AITeamVN; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-openai-aiteamvn-extraction-anchors-original-dense` — OpenAI + AITeamVN; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-openai-aiteamvn-extraction-anchors-original-bm25` — OpenAI + AITeamVN; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-openai-aiteamvn-extraction-anchors-reformulated-dense` — OpenAI + AITeamVN; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-openai-aiteamvn-extraction-anchors-reformulated-bm25` — OpenAI + AITeamVN; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-openai-aiteamvn-raw-extraction-anchors-original-dense` — OpenAI + AITeamVN; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-openai-aiteamvn-raw-extraction-anchors-original-bm25` — OpenAI + AITeamVN; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-openai-aiteamvn-raw-extraction-anchors-reformulated-dense` — OpenAI + AITeamVN; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-openai-aiteamvn-raw-extraction-anchors-reformulated-bm25` — OpenAI + AITeamVN; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### OpenAI + Jina

- [ ] `EduCoQA/p3-openai-jina-raw-original-dense` — OpenAI + Jina; raw; original query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-openai-jina-raw-original-bm25` — OpenAI + Jina; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-openai-jina-raw-reformulated-dense` — OpenAI + Jina; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-openai-jina-raw-reformulated-bm25` — OpenAI + Jina; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-openai-jina-extraction-original-dense` — OpenAI + Jina; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-openai-jina-extraction-original-bm25` — OpenAI + Jina; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-openai-jina-extraction-reformulated-dense` — OpenAI + Jina; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-openai-jina-extraction-reformulated-bm25` — OpenAI + Jina; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-openai-jina-anchors-original-dense` — OpenAI + Jina; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-openai-jina-anchors-original-bm25` — OpenAI + Jina; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-openai-jina-anchors-reformulated-dense` — OpenAI + Jina; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-openai-jina-anchors-reformulated-bm25` — OpenAI + Jina; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-openai-jina-raw-extraction-original-dense` — OpenAI + Jina; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-openai-jina-raw-extraction-original-bm25` — OpenAI + Jina; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-openai-jina-raw-extraction-reformulated-dense` — OpenAI + Jina; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-openai-jina-raw-extraction-reformulated-bm25` — OpenAI + Jina; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-openai-jina-raw-anchors-original-dense` — OpenAI + Jina; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-openai-jina-raw-anchors-original-bm25` — OpenAI + Jina; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-openai-jina-raw-anchors-reformulated-dense` — OpenAI + Jina; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-openai-jina-raw-anchors-reformulated-bm25` — OpenAI + Jina; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-openai-jina-extraction-anchors-original-dense` — OpenAI + Jina; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-openai-jina-extraction-anchors-original-bm25` — OpenAI + Jina; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-openai-jina-extraction-anchors-reformulated-dense` — OpenAI + Jina; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-openai-jina-extraction-anchors-reformulated-bm25` — OpenAI + Jina; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-openai-jina-raw-extraction-anchors-original-dense` — OpenAI + Jina; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-openai-jina-raw-extraction-anchors-original-bm25` — OpenAI + Jina; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-openai-jina-raw-extraction-anchors-reformulated-dense` — OpenAI + Jina; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-openai-jina-raw-extraction-anchors-reformulated-bm25` — OpenAI + Jina; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### AITeamVN + Jina

- [ ] `EduCoQA/p3-aiteamvn-jina-raw-original-dense` — AITeamVN + Jina; raw; original query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-aiteamvn-jina-raw-original-bm25` — AITeamVN + Jina; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-aiteamvn-jina-raw-reformulated-dense` — AITeamVN + Jina; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-aiteamvn-jina-raw-reformulated-bm25` — AITeamVN + Jina; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-aiteamvn-jina-extraction-original-dense` — AITeamVN + Jina; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-aiteamvn-jina-extraction-original-bm25` — AITeamVN + Jina; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-aiteamvn-jina-extraction-reformulated-dense` — AITeamVN + Jina; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-aiteamvn-jina-extraction-reformulated-bm25` — AITeamVN + Jina; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-aiteamvn-jina-anchors-original-dense` — AITeamVN + Jina; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-aiteamvn-jina-anchors-original-bm25` — AITeamVN + Jina; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-aiteamvn-jina-anchors-reformulated-dense` — AITeamVN + Jina; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-aiteamvn-jina-anchors-reformulated-bm25` — AITeamVN + Jina; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-aiteamvn-jina-raw-extraction-original-dense` — AITeamVN + Jina; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-aiteamvn-jina-raw-extraction-original-bm25` — AITeamVN + Jina; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-aiteamvn-jina-raw-extraction-reformulated-dense` — AITeamVN + Jina; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-aiteamvn-jina-raw-extraction-reformulated-bm25` — AITeamVN + Jina; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-aiteamvn-jina-raw-anchors-original-dense` — AITeamVN + Jina; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-aiteamvn-jina-raw-anchors-original-bm25` — AITeamVN + Jina; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-aiteamvn-jina-raw-anchors-reformulated-dense` — AITeamVN + Jina; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-aiteamvn-jina-raw-anchors-reformulated-bm25` — AITeamVN + Jina; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-aiteamvn-jina-extraction-anchors-original-dense` — AITeamVN + Jina; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-aiteamvn-jina-extraction-anchors-original-bm25` — AITeamVN + Jina; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-aiteamvn-jina-extraction-anchors-reformulated-dense` — AITeamVN + Jina; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-aiteamvn-jina-extraction-anchors-reformulated-bm25` — AITeamVN + Jina; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-aiteamvn-jina-raw-extraction-anchors-original-dense` — AITeamVN + Jina; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-aiteamvn-jina-raw-extraction-anchors-original-bm25` — AITeamVN + Jina; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-aiteamvn-jina-raw-extraction-anchors-reformulated-dense` — AITeamVN + Jina; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-aiteamvn-jina-raw-extraction-anchors-reformulated-bm25` — AITeamVN + Jina; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### E5 + OpenAI + AITeamVN

- [ ] `EduCoQA/p3-e5-openai-aiteamvn-raw-original-dense` — E5 + OpenAI + AITeamVN; raw; original query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-openai-aiteamvn-raw-original-bm25` — E5 + OpenAI + AITeamVN; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-openai-aiteamvn-raw-reformulated-dense` — E5 + OpenAI + AITeamVN; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-openai-aiteamvn-raw-reformulated-bm25` — E5 + OpenAI + AITeamVN; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-openai-aiteamvn-extraction-original-dense` — E5 + OpenAI + AITeamVN; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-openai-aiteamvn-extraction-original-bm25` — E5 + OpenAI + AITeamVN; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-openai-aiteamvn-extraction-reformulated-dense` — E5 + OpenAI + AITeamVN; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-openai-aiteamvn-extraction-reformulated-bm25` — E5 + OpenAI + AITeamVN; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-openai-aiteamvn-anchors-original-dense` — E5 + OpenAI + AITeamVN; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-openai-aiteamvn-anchors-original-bm25` — E5 + OpenAI + AITeamVN; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-openai-aiteamvn-anchors-reformulated-dense` — E5 + OpenAI + AITeamVN; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-openai-aiteamvn-anchors-reformulated-bm25` — E5 + OpenAI + AITeamVN; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-openai-aiteamvn-raw-extraction-original-dense` — E5 + OpenAI + AITeamVN; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-openai-aiteamvn-raw-extraction-original-bm25` — E5 + OpenAI + AITeamVN; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-openai-aiteamvn-raw-extraction-reformulated-dense` — E5 + OpenAI + AITeamVN; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-openai-aiteamvn-raw-extraction-reformulated-bm25` — E5 + OpenAI + AITeamVN; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-openai-aiteamvn-raw-anchors-original-dense` — E5 + OpenAI + AITeamVN; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-openai-aiteamvn-raw-anchors-original-bm25` — E5 + OpenAI + AITeamVN; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-openai-aiteamvn-raw-anchors-reformulated-dense` — E5 + OpenAI + AITeamVN; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-openai-aiteamvn-raw-anchors-reformulated-bm25` — E5 + OpenAI + AITeamVN; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-openai-aiteamvn-extraction-anchors-original-dense` — E5 + OpenAI + AITeamVN; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-openai-aiteamvn-extraction-anchors-original-bm25` — E5 + OpenAI + AITeamVN; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-openai-aiteamvn-extraction-anchors-reformulated-dense` — E5 + OpenAI + AITeamVN; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-openai-aiteamvn-extraction-anchors-reformulated-bm25` — E5 + OpenAI + AITeamVN; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-openai-aiteamvn-raw-extraction-anchors-original-dense` — E5 + OpenAI + AITeamVN; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-openai-aiteamvn-raw-extraction-anchors-original-bm25` — E5 + OpenAI + AITeamVN; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-openai-aiteamvn-raw-extraction-anchors-reformulated-dense` — E5 + OpenAI + AITeamVN; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-openai-aiteamvn-raw-extraction-anchors-reformulated-bm25` — E5 + OpenAI + AITeamVN; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### E5 + OpenAI + Jina

- [ ] `EduCoQA/p3-e5-openai-jina-raw-original-dense` — E5 + OpenAI + Jina; raw; original query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-openai-jina-raw-original-bm25` — E5 + OpenAI + Jina; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-openai-jina-raw-reformulated-dense` — E5 + OpenAI + Jina; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-openai-jina-raw-reformulated-bm25` — E5 + OpenAI + Jina; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-openai-jina-extraction-original-dense` — E5 + OpenAI + Jina; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-openai-jina-extraction-original-bm25` — E5 + OpenAI + Jina; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-openai-jina-extraction-reformulated-dense` — E5 + OpenAI + Jina; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-openai-jina-extraction-reformulated-bm25` — E5 + OpenAI + Jina; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-openai-jina-anchors-original-dense` — E5 + OpenAI + Jina; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-openai-jina-anchors-original-bm25` — E5 + OpenAI + Jina; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-openai-jina-anchors-reformulated-dense` — E5 + OpenAI + Jina; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-openai-jina-anchors-reformulated-bm25` — E5 + OpenAI + Jina; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-openai-jina-raw-extraction-original-dense` — E5 + OpenAI + Jina; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-openai-jina-raw-extraction-original-bm25` — E5 + OpenAI + Jina; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-openai-jina-raw-extraction-reformulated-dense` — E5 + OpenAI + Jina; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-openai-jina-raw-extraction-reformulated-bm25` — E5 + OpenAI + Jina; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-openai-jina-raw-anchors-original-dense` — E5 + OpenAI + Jina; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-openai-jina-raw-anchors-original-bm25` — E5 + OpenAI + Jina; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-openai-jina-raw-anchors-reformulated-dense` — E5 + OpenAI + Jina; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-openai-jina-raw-anchors-reformulated-bm25` — E5 + OpenAI + Jina; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-openai-jina-extraction-anchors-original-dense` — E5 + OpenAI + Jina; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-openai-jina-extraction-anchors-original-bm25` — E5 + OpenAI + Jina; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-openai-jina-extraction-anchors-reformulated-dense` — E5 + OpenAI + Jina; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-openai-jina-extraction-anchors-reformulated-bm25` — E5 + OpenAI + Jina; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-openai-jina-raw-extraction-anchors-original-dense` — E5 + OpenAI + Jina; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-openai-jina-raw-extraction-anchors-original-bm25` — E5 + OpenAI + Jina; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-openai-jina-raw-extraction-anchors-reformulated-dense` — E5 + OpenAI + Jina; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-openai-jina-raw-extraction-anchors-reformulated-bm25` — E5 + OpenAI + Jina; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### E5 + AITeamVN + Jina

- [ ] `EduCoQA/p3-e5-aiteamvn-jina-raw-original-dense` — E5 + AITeamVN + Jina; raw; original query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-aiteamvn-jina-raw-original-bm25` — E5 + AITeamVN + Jina; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-aiteamvn-jina-raw-reformulated-dense` — E5 + AITeamVN + Jina; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-aiteamvn-jina-raw-reformulated-bm25` — E5 + AITeamVN + Jina; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-aiteamvn-jina-extraction-original-dense` — E5 + AITeamVN + Jina; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-aiteamvn-jina-extraction-original-bm25` — E5 + AITeamVN + Jina; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-aiteamvn-jina-extraction-reformulated-dense` — E5 + AITeamVN + Jina; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-aiteamvn-jina-extraction-reformulated-bm25` — E5 + AITeamVN + Jina; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-aiteamvn-jina-anchors-original-dense` — E5 + AITeamVN + Jina; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-aiteamvn-jina-anchors-original-bm25` — E5 + AITeamVN + Jina; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-aiteamvn-jina-anchors-reformulated-dense` — E5 + AITeamVN + Jina; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-aiteamvn-jina-anchors-reformulated-bm25` — E5 + AITeamVN + Jina; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-aiteamvn-jina-raw-extraction-original-dense` — E5 + AITeamVN + Jina; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-aiteamvn-jina-raw-extraction-original-bm25` — E5 + AITeamVN + Jina; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-aiteamvn-jina-raw-extraction-reformulated-dense` — E5 + AITeamVN + Jina; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-aiteamvn-jina-raw-extraction-reformulated-bm25` — E5 + AITeamVN + Jina; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-aiteamvn-jina-raw-anchors-original-dense` — E5 + AITeamVN + Jina; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-aiteamvn-jina-raw-anchors-original-bm25` — E5 + AITeamVN + Jina; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-aiteamvn-jina-raw-anchors-reformulated-dense` — E5 + AITeamVN + Jina; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-aiteamvn-jina-raw-anchors-reformulated-bm25` — E5 + AITeamVN + Jina; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-aiteamvn-jina-extraction-anchors-original-dense` — E5 + AITeamVN + Jina; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-aiteamvn-jina-extraction-anchors-original-bm25` — E5 + AITeamVN + Jina; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-aiteamvn-jina-extraction-anchors-reformulated-dense` — E5 + AITeamVN + Jina; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-aiteamvn-jina-extraction-anchors-reformulated-bm25` — E5 + AITeamVN + Jina; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-aiteamvn-jina-raw-extraction-anchors-original-dense` — E5 + AITeamVN + Jina; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-aiteamvn-jina-raw-extraction-anchors-original-bm25` — E5 + AITeamVN + Jina; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-aiteamvn-jina-raw-extraction-anchors-reformulated-dense` — E5 + AITeamVN + Jina; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-aiteamvn-jina-raw-extraction-anchors-reformulated-bm25` — E5 + AITeamVN + Jina; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### OpenAI + AITeamVN + Jina

- [ ] `EduCoQA/p3-openai-aiteamvn-jina-raw-original-dense` — OpenAI + AITeamVN + Jina; raw; original query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-openai-aiteamvn-jina-raw-original-bm25` — OpenAI + AITeamVN + Jina; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-openai-aiteamvn-jina-raw-reformulated-dense` — OpenAI + AITeamVN + Jina; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-openai-aiteamvn-jina-raw-reformulated-bm25` — OpenAI + AITeamVN + Jina; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-openai-aiteamvn-jina-extraction-original-dense` — OpenAI + AITeamVN + Jina; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-openai-aiteamvn-jina-extraction-original-bm25` — OpenAI + AITeamVN + Jina; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-openai-aiteamvn-jina-extraction-reformulated-dense` — OpenAI + AITeamVN + Jina; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-openai-aiteamvn-jina-extraction-reformulated-bm25` — OpenAI + AITeamVN + Jina; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-openai-aiteamvn-jina-anchors-original-dense` — OpenAI + AITeamVN + Jina; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-openai-aiteamvn-jina-anchors-original-bm25` — OpenAI + AITeamVN + Jina; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-openai-aiteamvn-jina-anchors-reformulated-dense` — OpenAI + AITeamVN + Jina; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-openai-aiteamvn-jina-anchors-reformulated-bm25` — OpenAI + AITeamVN + Jina; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-openai-aiteamvn-jina-raw-extraction-original-dense` — OpenAI + AITeamVN + Jina; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-openai-aiteamvn-jina-raw-extraction-original-bm25` — OpenAI + AITeamVN + Jina; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-openai-aiteamvn-jina-raw-extraction-reformulated-dense` — OpenAI + AITeamVN + Jina; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-openai-aiteamvn-jina-raw-extraction-reformulated-bm25` — OpenAI + AITeamVN + Jina; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-openai-aiteamvn-jina-raw-anchors-original-dense` — OpenAI + AITeamVN + Jina; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-openai-aiteamvn-jina-raw-anchors-original-bm25` — OpenAI + AITeamVN + Jina; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-openai-aiteamvn-jina-raw-anchors-reformulated-dense` — OpenAI + AITeamVN + Jina; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-openai-aiteamvn-jina-raw-anchors-reformulated-bm25` — OpenAI + AITeamVN + Jina; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-openai-aiteamvn-jina-extraction-anchors-original-dense` — OpenAI + AITeamVN + Jina; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-openai-aiteamvn-jina-extraction-anchors-original-bm25` — OpenAI + AITeamVN + Jina; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-openai-aiteamvn-jina-extraction-anchors-reformulated-dense` — OpenAI + AITeamVN + Jina; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-openai-aiteamvn-jina-extraction-anchors-reformulated-bm25` — OpenAI + AITeamVN + Jina; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-openai-aiteamvn-jina-raw-extraction-anchors-original-dense` — OpenAI + AITeamVN + Jina; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-openai-aiteamvn-jina-raw-extraction-anchors-original-bm25` — OpenAI + AITeamVN + Jina; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-openai-aiteamvn-jina-raw-extraction-anchors-reformulated-dense` — OpenAI + AITeamVN + Jina; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-openai-aiteamvn-jina-raw-extraction-anchors-reformulated-bm25` — OpenAI + AITeamVN + Jina; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### E5 + OpenAI + AITeamVN + Jina

- [ ] `EduCoQA/p3-e5-openai-aiteamvn-jina-raw-original-dense` — E5 + OpenAI + AITeamVN + Jina; raw; original query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-openai-aiteamvn-jina-raw-original-bm25` — E5 + OpenAI + AITeamVN + Jina; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-openai-aiteamvn-jina-raw-reformulated-dense` — E5 + OpenAI + AITeamVN + Jina; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-openai-aiteamvn-jina-raw-reformulated-bm25` — E5 + OpenAI + AITeamVN + Jina; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-openai-aiteamvn-jina-extraction-original-dense` — E5 + OpenAI + AITeamVN + Jina; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-openai-aiteamvn-jina-extraction-original-bm25` — E5 + OpenAI + AITeamVN + Jina; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-openai-aiteamvn-jina-extraction-reformulated-dense` — E5 + OpenAI + AITeamVN + Jina; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-openai-aiteamvn-jina-extraction-reformulated-bm25` — E5 + OpenAI + AITeamVN + Jina; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-openai-aiteamvn-jina-anchors-original-dense` — E5 + OpenAI + AITeamVN + Jina; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-openai-aiteamvn-jina-anchors-original-bm25` — E5 + OpenAI + AITeamVN + Jina; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-openai-aiteamvn-jina-anchors-reformulated-dense` — E5 + OpenAI + AITeamVN + Jina; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-openai-aiteamvn-jina-anchors-reformulated-bm25` — E5 + OpenAI + AITeamVN + Jina; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-openai-aiteamvn-jina-raw-extraction-original-dense` — E5 + OpenAI + AITeamVN + Jina; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-openai-aiteamvn-jina-raw-extraction-original-bm25` — E5 + OpenAI + AITeamVN + Jina; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-openai-aiteamvn-jina-raw-extraction-reformulated-dense` — E5 + OpenAI + AITeamVN + Jina; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-openai-aiteamvn-jina-raw-extraction-reformulated-bm25` — E5 + OpenAI + AITeamVN + Jina; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-openai-aiteamvn-jina-raw-anchors-original-dense` — E5 + OpenAI + AITeamVN + Jina; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-openai-aiteamvn-jina-raw-anchors-original-bm25` — E5 + OpenAI + AITeamVN + Jina; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-openai-aiteamvn-jina-raw-anchors-reformulated-dense` — E5 + OpenAI + AITeamVN + Jina; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-openai-aiteamvn-jina-raw-anchors-reformulated-bm25` — E5 + OpenAI + AITeamVN + Jina; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-openai-aiteamvn-jina-extraction-anchors-original-dense` — E5 + OpenAI + AITeamVN + Jina; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-openai-aiteamvn-jina-extraction-anchors-original-bm25` — E5 + OpenAI + AITeamVN + Jina; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-openai-aiteamvn-jina-extraction-anchors-reformulated-dense` — E5 + OpenAI + AITeamVN + Jina; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-openai-aiteamvn-jina-extraction-anchors-reformulated-bm25` — E5 + OpenAI + AITeamVN + Jina; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-openai-aiteamvn-jina-raw-extraction-anchors-original-dense` — E5 + OpenAI + AITeamVN + Jina; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-openai-aiteamvn-jina-raw-extraction-anchors-original-bm25` — E5 + OpenAI + AITeamVN + Jina; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-openai-aiteamvn-jina-raw-extraction-anchors-reformulated-dense` — E5 + OpenAI + AITeamVN + Jina; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `EduCoQA/p3-e5-openai-aiteamvn-jina-raw-extraction-anchors-reformulated-bm25` — E5 + OpenAI + AITeamVN + Jina; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.

#### VlogQA — 372 experiments

##### E5

- [ ] `VlogQA/p3-e5-raw-extraction-original-dense` — E5; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-raw-extraction-original-bm25` — E5; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-raw-extraction-reformulated-dense` — E5; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-raw-extraction-reformulated-bm25` — E5; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-raw-anchors-original-dense` — E5; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-raw-anchors-original-bm25` — E5; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-raw-anchors-reformulated-dense` — E5; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-raw-anchors-reformulated-bm25` — E5; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-extraction-anchors-original-dense` — E5; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-extraction-anchors-original-bm25` — E5; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-extraction-anchors-reformulated-dense` — E5; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-extraction-anchors-reformulated-bm25` — E5; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-raw-extraction-anchors-original-dense` — E5; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-raw-extraction-anchors-original-bm25` — E5; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-raw-extraction-anchors-reformulated-dense` — E5; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-raw-extraction-anchors-reformulated-bm25` — E5; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### OpenAI

- [ ] `VlogQA/p3-openai-raw-extraction-original-dense` — OpenAI; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-openai-raw-extraction-original-bm25` — OpenAI; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-openai-raw-extraction-reformulated-dense` — OpenAI; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-openai-raw-extraction-reformulated-bm25` — OpenAI; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-openai-raw-anchors-original-dense` — OpenAI; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-openai-raw-anchors-original-bm25` — OpenAI; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-openai-raw-anchors-reformulated-dense` — OpenAI; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-openai-raw-anchors-reformulated-bm25` — OpenAI; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-openai-extraction-anchors-original-dense` — OpenAI; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-openai-extraction-anchors-original-bm25` — OpenAI; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-openai-extraction-anchors-reformulated-dense` — OpenAI; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-openai-extraction-anchors-reformulated-bm25` — OpenAI; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-openai-raw-extraction-anchors-original-dense` — OpenAI; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-openai-raw-extraction-anchors-original-bm25` — OpenAI; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-openai-raw-extraction-anchors-reformulated-dense` — OpenAI; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-openai-raw-extraction-anchors-reformulated-bm25` — OpenAI; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### AITeamVN

- [ ] `VlogQA/p3-aiteamvn-raw-extraction-original-dense` — AITeamVN; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-aiteamvn-raw-extraction-original-bm25` — AITeamVN; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-aiteamvn-raw-extraction-reformulated-dense` — AITeamVN; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-aiteamvn-raw-extraction-reformulated-bm25` — AITeamVN; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-aiteamvn-raw-anchors-original-dense` — AITeamVN; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-aiteamvn-raw-anchors-original-bm25` — AITeamVN; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-aiteamvn-raw-anchors-reformulated-dense` — AITeamVN; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-aiteamvn-raw-anchors-reformulated-bm25` — AITeamVN; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-aiteamvn-extraction-anchors-original-dense` — AITeamVN; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-aiteamvn-extraction-anchors-original-bm25` — AITeamVN; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-aiteamvn-extraction-anchors-reformulated-dense` — AITeamVN; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-aiteamvn-extraction-anchors-reformulated-bm25` — AITeamVN; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-aiteamvn-raw-extraction-anchors-original-dense` — AITeamVN; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-aiteamvn-raw-extraction-anchors-original-bm25` — AITeamVN; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-aiteamvn-raw-extraction-anchors-reformulated-dense` — AITeamVN; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-aiteamvn-raw-extraction-anchors-reformulated-bm25` — AITeamVN; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### Jina

- [ ] `VlogQA/p3-jina-raw-extraction-original-dense` — Jina; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-jina-raw-extraction-original-bm25` — Jina; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-jina-raw-extraction-reformulated-dense` — Jina; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-jina-raw-extraction-reformulated-bm25` — Jina; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-jina-raw-anchors-original-dense` — Jina; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-jina-raw-anchors-original-bm25` — Jina; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-jina-raw-anchors-reformulated-dense` — Jina; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-jina-raw-anchors-reformulated-bm25` — Jina; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-jina-extraction-anchors-original-dense` — Jina; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-jina-extraction-anchors-original-bm25` — Jina; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-jina-extraction-anchors-reformulated-dense` — Jina; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-jina-extraction-anchors-reformulated-bm25` — Jina; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-jina-raw-extraction-anchors-original-dense` — Jina; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-jina-raw-extraction-anchors-original-bm25` — Jina; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-jina-raw-extraction-anchors-reformulated-dense` — Jina; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-jina-raw-extraction-anchors-reformulated-bm25` — Jina; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### E5 + OpenAI

- [ ] `VlogQA/p3-e5-openai-raw-original-dense` — E5 + OpenAI; raw; original query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-openai-raw-original-bm25` — E5 + OpenAI; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-openai-raw-reformulated-dense` — E5 + OpenAI; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-openai-raw-reformulated-bm25` — E5 + OpenAI; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-openai-extraction-original-dense` — E5 + OpenAI; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-openai-extraction-original-bm25` — E5 + OpenAI; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-openai-extraction-reformulated-dense` — E5 + OpenAI; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-openai-extraction-reformulated-bm25` — E5 + OpenAI; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-openai-anchors-original-dense` — E5 + OpenAI; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-openai-anchors-original-bm25` — E5 + OpenAI; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-openai-anchors-reformulated-dense` — E5 + OpenAI; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-openai-anchors-reformulated-bm25` — E5 + OpenAI; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-openai-raw-extraction-original-dense` — E5 + OpenAI; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-openai-raw-extraction-original-bm25` — E5 + OpenAI; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-openai-raw-extraction-reformulated-dense` — E5 + OpenAI; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-openai-raw-extraction-reformulated-bm25` — E5 + OpenAI; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-openai-raw-anchors-original-dense` — E5 + OpenAI; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-openai-raw-anchors-original-bm25` — E5 + OpenAI; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-openai-raw-anchors-reformulated-dense` — E5 + OpenAI; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-openai-raw-anchors-reformulated-bm25` — E5 + OpenAI; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-openai-extraction-anchors-original-dense` — E5 + OpenAI; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-openai-extraction-anchors-original-bm25` — E5 + OpenAI; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-openai-extraction-anchors-reformulated-dense` — E5 + OpenAI; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-openai-extraction-anchors-reformulated-bm25` — E5 + OpenAI; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-openai-raw-extraction-anchors-original-dense` — E5 + OpenAI; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-openai-raw-extraction-anchors-original-bm25` — E5 + OpenAI; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-openai-raw-extraction-anchors-reformulated-dense` — E5 + OpenAI; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-openai-raw-extraction-anchors-reformulated-bm25` — E5 + OpenAI; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### E5 + AITeamVN

- [ ] `VlogQA/p3-e5-aiteamvn-raw-original-dense` — E5 + AITeamVN; raw; original query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-aiteamvn-raw-original-bm25` — E5 + AITeamVN; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-aiteamvn-raw-reformulated-dense` — E5 + AITeamVN; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-aiteamvn-raw-reformulated-bm25` — E5 + AITeamVN; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-aiteamvn-extraction-original-dense` — E5 + AITeamVN; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-aiteamvn-extraction-original-bm25` — E5 + AITeamVN; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-aiteamvn-extraction-reformulated-dense` — E5 + AITeamVN; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-aiteamvn-extraction-reformulated-bm25` — E5 + AITeamVN; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-aiteamvn-anchors-original-dense` — E5 + AITeamVN; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-aiteamvn-anchors-original-bm25` — E5 + AITeamVN; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-aiteamvn-anchors-reformulated-dense` — E5 + AITeamVN; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-aiteamvn-anchors-reformulated-bm25` — E5 + AITeamVN; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-aiteamvn-raw-extraction-original-dense` — E5 + AITeamVN; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-aiteamvn-raw-extraction-original-bm25` — E5 + AITeamVN; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-aiteamvn-raw-extraction-reformulated-dense` — E5 + AITeamVN; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-aiteamvn-raw-extraction-reformulated-bm25` — E5 + AITeamVN; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-aiteamvn-raw-anchors-original-dense` — E5 + AITeamVN; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-aiteamvn-raw-anchors-original-bm25` — E5 + AITeamVN; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-aiteamvn-raw-anchors-reformulated-dense` — E5 + AITeamVN; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-aiteamvn-raw-anchors-reformulated-bm25` — E5 + AITeamVN; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-aiteamvn-extraction-anchors-original-dense` — E5 + AITeamVN; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-aiteamvn-extraction-anchors-original-bm25` — E5 + AITeamVN; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-aiteamvn-extraction-anchors-reformulated-dense` — E5 + AITeamVN; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-aiteamvn-extraction-anchors-reformulated-bm25` — E5 + AITeamVN; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-aiteamvn-raw-extraction-anchors-original-dense` — E5 + AITeamVN; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-aiteamvn-raw-extraction-anchors-original-bm25` — E5 + AITeamVN; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-aiteamvn-raw-extraction-anchors-reformulated-dense` — E5 + AITeamVN; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-aiteamvn-raw-extraction-anchors-reformulated-bm25` — E5 + AITeamVN; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### E5 + Jina

- [ ] `VlogQA/p3-e5-jina-raw-original-dense` — E5 + Jina; raw; original query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-jina-raw-original-bm25` — E5 + Jina; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-jina-raw-reformulated-dense` — E5 + Jina; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-jina-raw-reformulated-bm25` — E5 + Jina; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-jina-extraction-original-dense` — E5 + Jina; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-jina-extraction-original-bm25` — E5 + Jina; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-jina-extraction-reformulated-dense` — E5 + Jina; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-jina-extraction-reformulated-bm25` — E5 + Jina; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-jina-anchors-original-dense` — E5 + Jina; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-jina-anchors-original-bm25` — E5 + Jina; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-jina-anchors-reformulated-dense` — E5 + Jina; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-jina-anchors-reformulated-bm25` — E5 + Jina; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-jina-raw-extraction-original-dense` — E5 + Jina; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-jina-raw-extraction-original-bm25` — E5 + Jina; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-jina-raw-extraction-reformulated-dense` — E5 + Jina; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-jina-raw-extraction-reformulated-bm25` — E5 + Jina; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-jina-raw-anchors-original-dense` — E5 + Jina; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-jina-raw-anchors-original-bm25` — E5 + Jina; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-jina-raw-anchors-reformulated-dense` — E5 + Jina; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-jina-raw-anchors-reformulated-bm25` — E5 + Jina; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-jina-extraction-anchors-original-dense` — E5 + Jina; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-jina-extraction-anchors-original-bm25` — E5 + Jina; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-jina-extraction-anchors-reformulated-dense` — E5 + Jina; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-jina-extraction-anchors-reformulated-bm25` — E5 + Jina; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-jina-raw-extraction-anchors-original-dense` — E5 + Jina; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-jina-raw-extraction-anchors-original-bm25` — E5 + Jina; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-jina-raw-extraction-anchors-reformulated-dense` — E5 + Jina; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-jina-raw-extraction-anchors-reformulated-bm25` — E5 + Jina; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### OpenAI + AITeamVN

- [ ] `VlogQA/p3-openai-aiteamvn-raw-original-dense` — OpenAI + AITeamVN; raw; original query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-openai-aiteamvn-raw-original-bm25` — OpenAI + AITeamVN; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-openai-aiteamvn-raw-reformulated-dense` — OpenAI + AITeamVN; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-openai-aiteamvn-raw-reformulated-bm25` — OpenAI + AITeamVN; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-openai-aiteamvn-extraction-original-dense` — OpenAI + AITeamVN; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-openai-aiteamvn-extraction-original-bm25` — OpenAI + AITeamVN; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-openai-aiteamvn-extraction-reformulated-dense` — OpenAI + AITeamVN; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-openai-aiteamvn-extraction-reformulated-bm25` — OpenAI + AITeamVN; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-openai-aiteamvn-anchors-original-dense` — OpenAI + AITeamVN; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-openai-aiteamvn-anchors-original-bm25` — OpenAI + AITeamVN; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-openai-aiteamvn-anchors-reformulated-dense` — OpenAI + AITeamVN; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-openai-aiteamvn-anchors-reformulated-bm25` — OpenAI + AITeamVN; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-openai-aiteamvn-raw-extraction-original-dense` — OpenAI + AITeamVN; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-openai-aiteamvn-raw-extraction-original-bm25` — OpenAI + AITeamVN; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-openai-aiteamvn-raw-extraction-reformulated-dense` — OpenAI + AITeamVN; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-openai-aiteamvn-raw-extraction-reformulated-bm25` — OpenAI + AITeamVN; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-openai-aiteamvn-raw-anchors-original-dense` — OpenAI + AITeamVN; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-openai-aiteamvn-raw-anchors-original-bm25` — OpenAI + AITeamVN; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-openai-aiteamvn-raw-anchors-reformulated-dense` — OpenAI + AITeamVN; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-openai-aiteamvn-raw-anchors-reformulated-bm25` — OpenAI + AITeamVN; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-openai-aiteamvn-extraction-anchors-original-dense` — OpenAI + AITeamVN; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-openai-aiteamvn-extraction-anchors-original-bm25` — OpenAI + AITeamVN; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-openai-aiteamvn-extraction-anchors-reformulated-dense` — OpenAI + AITeamVN; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-openai-aiteamvn-extraction-anchors-reformulated-bm25` — OpenAI + AITeamVN; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-openai-aiteamvn-raw-extraction-anchors-original-dense` — OpenAI + AITeamVN; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-openai-aiteamvn-raw-extraction-anchors-original-bm25` — OpenAI + AITeamVN; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-openai-aiteamvn-raw-extraction-anchors-reformulated-dense` — OpenAI + AITeamVN; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-openai-aiteamvn-raw-extraction-anchors-reformulated-bm25` — OpenAI + AITeamVN; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### OpenAI + Jina

- [ ] `VlogQA/p3-openai-jina-raw-original-dense` — OpenAI + Jina; raw; original query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-openai-jina-raw-original-bm25` — OpenAI + Jina; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-openai-jina-raw-reformulated-dense` — OpenAI + Jina; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-openai-jina-raw-reformulated-bm25` — OpenAI + Jina; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-openai-jina-extraction-original-dense` — OpenAI + Jina; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-openai-jina-extraction-original-bm25` — OpenAI + Jina; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-openai-jina-extraction-reformulated-dense` — OpenAI + Jina; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-openai-jina-extraction-reformulated-bm25` — OpenAI + Jina; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-openai-jina-anchors-original-dense` — OpenAI + Jina; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-openai-jina-anchors-original-bm25` — OpenAI + Jina; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-openai-jina-anchors-reformulated-dense` — OpenAI + Jina; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-openai-jina-anchors-reformulated-bm25` — OpenAI + Jina; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-openai-jina-raw-extraction-original-dense` — OpenAI + Jina; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-openai-jina-raw-extraction-original-bm25` — OpenAI + Jina; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-openai-jina-raw-extraction-reformulated-dense` — OpenAI + Jina; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-openai-jina-raw-extraction-reformulated-bm25` — OpenAI + Jina; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-openai-jina-raw-anchors-original-dense` — OpenAI + Jina; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-openai-jina-raw-anchors-original-bm25` — OpenAI + Jina; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-openai-jina-raw-anchors-reformulated-dense` — OpenAI + Jina; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-openai-jina-raw-anchors-reformulated-bm25` — OpenAI + Jina; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-openai-jina-extraction-anchors-original-dense` — OpenAI + Jina; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-openai-jina-extraction-anchors-original-bm25` — OpenAI + Jina; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-openai-jina-extraction-anchors-reformulated-dense` — OpenAI + Jina; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-openai-jina-extraction-anchors-reformulated-bm25` — OpenAI + Jina; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-openai-jina-raw-extraction-anchors-original-dense` — OpenAI + Jina; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-openai-jina-raw-extraction-anchors-original-bm25` — OpenAI + Jina; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-openai-jina-raw-extraction-anchors-reformulated-dense` — OpenAI + Jina; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-openai-jina-raw-extraction-anchors-reformulated-bm25` — OpenAI + Jina; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### AITeamVN + Jina

- [ ] `VlogQA/p3-aiteamvn-jina-raw-original-dense` — AITeamVN + Jina; raw; original query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-aiteamvn-jina-raw-original-bm25` — AITeamVN + Jina; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-aiteamvn-jina-raw-reformulated-dense` — AITeamVN + Jina; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-aiteamvn-jina-raw-reformulated-bm25` — AITeamVN + Jina; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-aiteamvn-jina-extraction-original-dense` — AITeamVN + Jina; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-aiteamvn-jina-extraction-original-bm25` — AITeamVN + Jina; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-aiteamvn-jina-extraction-reformulated-dense` — AITeamVN + Jina; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-aiteamvn-jina-extraction-reformulated-bm25` — AITeamVN + Jina; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-aiteamvn-jina-anchors-original-dense` — AITeamVN + Jina; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-aiteamvn-jina-anchors-original-bm25` — AITeamVN + Jina; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-aiteamvn-jina-anchors-reformulated-dense` — AITeamVN + Jina; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-aiteamvn-jina-anchors-reformulated-bm25` — AITeamVN + Jina; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-aiteamvn-jina-raw-extraction-original-dense` — AITeamVN + Jina; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-aiteamvn-jina-raw-extraction-original-bm25` — AITeamVN + Jina; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-aiteamvn-jina-raw-extraction-reformulated-dense` — AITeamVN + Jina; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-aiteamvn-jina-raw-extraction-reformulated-bm25` — AITeamVN + Jina; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-aiteamvn-jina-raw-anchors-original-dense` — AITeamVN + Jina; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-aiteamvn-jina-raw-anchors-original-bm25` — AITeamVN + Jina; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-aiteamvn-jina-raw-anchors-reformulated-dense` — AITeamVN + Jina; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-aiteamvn-jina-raw-anchors-reformulated-bm25` — AITeamVN + Jina; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-aiteamvn-jina-extraction-anchors-original-dense` — AITeamVN + Jina; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-aiteamvn-jina-extraction-anchors-original-bm25` — AITeamVN + Jina; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-aiteamvn-jina-extraction-anchors-reformulated-dense` — AITeamVN + Jina; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-aiteamvn-jina-extraction-anchors-reformulated-bm25` — AITeamVN + Jina; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-aiteamvn-jina-raw-extraction-anchors-original-dense` — AITeamVN + Jina; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-aiteamvn-jina-raw-extraction-anchors-original-bm25` — AITeamVN + Jina; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-aiteamvn-jina-raw-extraction-anchors-reformulated-dense` — AITeamVN + Jina; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-aiteamvn-jina-raw-extraction-anchors-reformulated-bm25` — AITeamVN + Jina; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### E5 + OpenAI + AITeamVN

- [ ] `VlogQA/p3-e5-openai-aiteamvn-raw-original-dense` — E5 + OpenAI + AITeamVN; raw; original query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-openai-aiteamvn-raw-original-bm25` — E5 + OpenAI + AITeamVN; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-openai-aiteamvn-raw-reformulated-dense` — E5 + OpenAI + AITeamVN; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-openai-aiteamvn-raw-reformulated-bm25` — E5 + OpenAI + AITeamVN; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-openai-aiteamvn-extraction-original-dense` — E5 + OpenAI + AITeamVN; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-openai-aiteamvn-extraction-original-bm25` — E5 + OpenAI + AITeamVN; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-openai-aiteamvn-extraction-reformulated-dense` — E5 + OpenAI + AITeamVN; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-openai-aiteamvn-extraction-reformulated-bm25` — E5 + OpenAI + AITeamVN; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-openai-aiteamvn-anchors-original-dense` — E5 + OpenAI + AITeamVN; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-openai-aiteamvn-anchors-original-bm25` — E5 + OpenAI + AITeamVN; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-openai-aiteamvn-anchors-reformulated-dense` — E5 + OpenAI + AITeamVN; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-openai-aiteamvn-anchors-reformulated-bm25` — E5 + OpenAI + AITeamVN; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-openai-aiteamvn-raw-extraction-original-dense` — E5 + OpenAI + AITeamVN; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-openai-aiteamvn-raw-extraction-original-bm25` — E5 + OpenAI + AITeamVN; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-openai-aiteamvn-raw-extraction-reformulated-dense` — E5 + OpenAI + AITeamVN; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-openai-aiteamvn-raw-extraction-reformulated-bm25` — E5 + OpenAI + AITeamVN; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-openai-aiteamvn-raw-anchors-original-dense` — E5 + OpenAI + AITeamVN; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-openai-aiteamvn-raw-anchors-original-bm25` — E5 + OpenAI + AITeamVN; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-openai-aiteamvn-raw-anchors-reformulated-dense` — E5 + OpenAI + AITeamVN; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-openai-aiteamvn-raw-anchors-reformulated-bm25` — E5 + OpenAI + AITeamVN; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-openai-aiteamvn-extraction-anchors-original-dense` — E5 + OpenAI + AITeamVN; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-openai-aiteamvn-extraction-anchors-original-bm25` — E5 + OpenAI + AITeamVN; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-openai-aiteamvn-extraction-anchors-reformulated-dense` — E5 + OpenAI + AITeamVN; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-openai-aiteamvn-extraction-anchors-reformulated-bm25` — E5 + OpenAI + AITeamVN; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-openai-aiteamvn-raw-extraction-anchors-original-dense` — E5 + OpenAI + AITeamVN; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-openai-aiteamvn-raw-extraction-anchors-original-bm25` — E5 + OpenAI + AITeamVN; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-openai-aiteamvn-raw-extraction-anchors-reformulated-dense` — E5 + OpenAI + AITeamVN; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-openai-aiteamvn-raw-extraction-anchors-reformulated-bm25` — E5 + OpenAI + AITeamVN; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### E5 + OpenAI + Jina

- [ ] `VlogQA/p3-e5-openai-jina-raw-original-dense` — E5 + OpenAI + Jina; raw; original query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-openai-jina-raw-original-bm25` — E5 + OpenAI + Jina; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-openai-jina-raw-reformulated-dense` — E5 + OpenAI + Jina; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-openai-jina-raw-reformulated-bm25` — E5 + OpenAI + Jina; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-openai-jina-extraction-original-dense` — E5 + OpenAI + Jina; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-openai-jina-extraction-original-bm25` — E5 + OpenAI + Jina; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-openai-jina-extraction-reformulated-dense` — E5 + OpenAI + Jina; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-openai-jina-extraction-reformulated-bm25` — E5 + OpenAI + Jina; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-openai-jina-anchors-original-dense` — E5 + OpenAI + Jina; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-openai-jina-anchors-original-bm25` — E5 + OpenAI + Jina; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-openai-jina-anchors-reformulated-dense` — E5 + OpenAI + Jina; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-openai-jina-anchors-reformulated-bm25` — E5 + OpenAI + Jina; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-openai-jina-raw-extraction-original-dense` — E5 + OpenAI + Jina; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-openai-jina-raw-extraction-original-bm25` — E5 + OpenAI + Jina; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-openai-jina-raw-extraction-reformulated-dense` — E5 + OpenAI + Jina; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-openai-jina-raw-extraction-reformulated-bm25` — E5 + OpenAI + Jina; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-openai-jina-raw-anchors-original-dense` — E5 + OpenAI + Jina; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-openai-jina-raw-anchors-original-bm25` — E5 + OpenAI + Jina; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-openai-jina-raw-anchors-reformulated-dense` — E5 + OpenAI + Jina; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-openai-jina-raw-anchors-reformulated-bm25` — E5 + OpenAI + Jina; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-openai-jina-extraction-anchors-original-dense` — E5 + OpenAI + Jina; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-openai-jina-extraction-anchors-original-bm25` — E5 + OpenAI + Jina; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-openai-jina-extraction-anchors-reformulated-dense` — E5 + OpenAI + Jina; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-openai-jina-extraction-anchors-reformulated-bm25` — E5 + OpenAI + Jina; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-openai-jina-raw-extraction-anchors-original-dense` — E5 + OpenAI + Jina; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-openai-jina-raw-extraction-anchors-original-bm25` — E5 + OpenAI + Jina; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-openai-jina-raw-extraction-anchors-reformulated-dense` — E5 + OpenAI + Jina; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-openai-jina-raw-extraction-anchors-reformulated-bm25` — E5 + OpenAI + Jina; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### E5 + AITeamVN + Jina

- [ ] `VlogQA/p3-e5-aiteamvn-jina-raw-original-dense` — E5 + AITeamVN + Jina; raw; original query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-aiteamvn-jina-raw-original-bm25` — E5 + AITeamVN + Jina; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-aiteamvn-jina-raw-reformulated-dense` — E5 + AITeamVN + Jina; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-aiteamvn-jina-raw-reformulated-bm25` — E5 + AITeamVN + Jina; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-aiteamvn-jina-extraction-original-dense` — E5 + AITeamVN + Jina; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-aiteamvn-jina-extraction-original-bm25` — E5 + AITeamVN + Jina; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-aiteamvn-jina-extraction-reformulated-dense` — E5 + AITeamVN + Jina; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-aiteamvn-jina-extraction-reformulated-bm25` — E5 + AITeamVN + Jina; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-aiteamvn-jina-anchors-original-dense` — E5 + AITeamVN + Jina; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-aiteamvn-jina-anchors-original-bm25` — E5 + AITeamVN + Jina; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-aiteamvn-jina-anchors-reformulated-dense` — E5 + AITeamVN + Jina; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-aiteamvn-jina-anchors-reformulated-bm25` — E5 + AITeamVN + Jina; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-aiteamvn-jina-raw-extraction-original-dense` — E5 + AITeamVN + Jina; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-aiteamvn-jina-raw-extraction-original-bm25` — E5 + AITeamVN + Jina; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-aiteamvn-jina-raw-extraction-reformulated-dense` — E5 + AITeamVN + Jina; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-aiteamvn-jina-raw-extraction-reformulated-bm25` — E5 + AITeamVN + Jina; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-aiteamvn-jina-raw-anchors-original-dense` — E5 + AITeamVN + Jina; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-aiteamvn-jina-raw-anchors-original-bm25` — E5 + AITeamVN + Jina; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-aiteamvn-jina-raw-anchors-reformulated-dense` — E5 + AITeamVN + Jina; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-aiteamvn-jina-raw-anchors-reformulated-bm25` — E5 + AITeamVN + Jina; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-aiteamvn-jina-extraction-anchors-original-dense` — E5 + AITeamVN + Jina; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-aiteamvn-jina-extraction-anchors-original-bm25` — E5 + AITeamVN + Jina; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-aiteamvn-jina-extraction-anchors-reformulated-dense` — E5 + AITeamVN + Jina; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-aiteamvn-jina-extraction-anchors-reformulated-bm25` — E5 + AITeamVN + Jina; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-aiteamvn-jina-raw-extraction-anchors-original-dense` — E5 + AITeamVN + Jina; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-aiteamvn-jina-raw-extraction-anchors-original-bm25` — E5 + AITeamVN + Jina; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-aiteamvn-jina-raw-extraction-anchors-reformulated-dense` — E5 + AITeamVN + Jina; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-aiteamvn-jina-raw-extraction-anchors-reformulated-bm25` — E5 + AITeamVN + Jina; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### OpenAI + AITeamVN + Jina

- [ ] `VlogQA/p3-openai-aiteamvn-jina-raw-original-dense` — OpenAI + AITeamVN + Jina; raw; original query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-openai-aiteamvn-jina-raw-original-bm25` — OpenAI + AITeamVN + Jina; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-openai-aiteamvn-jina-raw-reformulated-dense` — OpenAI + AITeamVN + Jina; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-openai-aiteamvn-jina-raw-reformulated-bm25` — OpenAI + AITeamVN + Jina; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-openai-aiteamvn-jina-extraction-original-dense` — OpenAI + AITeamVN + Jina; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-openai-aiteamvn-jina-extraction-original-bm25` — OpenAI + AITeamVN + Jina; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-openai-aiteamvn-jina-extraction-reformulated-dense` — OpenAI + AITeamVN + Jina; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-openai-aiteamvn-jina-extraction-reformulated-bm25` — OpenAI + AITeamVN + Jina; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-openai-aiteamvn-jina-anchors-original-dense` — OpenAI + AITeamVN + Jina; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-openai-aiteamvn-jina-anchors-original-bm25` — OpenAI + AITeamVN + Jina; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-openai-aiteamvn-jina-anchors-reformulated-dense` — OpenAI + AITeamVN + Jina; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-openai-aiteamvn-jina-anchors-reformulated-bm25` — OpenAI + AITeamVN + Jina; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-openai-aiteamvn-jina-raw-extraction-original-dense` — OpenAI + AITeamVN + Jina; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-openai-aiteamvn-jina-raw-extraction-original-bm25` — OpenAI + AITeamVN + Jina; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-openai-aiteamvn-jina-raw-extraction-reformulated-dense` — OpenAI + AITeamVN + Jina; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-openai-aiteamvn-jina-raw-extraction-reformulated-bm25` — OpenAI + AITeamVN + Jina; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-openai-aiteamvn-jina-raw-anchors-original-dense` — OpenAI + AITeamVN + Jina; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-openai-aiteamvn-jina-raw-anchors-original-bm25` — OpenAI + AITeamVN + Jina; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-openai-aiteamvn-jina-raw-anchors-reformulated-dense` — OpenAI + AITeamVN + Jina; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-openai-aiteamvn-jina-raw-anchors-reformulated-bm25` — OpenAI + AITeamVN + Jina; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-openai-aiteamvn-jina-extraction-anchors-original-dense` — OpenAI + AITeamVN + Jina; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-openai-aiteamvn-jina-extraction-anchors-original-bm25` — OpenAI + AITeamVN + Jina; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-openai-aiteamvn-jina-extraction-anchors-reformulated-dense` — OpenAI + AITeamVN + Jina; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-openai-aiteamvn-jina-extraction-anchors-reformulated-bm25` — OpenAI + AITeamVN + Jina; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-openai-aiteamvn-jina-raw-extraction-anchors-original-dense` — OpenAI + AITeamVN + Jina; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-openai-aiteamvn-jina-raw-extraction-anchors-original-bm25` — OpenAI + AITeamVN + Jina; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-openai-aiteamvn-jina-raw-extraction-anchors-reformulated-dense` — OpenAI + AITeamVN + Jina; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-openai-aiteamvn-jina-raw-extraction-anchors-reformulated-bm25` — OpenAI + AITeamVN + Jina; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### E5 + OpenAI + AITeamVN + Jina

- [ ] `VlogQA/p3-e5-openai-aiteamvn-jina-raw-original-dense` — E5 + OpenAI + AITeamVN + Jina; raw; original query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-openai-aiteamvn-jina-raw-original-bm25` — E5 + OpenAI + AITeamVN + Jina; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-openai-aiteamvn-jina-raw-reformulated-dense` — E5 + OpenAI + AITeamVN + Jina; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-openai-aiteamvn-jina-raw-reformulated-bm25` — E5 + OpenAI + AITeamVN + Jina; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-openai-aiteamvn-jina-extraction-original-dense` — E5 + OpenAI + AITeamVN + Jina; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-openai-aiteamvn-jina-extraction-original-bm25` — E5 + OpenAI + AITeamVN + Jina; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-openai-aiteamvn-jina-extraction-reformulated-dense` — E5 + OpenAI + AITeamVN + Jina; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-openai-aiteamvn-jina-extraction-reformulated-bm25` — E5 + OpenAI + AITeamVN + Jina; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-openai-aiteamvn-jina-anchors-original-dense` — E5 + OpenAI + AITeamVN + Jina; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-openai-aiteamvn-jina-anchors-original-bm25` — E5 + OpenAI + AITeamVN + Jina; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-openai-aiteamvn-jina-anchors-reformulated-dense` — E5 + OpenAI + AITeamVN + Jina; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-openai-aiteamvn-jina-anchors-reformulated-bm25` — E5 + OpenAI + AITeamVN + Jina; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-openai-aiteamvn-jina-raw-extraction-original-dense` — E5 + OpenAI + AITeamVN + Jina; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-openai-aiteamvn-jina-raw-extraction-original-bm25` — E5 + OpenAI + AITeamVN + Jina; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-openai-aiteamvn-jina-raw-extraction-reformulated-dense` — E5 + OpenAI + AITeamVN + Jina; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-openai-aiteamvn-jina-raw-extraction-reformulated-bm25` — E5 + OpenAI + AITeamVN + Jina; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-openai-aiteamvn-jina-raw-anchors-original-dense` — E5 + OpenAI + AITeamVN + Jina; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-openai-aiteamvn-jina-raw-anchors-original-bm25` — E5 + OpenAI + AITeamVN + Jina; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-openai-aiteamvn-jina-raw-anchors-reformulated-dense` — E5 + OpenAI + AITeamVN + Jina; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-openai-aiteamvn-jina-raw-anchors-reformulated-bm25` — E5 + OpenAI + AITeamVN + Jina; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-openai-aiteamvn-jina-extraction-anchors-original-dense` — E5 + OpenAI + AITeamVN + Jina; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-openai-aiteamvn-jina-extraction-anchors-original-bm25` — E5 + OpenAI + AITeamVN + Jina; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-openai-aiteamvn-jina-extraction-anchors-reformulated-dense` — E5 + OpenAI + AITeamVN + Jina; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-openai-aiteamvn-jina-extraction-anchors-reformulated-bm25` — E5 + OpenAI + AITeamVN + Jina; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-openai-aiteamvn-jina-raw-extraction-anchors-original-dense` — E5 + OpenAI + AITeamVN + Jina; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-openai-aiteamvn-jina-raw-extraction-anchors-original-bm25` — E5 + OpenAI + AITeamVN + Jina; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-openai-aiteamvn-jina-raw-extraction-anchors-reformulated-dense` — E5 + OpenAI + AITeamVN + Jina; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `VlogQA/p3-e5-openai-aiteamvn-jina-raw-extraction-anchors-reformulated-bm25` — E5 + OpenAI + AITeamVN + Jina; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.

#### ViRe4MRC — 372 experiments

##### E5

- [ ] `ViRe4MRC/p3-e5-raw-extraction-original-dense` — E5; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-raw-extraction-original-bm25` — E5; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-raw-extraction-reformulated-dense` — E5; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-raw-extraction-reformulated-bm25` — E5; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-raw-anchors-original-dense` — E5; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-raw-anchors-original-bm25` — E5; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-raw-anchors-reformulated-dense` — E5; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-raw-anchors-reformulated-bm25` — E5; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-extraction-anchors-original-dense` — E5; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-extraction-anchors-original-bm25` — E5; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-extraction-anchors-reformulated-dense` — E5; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-extraction-anchors-reformulated-bm25` — E5; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-raw-extraction-anchors-original-dense` — E5; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-raw-extraction-anchors-original-bm25` — E5; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-raw-extraction-anchors-reformulated-dense` — E5; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-raw-extraction-anchors-reformulated-bm25` — E5; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### OpenAI

- [ ] `ViRe4MRC/p3-openai-raw-extraction-original-dense` — OpenAI; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-openai-raw-extraction-original-bm25` — OpenAI; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-openai-raw-extraction-reformulated-dense` — OpenAI; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-openai-raw-extraction-reformulated-bm25` — OpenAI; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-openai-raw-anchors-original-dense` — OpenAI; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-openai-raw-anchors-original-bm25` — OpenAI; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-openai-raw-anchors-reformulated-dense` — OpenAI; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-openai-raw-anchors-reformulated-bm25` — OpenAI; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-openai-extraction-anchors-original-dense` — OpenAI; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-openai-extraction-anchors-original-bm25` — OpenAI; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-openai-extraction-anchors-reformulated-dense` — OpenAI; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-openai-extraction-anchors-reformulated-bm25` — OpenAI; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-openai-raw-extraction-anchors-original-dense` — OpenAI; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-openai-raw-extraction-anchors-original-bm25` — OpenAI; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-openai-raw-extraction-anchors-reformulated-dense` — OpenAI; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-openai-raw-extraction-anchors-reformulated-bm25` — OpenAI; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### AITeamVN

- [ ] `ViRe4MRC/p3-aiteamvn-raw-extraction-original-dense` — AITeamVN; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-aiteamvn-raw-extraction-original-bm25` — AITeamVN; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-aiteamvn-raw-extraction-reformulated-dense` — AITeamVN; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-aiteamvn-raw-extraction-reformulated-bm25` — AITeamVN; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-aiteamvn-raw-anchors-original-dense` — AITeamVN; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-aiteamvn-raw-anchors-original-bm25` — AITeamVN; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-aiteamvn-raw-anchors-reformulated-dense` — AITeamVN; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-aiteamvn-raw-anchors-reformulated-bm25` — AITeamVN; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-aiteamvn-extraction-anchors-original-dense` — AITeamVN; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-aiteamvn-extraction-anchors-original-bm25` — AITeamVN; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-aiteamvn-extraction-anchors-reformulated-dense` — AITeamVN; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-aiteamvn-extraction-anchors-reformulated-bm25` — AITeamVN; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-aiteamvn-raw-extraction-anchors-original-dense` — AITeamVN; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-aiteamvn-raw-extraction-anchors-original-bm25` — AITeamVN; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-aiteamvn-raw-extraction-anchors-reformulated-dense` — AITeamVN; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-aiteamvn-raw-extraction-anchors-reformulated-bm25` — AITeamVN; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### Jina

- [ ] `ViRe4MRC/p3-jina-raw-extraction-original-dense` — Jina; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-jina-raw-extraction-original-bm25` — Jina; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-jina-raw-extraction-reformulated-dense` — Jina; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-jina-raw-extraction-reformulated-bm25` — Jina; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-jina-raw-anchors-original-dense` — Jina; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-jina-raw-anchors-original-bm25` — Jina; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-jina-raw-anchors-reformulated-dense` — Jina; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-jina-raw-anchors-reformulated-bm25` — Jina; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-jina-extraction-anchors-original-dense` — Jina; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-jina-extraction-anchors-original-bm25` — Jina; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-jina-extraction-anchors-reformulated-dense` — Jina; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-jina-extraction-anchors-reformulated-bm25` — Jina; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-jina-raw-extraction-anchors-original-dense` — Jina; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-jina-raw-extraction-anchors-original-bm25` — Jina; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-jina-raw-extraction-anchors-reformulated-dense` — Jina; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-jina-raw-extraction-anchors-reformulated-bm25` — Jina; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### E5 + OpenAI

- [ ] `ViRe4MRC/p3-e5-openai-raw-original-dense` — E5 + OpenAI; raw; original query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-openai-raw-original-bm25` — E5 + OpenAI; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-openai-raw-reformulated-dense` — E5 + OpenAI; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-openai-raw-reformulated-bm25` — E5 + OpenAI; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-openai-extraction-original-dense` — E5 + OpenAI; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-openai-extraction-original-bm25` — E5 + OpenAI; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-openai-extraction-reformulated-dense` — E5 + OpenAI; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-openai-extraction-reformulated-bm25` — E5 + OpenAI; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-openai-anchors-original-dense` — E5 + OpenAI; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-openai-anchors-original-bm25` — E5 + OpenAI; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-openai-anchors-reformulated-dense` — E5 + OpenAI; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-openai-anchors-reformulated-bm25` — E5 + OpenAI; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-openai-raw-extraction-original-dense` — E5 + OpenAI; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-openai-raw-extraction-original-bm25` — E5 + OpenAI; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-openai-raw-extraction-reformulated-dense` — E5 + OpenAI; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-openai-raw-extraction-reformulated-bm25` — E5 + OpenAI; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-openai-raw-anchors-original-dense` — E5 + OpenAI; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-openai-raw-anchors-original-bm25` — E5 + OpenAI; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-openai-raw-anchors-reformulated-dense` — E5 + OpenAI; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-openai-raw-anchors-reformulated-bm25` — E5 + OpenAI; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-openai-extraction-anchors-original-dense` — E5 + OpenAI; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-openai-extraction-anchors-original-bm25` — E5 + OpenAI; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-openai-extraction-anchors-reformulated-dense` — E5 + OpenAI; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-openai-extraction-anchors-reformulated-bm25` — E5 + OpenAI; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-openai-raw-extraction-anchors-original-dense` — E5 + OpenAI; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-openai-raw-extraction-anchors-original-bm25` — E5 + OpenAI; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-openai-raw-extraction-anchors-reformulated-dense` — E5 + OpenAI; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-openai-raw-extraction-anchors-reformulated-bm25` — E5 + OpenAI; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### E5 + AITeamVN

- [ ] `ViRe4MRC/p3-e5-aiteamvn-raw-original-dense` — E5 + AITeamVN; raw; original query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-aiteamvn-raw-original-bm25` — E5 + AITeamVN; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-aiteamvn-raw-reformulated-dense` — E5 + AITeamVN; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-aiteamvn-raw-reformulated-bm25` — E5 + AITeamVN; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-aiteamvn-extraction-original-dense` — E5 + AITeamVN; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-aiteamvn-extraction-original-bm25` — E5 + AITeamVN; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-aiteamvn-extraction-reformulated-dense` — E5 + AITeamVN; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-aiteamvn-extraction-reformulated-bm25` — E5 + AITeamVN; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-aiteamvn-anchors-original-dense` — E5 + AITeamVN; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-aiteamvn-anchors-original-bm25` — E5 + AITeamVN; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-aiteamvn-anchors-reformulated-dense` — E5 + AITeamVN; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-aiteamvn-anchors-reformulated-bm25` — E5 + AITeamVN; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-aiteamvn-raw-extraction-original-dense` — E5 + AITeamVN; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-aiteamvn-raw-extraction-original-bm25` — E5 + AITeamVN; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-aiteamvn-raw-extraction-reformulated-dense` — E5 + AITeamVN; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-aiteamvn-raw-extraction-reformulated-bm25` — E5 + AITeamVN; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-aiteamvn-raw-anchors-original-dense` — E5 + AITeamVN; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-aiteamvn-raw-anchors-original-bm25` — E5 + AITeamVN; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-aiteamvn-raw-anchors-reformulated-dense` — E5 + AITeamVN; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-aiteamvn-raw-anchors-reformulated-bm25` — E5 + AITeamVN; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-aiteamvn-extraction-anchors-original-dense` — E5 + AITeamVN; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-aiteamvn-extraction-anchors-original-bm25` — E5 + AITeamVN; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-aiteamvn-extraction-anchors-reformulated-dense` — E5 + AITeamVN; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-aiteamvn-extraction-anchors-reformulated-bm25` — E5 + AITeamVN; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-aiteamvn-raw-extraction-anchors-original-dense` — E5 + AITeamVN; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-aiteamvn-raw-extraction-anchors-original-bm25` — E5 + AITeamVN; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-aiteamvn-raw-extraction-anchors-reformulated-dense` — E5 + AITeamVN; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-aiteamvn-raw-extraction-anchors-reformulated-bm25` — E5 + AITeamVN; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### E5 + Jina

- [ ] `ViRe4MRC/p3-e5-jina-raw-original-dense` — E5 + Jina; raw; original query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-jina-raw-original-bm25` — E5 + Jina; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-jina-raw-reformulated-dense` — E5 + Jina; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-jina-raw-reformulated-bm25` — E5 + Jina; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-jina-extraction-original-dense` — E5 + Jina; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-jina-extraction-original-bm25` — E5 + Jina; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-jina-extraction-reformulated-dense` — E5 + Jina; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-jina-extraction-reformulated-bm25` — E5 + Jina; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-jina-anchors-original-dense` — E5 + Jina; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-jina-anchors-original-bm25` — E5 + Jina; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-jina-anchors-reformulated-dense` — E5 + Jina; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-jina-anchors-reformulated-bm25` — E5 + Jina; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-jina-raw-extraction-original-dense` — E5 + Jina; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-jina-raw-extraction-original-bm25` — E5 + Jina; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-jina-raw-extraction-reformulated-dense` — E5 + Jina; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-jina-raw-extraction-reformulated-bm25` — E5 + Jina; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-jina-raw-anchors-original-dense` — E5 + Jina; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-jina-raw-anchors-original-bm25` — E5 + Jina; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-jina-raw-anchors-reformulated-dense` — E5 + Jina; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-jina-raw-anchors-reformulated-bm25` — E5 + Jina; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-jina-extraction-anchors-original-dense` — E5 + Jina; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-jina-extraction-anchors-original-bm25` — E5 + Jina; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-jina-extraction-anchors-reformulated-dense` — E5 + Jina; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-jina-extraction-anchors-reformulated-bm25` — E5 + Jina; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-jina-raw-extraction-anchors-original-dense` — E5 + Jina; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-jina-raw-extraction-anchors-original-bm25` — E5 + Jina; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-jina-raw-extraction-anchors-reformulated-dense` — E5 + Jina; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-jina-raw-extraction-anchors-reformulated-bm25` — E5 + Jina; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### OpenAI + AITeamVN

- [ ] `ViRe4MRC/p3-openai-aiteamvn-raw-original-dense` — OpenAI + AITeamVN; raw; original query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-openai-aiteamvn-raw-original-bm25` — OpenAI + AITeamVN; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-openai-aiteamvn-raw-reformulated-dense` — OpenAI + AITeamVN; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-openai-aiteamvn-raw-reformulated-bm25` — OpenAI + AITeamVN; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-openai-aiteamvn-extraction-original-dense` — OpenAI + AITeamVN; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-openai-aiteamvn-extraction-original-bm25` — OpenAI + AITeamVN; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-openai-aiteamvn-extraction-reformulated-dense` — OpenAI + AITeamVN; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-openai-aiteamvn-extraction-reformulated-bm25` — OpenAI + AITeamVN; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-openai-aiteamvn-anchors-original-dense` — OpenAI + AITeamVN; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-openai-aiteamvn-anchors-original-bm25` — OpenAI + AITeamVN; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-openai-aiteamvn-anchors-reformulated-dense` — OpenAI + AITeamVN; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-openai-aiteamvn-anchors-reformulated-bm25` — OpenAI + AITeamVN; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-openai-aiteamvn-raw-extraction-original-dense` — OpenAI + AITeamVN; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-openai-aiteamvn-raw-extraction-original-bm25` — OpenAI + AITeamVN; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-openai-aiteamvn-raw-extraction-reformulated-dense` — OpenAI + AITeamVN; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-openai-aiteamvn-raw-extraction-reformulated-bm25` — OpenAI + AITeamVN; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-openai-aiteamvn-raw-anchors-original-dense` — OpenAI + AITeamVN; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-openai-aiteamvn-raw-anchors-original-bm25` — OpenAI + AITeamVN; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-openai-aiteamvn-raw-anchors-reformulated-dense` — OpenAI + AITeamVN; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-openai-aiteamvn-raw-anchors-reformulated-bm25` — OpenAI + AITeamVN; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-openai-aiteamvn-extraction-anchors-original-dense` — OpenAI + AITeamVN; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-openai-aiteamvn-extraction-anchors-original-bm25` — OpenAI + AITeamVN; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-openai-aiteamvn-extraction-anchors-reformulated-dense` — OpenAI + AITeamVN; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-openai-aiteamvn-extraction-anchors-reformulated-bm25` — OpenAI + AITeamVN; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-openai-aiteamvn-raw-extraction-anchors-original-dense` — OpenAI + AITeamVN; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-openai-aiteamvn-raw-extraction-anchors-original-bm25` — OpenAI + AITeamVN; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-openai-aiteamvn-raw-extraction-anchors-reformulated-dense` — OpenAI + AITeamVN; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-openai-aiteamvn-raw-extraction-anchors-reformulated-bm25` — OpenAI + AITeamVN; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### OpenAI + Jina

- [ ] `ViRe4MRC/p3-openai-jina-raw-original-dense` — OpenAI + Jina; raw; original query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-openai-jina-raw-original-bm25` — OpenAI + Jina; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-openai-jina-raw-reformulated-dense` — OpenAI + Jina; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-openai-jina-raw-reformulated-bm25` — OpenAI + Jina; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-openai-jina-extraction-original-dense` — OpenAI + Jina; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-openai-jina-extraction-original-bm25` — OpenAI + Jina; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-openai-jina-extraction-reformulated-dense` — OpenAI + Jina; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-openai-jina-extraction-reformulated-bm25` — OpenAI + Jina; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-openai-jina-anchors-original-dense` — OpenAI + Jina; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-openai-jina-anchors-original-bm25` — OpenAI + Jina; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-openai-jina-anchors-reformulated-dense` — OpenAI + Jina; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-openai-jina-anchors-reformulated-bm25` — OpenAI + Jina; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-openai-jina-raw-extraction-original-dense` — OpenAI + Jina; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-openai-jina-raw-extraction-original-bm25` — OpenAI + Jina; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-openai-jina-raw-extraction-reformulated-dense` — OpenAI + Jina; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-openai-jina-raw-extraction-reformulated-bm25` — OpenAI + Jina; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-openai-jina-raw-anchors-original-dense` — OpenAI + Jina; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-openai-jina-raw-anchors-original-bm25` — OpenAI + Jina; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-openai-jina-raw-anchors-reformulated-dense` — OpenAI + Jina; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-openai-jina-raw-anchors-reformulated-bm25` — OpenAI + Jina; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-openai-jina-extraction-anchors-original-dense` — OpenAI + Jina; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-openai-jina-extraction-anchors-original-bm25` — OpenAI + Jina; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-openai-jina-extraction-anchors-reformulated-dense` — OpenAI + Jina; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-openai-jina-extraction-anchors-reformulated-bm25` — OpenAI + Jina; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-openai-jina-raw-extraction-anchors-original-dense` — OpenAI + Jina; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-openai-jina-raw-extraction-anchors-original-bm25` — OpenAI + Jina; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-openai-jina-raw-extraction-anchors-reformulated-dense` — OpenAI + Jina; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-openai-jina-raw-extraction-anchors-reformulated-bm25` — OpenAI + Jina; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### AITeamVN + Jina

- [ ] `ViRe4MRC/p3-aiteamvn-jina-raw-original-dense` — AITeamVN + Jina; raw; original query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-aiteamvn-jina-raw-original-bm25` — AITeamVN + Jina; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-aiteamvn-jina-raw-reformulated-dense` — AITeamVN + Jina; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-aiteamvn-jina-raw-reformulated-bm25` — AITeamVN + Jina; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-aiteamvn-jina-extraction-original-dense` — AITeamVN + Jina; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-aiteamvn-jina-extraction-original-bm25` — AITeamVN + Jina; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-aiteamvn-jina-extraction-reformulated-dense` — AITeamVN + Jina; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-aiteamvn-jina-extraction-reformulated-bm25` — AITeamVN + Jina; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-aiteamvn-jina-anchors-original-dense` — AITeamVN + Jina; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-aiteamvn-jina-anchors-original-bm25` — AITeamVN + Jina; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-aiteamvn-jina-anchors-reformulated-dense` — AITeamVN + Jina; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-aiteamvn-jina-anchors-reformulated-bm25` — AITeamVN + Jina; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-aiteamvn-jina-raw-extraction-original-dense` — AITeamVN + Jina; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-aiteamvn-jina-raw-extraction-original-bm25` — AITeamVN + Jina; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-aiteamvn-jina-raw-extraction-reformulated-dense` — AITeamVN + Jina; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-aiteamvn-jina-raw-extraction-reformulated-bm25` — AITeamVN + Jina; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-aiteamvn-jina-raw-anchors-original-dense` — AITeamVN + Jina; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-aiteamvn-jina-raw-anchors-original-bm25` — AITeamVN + Jina; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-aiteamvn-jina-raw-anchors-reformulated-dense` — AITeamVN + Jina; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-aiteamvn-jina-raw-anchors-reformulated-bm25` — AITeamVN + Jina; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-aiteamvn-jina-extraction-anchors-original-dense` — AITeamVN + Jina; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-aiteamvn-jina-extraction-anchors-original-bm25` — AITeamVN + Jina; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-aiteamvn-jina-extraction-anchors-reformulated-dense` — AITeamVN + Jina; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-aiteamvn-jina-extraction-anchors-reformulated-bm25` — AITeamVN + Jina; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-aiteamvn-jina-raw-extraction-anchors-original-dense` — AITeamVN + Jina; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-aiteamvn-jina-raw-extraction-anchors-original-bm25` — AITeamVN + Jina; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-aiteamvn-jina-raw-extraction-anchors-reformulated-dense` — AITeamVN + Jina; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-aiteamvn-jina-raw-extraction-anchors-reformulated-bm25` — AITeamVN + Jina; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### E5 + OpenAI + AITeamVN

- [ ] `ViRe4MRC/p3-e5-openai-aiteamvn-raw-original-dense` — E5 + OpenAI + AITeamVN; raw; original query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-openai-aiteamvn-raw-original-bm25` — E5 + OpenAI + AITeamVN; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-openai-aiteamvn-raw-reformulated-dense` — E5 + OpenAI + AITeamVN; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-openai-aiteamvn-raw-reformulated-bm25` — E5 + OpenAI + AITeamVN; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-openai-aiteamvn-extraction-original-dense` — E5 + OpenAI + AITeamVN; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-openai-aiteamvn-extraction-original-bm25` — E5 + OpenAI + AITeamVN; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-openai-aiteamvn-extraction-reformulated-dense` — E5 + OpenAI + AITeamVN; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-openai-aiteamvn-extraction-reformulated-bm25` — E5 + OpenAI + AITeamVN; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-openai-aiteamvn-anchors-original-dense` — E5 + OpenAI + AITeamVN; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-openai-aiteamvn-anchors-original-bm25` — E5 + OpenAI + AITeamVN; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-openai-aiteamvn-anchors-reformulated-dense` — E5 + OpenAI + AITeamVN; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-openai-aiteamvn-anchors-reformulated-bm25` — E5 + OpenAI + AITeamVN; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-openai-aiteamvn-raw-extraction-original-dense` — E5 + OpenAI + AITeamVN; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-openai-aiteamvn-raw-extraction-original-bm25` — E5 + OpenAI + AITeamVN; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-openai-aiteamvn-raw-extraction-reformulated-dense` — E5 + OpenAI + AITeamVN; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-openai-aiteamvn-raw-extraction-reformulated-bm25` — E5 + OpenAI + AITeamVN; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-openai-aiteamvn-raw-anchors-original-dense` — E5 + OpenAI + AITeamVN; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-openai-aiteamvn-raw-anchors-original-bm25` — E5 + OpenAI + AITeamVN; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-openai-aiteamvn-raw-anchors-reformulated-dense` — E5 + OpenAI + AITeamVN; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-openai-aiteamvn-raw-anchors-reformulated-bm25` — E5 + OpenAI + AITeamVN; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-openai-aiteamvn-extraction-anchors-original-dense` — E5 + OpenAI + AITeamVN; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-openai-aiteamvn-extraction-anchors-original-bm25` — E5 + OpenAI + AITeamVN; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-openai-aiteamvn-extraction-anchors-reformulated-dense` — E5 + OpenAI + AITeamVN; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-openai-aiteamvn-extraction-anchors-reformulated-bm25` — E5 + OpenAI + AITeamVN; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-openai-aiteamvn-raw-extraction-anchors-original-dense` — E5 + OpenAI + AITeamVN; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-openai-aiteamvn-raw-extraction-anchors-original-bm25` — E5 + OpenAI + AITeamVN; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-openai-aiteamvn-raw-extraction-anchors-reformulated-dense` — E5 + OpenAI + AITeamVN; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-openai-aiteamvn-raw-extraction-anchors-reformulated-bm25` — E5 + OpenAI + AITeamVN; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### E5 + OpenAI + Jina

- [ ] `ViRe4MRC/p3-e5-openai-jina-raw-original-dense` — E5 + OpenAI + Jina; raw; original query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-openai-jina-raw-original-bm25` — E5 + OpenAI + Jina; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-openai-jina-raw-reformulated-dense` — E5 + OpenAI + Jina; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-openai-jina-raw-reformulated-bm25` — E5 + OpenAI + Jina; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-openai-jina-extraction-original-dense` — E5 + OpenAI + Jina; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-openai-jina-extraction-original-bm25` — E5 + OpenAI + Jina; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-openai-jina-extraction-reformulated-dense` — E5 + OpenAI + Jina; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-openai-jina-extraction-reformulated-bm25` — E5 + OpenAI + Jina; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-openai-jina-anchors-original-dense` — E5 + OpenAI + Jina; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-openai-jina-anchors-original-bm25` — E5 + OpenAI + Jina; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-openai-jina-anchors-reformulated-dense` — E5 + OpenAI + Jina; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-openai-jina-anchors-reformulated-bm25` — E5 + OpenAI + Jina; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-openai-jina-raw-extraction-original-dense` — E5 + OpenAI + Jina; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-openai-jina-raw-extraction-original-bm25` — E5 + OpenAI + Jina; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-openai-jina-raw-extraction-reformulated-dense` — E5 + OpenAI + Jina; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-openai-jina-raw-extraction-reformulated-bm25` — E5 + OpenAI + Jina; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-openai-jina-raw-anchors-original-dense` — E5 + OpenAI + Jina; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-openai-jina-raw-anchors-original-bm25` — E5 + OpenAI + Jina; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-openai-jina-raw-anchors-reformulated-dense` — E5 + OpenAI + Jina; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-openai-jina-raw-anchors-reformulated-bm25` — E5 + OpenAI + Jina; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-openai-jina-extraction-anchors-original-dense` — E5 + OpenAI + Jina; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-openai-jina-extraction-anchors-original-bm25` — E5 + OpenAI + Jina; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-openai-jina-extraction-anchors-reformulated-dense` — E5 + OpenAI + Jina; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-openai-jina-extraction-anchors-reformulated-bm25` — E5 + OpenAI + Jina; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-openai-jina-raw-extraction-anchors-original-dense` — E5 + OpenAI + Jina; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-openai-jina-raw-extraction-anchors-original-bm25` — E5 + OpenAI + Jina; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-openai-jina-raw-extraction-anchors-reformulated-dense` — E5 + OpenAI + Jina; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-openai-jina-raw-extraction-anchors-reformulated-bm25` — E5 + OpenAI + Jina; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### E5 + AITeamVN + Jina

- [ ] `ViRe4MRC/p3-e5-aiteamvn-jina-raw-original-dense` — E5 + AITeamVN + Jina; raw; original query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-aiteamvn-jina-raw-original-bm25` — E5 + AITeamVN + Jina; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-aiteamvn-jina-raw-reformulated-dense` — E5 + AITeamVN + Jina; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-aiteamvn-jina-raw-reformulated-bm25` — E5 + AITeamVN + Jina; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-aiteamvn-jina-extraction-original-dense` — E5 + AITeamVN + Jina; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-aiteamvn-jina-extraction-original-bm25` — E5 + AITeamVN + Jina; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-aiteamvn-jina-extraction-reformulated-dense` — E5 + AITeamVN + Jina; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-aiteamvn-jina-extraction-reformulated-bm25` — E5 + AITeamVN + Jina; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-aiteamvn-jina-anchors-original-dense` — E5 + AITeamVN + Jina; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-aiteamvn-jina-anchors-original-bm25` — E5 + AITeamVN + Jina; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-aiteamvn-jina-anchors-reformulated-dense` — E5 + AITeamVN + Jina; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-aiteamvn-jina-anchors-reformulated-bm25` — E5 + AITeamVN + Jina; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-aiteamvn-jina-raw-extraction-original-dense` — E5 + AITeamVN + Jina; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-aiteamvn-jina-raw-extraction-original-bm25` — E5 + AITeamVN + Jina; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-aiteamvn-jina-raw-extraction-reformulated-dense` — E5 + AITeamVN + Jina; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-aiteamvn-jina-raw-extraction-reformulated-bm25` — E5 + AITeamVN + Jina; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-aiteamvn-jina-raw-anchors-original-dense` — E5 + AITeamVN + Jina; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-aiteamvn-jina-raw-anchors-original-bm25` — E5 + AITeamVN + Jina; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-aiteamvn-jina-raw-anchors-reformulated-dense` — E5 + AITeamVN + Jina; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-aiteamvn-jina-raw-anchors-reformulated-bm25` — E5 + AITeamVN + Jina; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-aiteamvn-jina-extraction-anchors-original-dense` — E5 + AITeamVN + Jina; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-aiteamvn-jina-extraction-anchors-original-bm25` — E5 + AITeamVN + Jina; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-aiteamvn-jina-extraction-anchors-reformulated-dense` — E5 + AITeamVN + Jina; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-aiteamvn-jina-extraction-anchors-reformulated-bm25` — E5 + AITeamVN + Jina; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-aiteamvn-jina-raw-extraction-anchors-original-dense` — E5 + AITeamVN + Jina; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-aiteamvn-jina-raw-extraction-anchors-original-bm25` — E5 + AITeamVN + Jina; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-aiteamvn-jina-raw-extraction-anchors-reformulated-dense` — E5 + AITeamVN + Jina; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-aiteamvn-jina-raw-extraction-anchors-reformulated-bm25` — E5 + AITeamVN + Jina; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### OpenAI + AITeamVN + Jina

- [ ] `ViRe4MRC/p3-openai-aiteamvn-jina-raw-original-dense` — OpenAI + AITeamVN + Jina; raw; original query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-openai-aiteamvn-jina-raw-original-bm25` — OpenAI + AITeamVN + Jina; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-openai-aiteamvn-jina-raw-reformulated-dense` — OpenAI + AITeamVN + Jina; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-openai-aiteamvn-jina-raw-reformulated-bm25` — OpenAI + AITeamVN + Jina; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-openai-aiteamvn-jina-extraction-original-dense` — OpenAI + AITeamVN + Jina; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-openai-aiteamvn-jina-extraction-original-bm25` — OpenAI + AITeamVN + Jina; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-openai-aiteamvn-jina-extraction-reformulated-dense` — OpenAI + AITeamVN + Jina; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-openai-aiteamvn-jina-extraction-reformulated-bm25` — OpenAI + AITeamVN + Jina; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-openai-aiteamvn-jina-anchors-original-dense` — OpenAI + AITeamVN + Jina; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-openai-aiteamvn-jina-anchors-original-bm25` — OpenAI + AITeamVN + Jina; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-openai-aiteamvn-jina-anchors-reformulated-dense` — OpenAI + AITeamVN + Jina; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-openai-aiteamvn-jina-anchors-reformulated-bm25` — OpenAI + AITeamVN + Jina; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-openai-aiteamvn-jina-raw-extraction-original-dense` — OpenAI + AITeamVN + Jina; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-openai-aiteamvn-jina-raw-extraction-original-bm25` — OpenAI + AITeamVN + Jina; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-openai-aiteamvn-jina-raw-extraction-reformulated-dense` — OpenAI + AITeamVN + Jina; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-openai-aiteamvn-jina-raw-extraction-reformulated-bm25` — OpenAI + AITeamVN + Jina; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-openai-aiteamvn-jina-raw-anchors-original-dense` — OpenAI + AITeamVN + Jina; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-openai-aiteamvn-jina-raw-anchors-original-bm25` — OpenAI + AITeamVN + Jina; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-openai-aiteamvn-jina-raw-anchors-reformulated-dense` — OpenAI + AITeamVN + Jina; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-openai-aiteamvn-jina-raw-anchors-reformulated-bm25` — OpenAI + AITeamVN + Jina; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-openai-aiteamvn-jina-extraction-anchors-original-dense` — OpenAI + AITeamVN + Jina; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-openai-aiteamvn-jina-extraction-anchors-original-bm25` — OpenAI + AITeamVN + Jina; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-openai-aiteamvn-jina-extraction-anchors-reformulated-dense` — OpenAI + AITeamVN + Jina; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-openai-aiteamvn-jina-extraction-anchors-reformulated-bm25` — OpenAI + AITeamVN + Jina; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-openai-aiteamvn-jina-raw-extraction-anchors-original-dense` — OpenAI + AITeamVN + Jina; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-openai-aiteamvn-jina-raw-extraction-anchors-original-bm25` — OpenAI + AITeamVN + Jina; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-openai-aiteamvn-jina-raw-extraction-anchors-reformulated-dense` — OpenAI + AITeamVN + Jina; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-openai-aiteamvn-jina-raw-extraction-anchors-reformulated-bm25` — OpenAI + AITeamVN + Jina; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### E5 + OpenAI + AITeamVN + Jina

- [ ] `ViRe4MRC/p3-e5-openai-aiteamvn-jina-raw-original-dense` — E5 + OpenAI + AITeamVN + Jina; raw; original query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-openai-aiteamvn-jina-raw-original-bm25` — E5 + OpenAI + AITeamVN + Jina; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-openai-aiteamvn-jina-raw-reformulated-dense` — E5 + OpenAI + AITeamVN + Jina; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-openai-aiteamvn-jina-raw-reformulated-bm25` — E5 + OpenAI + AITeamVN + Jina; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-openai-aiteamvn-jina-extraction-original-dense` — E5 + OpenAI + AITeamVN + Jina; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-openai-aiteamvn-jina-extraction-original-bm25` — E5 + OpenAI + AITeamVN + Jina; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-openai-aiteamvn-jina-extraction-reformulated-dense` — E5 + OpenAI + AITeamVN + Jina; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-openai-aiteamvn-jina-extraction-reformulated-bm25` — E5 + OpenAI + AITeamVN + Jina; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-openai-aiteamvn-jina-anchors-original-dense` — E5 + OpenAI + AITeamVN + Jina; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-openai-aiteamvn-jina-anchors-original-bm25` — E5 + OpenAI + AITeamVN + Jina; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-openai-aiteamvn-jina-anchors-reformulated-dense` — E5 + OpenAI + AITeamVN + Jina; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-openai-aiteamvn-jina-anchors-reformulated-bm25` — E5 + OpenAI + AITeamVN + Jina; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-openai-aiteamvn-jina-raw-extraction-original-dense` — E5 + OpenAI + AITeamVN + Jina; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-openai-aiteamvn-jina-raw-extraction-original-bm25` — E5 + OpenAI + AITeamVN + Jina; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-openai-aiteamvn-jina-raw-extraction-reformulated-dense` — E5 + OpenAI + AITeamVN + Jina; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-openai-aiteamvn-jina-raw-extraction-reformulated-bm25` — E5 + OpenAI + AITeamVN + Jina; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-openai-aiteamvn-jina-raw-anchors-original-dense` — E5 + OpenAI + AITeamVN + Jina; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-openai-aiteamvn-jina-raw-anchors-original-bm25` — E5 + OpenAI + AITeamVN + Jina; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-openai-aiteamvn-jina-raw-anchors-reformulated-dense` — E5 + OpenAI + AITeamVN + Jina; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-openai-aiteamvn-jina-raw-anchors-reformulated-bm25` — E5 + OpenAI + AITeamVN + Jina; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-openai-aiteamvn-jina-extraction-anchors-original-dense` — E5 + OpenAI + AITeamVN + Jina; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-openai-aiteamvn-jina-extraction-anchors-original-bm25` — E5 + OpenAI + AITeamVN + Jina; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-openai-aiteamvn-jina-extraction-anchors-reformulated-dense` — E5 + OpenAI + AITeamVN + Jina; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-openai-aiteamvn-jina-extraction-anchors-reformulated-bm25` — E5 + OpenAI + AITeamVN + Jina; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-openai-aiteamvn-jina-raw-extraction-anchors-original-dense` — E5 + OpenAI + AITeamVN + Jina; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-openai-aiteamvn-jina-raw-extraction-anchors-original-bm25` — E5 + OpenAI + AITeamVN + Jina; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-openai-aiteamvn-jina-raw-extraction-anchors-reformulated-dense` — E5 + OpenAI + AITeamVN + Jina; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRe4MRC/p3-e5-openai-aiteamvn-jina-raw-extraction-anchors-reformulated-bm25` — E5 + OpenAI + AITeamVN + Jina; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.

### Table 11

#### ViRHE4QA — 372 experiments

##### E5

- [ ] `ViRHE4QA/p3-e5-raw-extraction-original-dense` — E5; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-raw-extraction-original-bm25` — E5; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-raw-extraction-reformulated-dense` — E5; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-raw-extraction-reformulated-bm25` — E5; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-raw-anchors-original-dense` — E5; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-raw-anchors-original-bm25` — E5; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-raw-anchors-reformulated-dense` — E5; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-raw-anchors-reformulated-bm25` — E5; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-extraction-anchors-original-dense` — E5; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-extraction-anchors-original-bm25` — E5; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-extraction-anchors-reformulated-dense` — E5; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-extraction-anchors-reformulated-bm25` — E5; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-raw-extraction-anchors-original-dense` — E5; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-raw-extraction-anchors-original-bm25` — E5; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-raw-extraction-anchors-reformulated-dense` — E5; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-raw-extraction-anchors-reformulated-bm25` — E5; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### OpenAI

- [ ] `ViRHE4QA/p3-openai-raw-extraction-original-dense` — OpenAI; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-openai-raw-extraction-original-bm25` — OpenAI; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-openai-raw-extraction-reformulated-dense` — OpenAI; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-openai-raw-extraction-reformulated-bm25` — OpenAI; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-openai-raw-anchors-original-dense` — OpenAI; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-openai-raw-anchors-original-bm25` — OpenAI; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-openai-raw-anchors-reformulated-dense` — OpenAI; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-openai-raw-anchors-reformulated-bm25` — OpenAI; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-openai-extraction-anchors-original-dense` — OpenAI; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-openai-extraction-anchors-original-bm25` — OpenAI; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-openai-extraction-anchors-reformulated-dense` — OpenAI; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-openai-extraction-anchors-reformulated-bm25` — OpenAI; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-openai-raw-extraction-anchors-original-dense` — OpenAI; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-openai-raw-extraction-anchors-original-bm25` — OpenAI; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-openai-raw-extraction-anchors-reformulated-dense` — OpenAI; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-openai-raw-extraction-anchors-reformulated-bm25` — OpenAI; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### AITeamVN

- [ ] `ViRHE4QA/p3-aiteamvn-raw-extraction-original-dense` — AITeamVN; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-aiteamvn-raw-extraction-original-bm25` — AITeamVN; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-aiteamvn-raw-extraction-reformulated-dense` — AITeamVN; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-aiteamvn-raw-extraction-reformulated-bm25` — AITeamVN; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-aiteamvn-raw-anchors-original-dense` — AITeamVN; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-aiteamvn-raw-anchors-original-bm25` — AITeamVN; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-aiteamvn-raw-anchors-reformulated-dense` — AITeamVN; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-aiteamvn-raw-anchors-reformulated-bm25` — AITeamVN; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-aiteamvn-extraction-anchors-original-dense` — AITeamVN; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-aiteamvn-extraction-anchors-original-bm25` — AITeamVN; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-aiteamvn-extraction-anchors-reformulated-dense` — AITeamVN; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-aiteamvn-extraction-anchors-reformulated-bm25` — AITeamVN; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-aiteamvn-raw-extraction-anchors-original-dense` — AITeamVN; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-aiteamvn-raw-extraction-anchors-original-bm25` — AITeamVN; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-aiteamvn-raw-extraction-anchors-reformulated-dense` — AITeamVN; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-aiteamvn-raw-extraction-anchors-reformulated-bm25` — AITeamVN; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### Jina

- [ ] `ViRHE4QA/p3-jina-raw-extraction-original-dense` — Jina; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-jina-raw-extraction-original-bm25` — Jina; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-jina-raw-extraction-reformulated-dense` — Jina; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-jina-raw-extraction-reformulated-bm25` — Jina; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-jina-raw-anchors-original-dense` — Jina; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-jina-raw-anchors-original-bm25` — Jina; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-jina-raw-anchors-reformulated-dense` — Jina; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-jina-raw-anchors-reformulated-bm25` — Jina; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-jina-extraction-anchors-original-dense` — Jina; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-jina-extraction-anchors-original-bm25` — Jina; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-jina-extraction-anchors-reformulated-dense` — Jina; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-jina-extraction-anchors-reformulated-bm25` — Jina; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-jina-raw-extraction-anchors-original-dense` — Jina; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-jina-raw-extraction-anchors-original-bm25` — Jina; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-jina-raw-extraction-anchors-reformulated-dense` — Jina; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-jina-raw-extraction-anchors-reformulated-bm25` — Jina; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### E5 + OpenAI

- [ ] `ViRHE4QA/p3-e5-openai-raw-original-dense` — E5 + OpenAI; raw; original query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-openai-raw-original-bm25` — E5 + OpenAI; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-openai-raw-reformulated-dense` — E5 + OpenAI; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-openai-raw-reformulated-bm25` — E5 + OpenAI; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-openai-extraction-original-dense` — E5 + OpenAI; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-openai-extraction-original-bm25` — E5 + OpenAI; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-openai-extraction-reformulated-dense` — E5 + OpenAI; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-openai-extraction-reformulated-bm25` — E5 + OpenAI; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-openai-anchors-original-dense` — E5 + OpenAI; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-openai-anchors-original-bm25` — E5 + OpenAI; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-openai-anchors-reformulated-dense` — E5 + OpenAI; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-openai-anchors-reformulated-bm25` — E5 + OpenAI; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-openai-raw-extraction-original-dense` — E5 + OpenAI; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-openai-raw-extraction-original-bm25` — E5 + OpenAI; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-openai-raw-extraction-reformulated-dense` — E5 + OpenAI; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-openai-raw-extraction-reformulated-bm25` — E5 + OpenAI; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-openai-raw-anchors-original-dense` — E5 + OpenAI; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-openai-raw-anchors-original-bm25` — E5 + OpenAI; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-openai-raw-anchors-reformulated-dense` — E5 + OpenAI; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-openai-raw-anchors-reformulated-bm25` — E5 + OpenAI; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-openai-extraction-anchors-original-dense` — E5 + OpenAI; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-openai-extraction-anchors-original-bm25` — E5 + OpenAI; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-openai-extraction-anchors-reformulated-dense` — E5 + OpenAI; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-openai-extraction-anchors-reformulated-bm25` — E5 + OpenAI; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-openai-raw-extraction-anchors-original-dense` — E5 + OpenAI; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-openai-raw-extraction-anchors-original-bm25` — E5 + OpenAI; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-openai-raw-extraction-anchors-reformulated-dense` — E5 + OpenAI; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-openai-raw-extraction-anchors-reformulated-bm25` — E5 + OpenAI; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### E5 + AITeamVN

- [ ] `ViRHE4QA/p3-e5-aiteamvn-raw-original-dense` — E5 + AITeamVN; raw; original query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-aiteamvn-raw-original-bm25` — E5 + AITeamVN; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-aiteamvn-raw-reformulated-dense` — E5 + AITeamVN; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-aiteamvn-raw-reformulated-bm25` — E5 + AITeamVN; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-aiteamvn-extraction-original-dense` — E5 + AITeamVN; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-aiteamvn-extraction-original-bm25` — E5 + AITeamVN; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-aiteamvn-extraction-reformulated-dense` — E5 + AITeamVN; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-aiteamvn-extraction-reformulated-bm25` — E5 + AITeamVN; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-aiteamvn-anchors-original-dense` — E5 + AITeamVN; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-aiteamvn-anchors-original-bm25` — E5 + AITeamVN; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-aiteamvn-anchors-reformulated-dense` — E5 + AITeamVN; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-aiteamvn-anchors-reformulated-bm25` — E5 + AITeamVN; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-aiteamvn-raw-extraction-original-dense` — E5 + AITeamVN; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-aiteamvn-raw-extraction-original-bm25` — E5 + AITeamVN; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-aiteamvn-raw-extraction-reformulated-dense` — E5 + AITeamVN; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-aiteamvn-raw-extraction-reformulated-bm25` — E5 + AITeamVN; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-aiteamvn-raw-anchors-original-dense` — E5 + AITeamVN; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-aiteamvn-raw-anchors-original-bm25` — E5 + AITeamVN; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-aiteamvn-raw-anchors-reformulated-dense` — E5 + AITeamVN; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-aiteamvn-raw-anchors-reformulated-bm25` — E5 + AITeamVN; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-aiteamvn-extraction-anchors-original-dense` — E5 + AITeamVN; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-aiteamvn-extraction-anchors-original-bm25` — E5 + AITeamVN; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-aiteamvn-extraction-anchors-reformulated-dense` — E5 + AITeamVN; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-aiteamvn-extraction-anchors-reformulated-bm25` — E5 + AITeamVN; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-aiteamvn-raw-extraction-anchors-original-dense` — E5 + AITeamVN; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-aiteamvn-raw-extraction-anchors-original-bm25` — E5 + AITeamVN; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-aiteamvn-raw-extraction-anchors-reformulated-dense` — E5 + AITeamVN; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-aiteamvn-raw-extraction-anchors-reformulated-bm25` — E5 + AITeamVN; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### E5 + Jina

- [ ] `ViRHE4QA/p3-e5-jina-raw-original-dense` — E5 + Jina; raw; original query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-jina-raw-original-bm25` — E5 + Jina; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-jina-raw-reformulated-dense` — E5 + Jina; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-jina-raw-reformulated-bm25` — E5 + Jina; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-jina-extraction-original-dense` — E5 + Jina; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-jina-extraction-original-bm25` — E5 + Jina; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-jina-extraction-reformulated-dense` — E5 + Jina; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-jina-extraction-reformulated-bm25` — E5 + Jina; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-jina-anchors-original-dense` — E5 + Jina; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-jina-anchors-original-bm25` — E5 + Jina; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-jina-anchors-reformulated-dense` — E5 + Jina; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-jina-anchors-reformulated-bm25` — E5 + Jina; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-jina-raw-extraction-original-dense` — E5 + Jina; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-jina-raw-extraction-original-bm25` — E5 + Jina; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-jina-raw-extraction-reformulated-dense` — E5 + Jina; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-jina-raw-extraction-reformulated-bm25` — E5 + Jina; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-jina-raw-anchors-original-dense` — E5 + Jina; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-jina-raw-anchors-original-bm25` — E5 + Jina; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-jina-raw-anchors-reformulated-dense` — E5 + Jina; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-jina-raw-anchors-reformulated-bm25` — E5 + Jina; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-jina-extraction-anchors-original-dense` — E5 + Jina; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-jina-extraction-anchors-original-bm25` — E5 + Jina; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-jina-extraction-anchors-reformulated-dense` — E5 + Jina; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-jina-extraction-anchors-reformulated-bm25` — E5 + Jina; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-jina-raw-extraction-anchors-original-dense` — E5 + Jina; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-jina-raw-extraction-anchors-original-bm25` — E5 + Jina; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-jina-raw-extraction-anchors-reformulated-dense` — E5 + Jina; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-jina-raw-extraction-anchors-reformulated-bm25` — E5 + Jina; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### OpenAI + AITeamVN

- [ ] `ViRHE4QA/p3-openai-aiteamvn-raw-original-dense` — OpenAI + AITeamVN; raw; original query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-openai-aiteamvn-raw-original-bm25` — OpenAI + AITeamVN; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-openai-aiteamvn-raw-reformulated-dense` — OpenAI + AITeamVN; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-openai-aiteamvn-raw-reformulated-bm25` — OpenAI + AITeamVN; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-openai-aiteamvn-extraction-original-dense` — OpenAI + AITeamVN; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-openai-aiteamvn-extraction-original-bm25` — OpenAI + AITeamVN; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-openai-aiteamvn-extraction-reformulated-dense` — OpenAI + AITeamVN; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-openai-aiteamvn-extraction-reformulated-bm25` — OpenAI + AITeamVN; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-openai-aiteamvn-anchors-original-dense` — OpenAI + AITeamVN; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-openai-aiteamvn-anchors-original-bm25` — OpenAI + AITeamVN; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-openai-aiteamvn-anchors-reformulated-dense` — OpenAI + AITeamVN; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-openai-aiteamvn-anchors-reformulated-bm25` — OpenAI + AITeamVN; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-openai-aiteamvn-raw-extraction-original-dense` — OpenAI + AITeamVN; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-openai-aiteamvn-raw-extraction-original-bm25` — OpenAI + AITeamVN; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-openai-aiteamvn-raw-extraction-reformulated-dense` — OpenAI + AITeamVN; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-openai-aiteamvn-raw-extraction-reformulated-bm25` — OpenAI + AITeamVN; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-openai-aiteamvn-raw-anchors-original-dense` — OpenAI + AITeamVN; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-openai-aiteamvn-raw-anchors-original-bm25` — OpenAI + AITeamVN; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-openai-aiteamvn-raw-anchors-reformulated-dense` — OpenAI + AITeamVN; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-openai-aiteamvn-raw-anchors-reformulated-bm25` — OpenAI + AITeamVN; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-openai-aiteamvn-extraction-anchors-original-dense` — OpenAI + AITeamVN; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-openai-aiteamvn-extraction-anchors-original-bm25` — OpenAI + AITeamVN; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-openai-aiteamvn-extraction-anchors-reformulated-dense` — OpenAI + AITeamVN; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-openai-aiteamvn-extraction-anchors-reformulated-bm25` — OpenAI + AITeamVN; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-openai-aiteamvn-raw-extraction-anchors-original-dense` — OpenAI + AITeamVN; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-openai-aiteamvn-raw-extraction-anchors-original-bm25` — OpenAI + AITeamVN; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-openai-aiteamvn-raw-extraction-anchors-reformulated-dense` — OpenAI + AITeamVN; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-openai-aiteamvn-raw-extraction-anchors-reformulated-bm25` — OpenAI + AITeamVN; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### OpenAI + Jina

- [ ] `ViRHE4QA/p3-openai-jina-raw-original-dense` — OpenAI + Jina; raw; original query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-openai-jina-raw-original-bm25` — OpenAI + Jina; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-openai-jina-raw-reformulated-dense` — OpenAI + Jina; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-openai-jina-raw-reformulated-bm25` — OpenAI + Jina; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-openai-jina-extraction-original-dense` — OpenAI + Jina; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-openai-jina-extraction-original-bm25` — OpenAI + Jina; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-openai-jina-extraction-reformulated-dense` — OpenAI + Jina; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-openai-jina-extraction-reformulated-bm25` — OpenAI + Jina; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-openai-jina-anchors-original-dense` — OpenAI + Jina; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-openai-jina-anchors-original-bm25` — OpenAI + Jina; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-openai-jina-anchors-reformulated-dense` — OpenAI + Jina; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-openai-jina-anchors-reformulated-bm25` — OpenAI + Jina; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-openai-jina-raw-extraction-original-dense` — OpenAI + Jina; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-openai-jina-raw-extraction-original-bm25` — OpenAI + Jina; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-openai-jina-raw-extraction-reformulated-dense` — OpenAI + Jina; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-openai-jina-raw-extraction-reformulated-bm25` — OpenAI + Jina; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-openai-jina-raw-anchors-original-dense` — OpenAI + Jina; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-openai-jina-raw-anchors-original-bm25` — OpenAI + Jina; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-openai-jina-raw-anchors-reformulated-dense` — OpenAI + Jina; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-openai-jina-raw-anchors-reformulated-bm25` — OpenAI + Jina; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-openai-jina-extraction-anchors-original-dense` — OpenAI + Jina; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-openai-jina-extraction-anchors-original-bm25` — OpenAI + Jina; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-openai-jina-extraction-anchors-reformulated-dense` — OpenAI + Jina; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-openai-jina-extraction-anchors-reformulated-bm25` — OpenAI + Jina; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-openai-jina-raw-extraction-anchors-original-dense` — OpenAI + Jina; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-openai-jina-raw-extraction-anchors-original-bm25` — OpenAI + Jina; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-openai-jina-raw-extraction-anchors-reformulated-dense` — OpenAI + Jina; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-openai-jina-raw-extraction-anchors-reformulated-bm25` — OpenAI + Jina; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### AITeamVN + Jina

- [ ] `ViRHE4QA/p3-aiteamvn-jina-raw-original-dense` — AITeamVN + Jina; raw; original query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-aiteamvn-jina-raw-original-bm25` — AITeamVN + Jina; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-aiteamvn-jina-raw-reformulated-dense` — AITeamVN + Jina; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-aiteamvn-jina-raw-reformulated-bm25` — AITeamVN + Jina; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-aiteamvn-jina-extraction-original-dense` — AITeamVN + Jina; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-aiteamvn-jina-extraction-original-bm25` — AITeamVN + Jina; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-aiteamvn-jina-extraction-reformulated-dense` — AITeamVN + Jina; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-aiteamvn-jina-extraction-reformulated-bm25` — AITeamVN + Jina; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-aiteamvn-jina-anchors-original-dense` — AITeamVN + Jina; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-aiteamvn-jina-anchors-original-bm25` — AITeamVN + Jina; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-aiteamvn-jina-anchors-reformulated-dense` — AITeamVN + Jina; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-aiteamvn-jina-anchors-reformulated-bm25` — AITeamVN + Jina; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-aiteamvn-jina-raw-extraction-original-dense` — AITeamVN + Jina; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-aiteamvn-jina-raw-extraction-original-bm25` — AITeamVN + Jina; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-aiteamvn-jina-raw-extraction-reformulated-dense` — AITeamVN + Jina; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-aiteamvn-jina-raw-extraction-reformulated-bm25` — AITeamVN + Jina; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-aiteamvn-jina-raw-anchors-original-dense` — AITeamVN + Jina; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-aiteamvn-jina-raw-anchors-original-bm25` — AITeamVN + Jina; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-aiteamvn-jina-raw-anchors-reformulated-dense` — AITeamVN + Jina; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-aiteamvn-jina-raw-anchors-reformulated-bm25` — AITeamVN + Jina; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-aiteamvn-jina-extraction-anchors-original-dense` — AITeamVN + Jina; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-aiteamvn-jina-extraction-anchors-original-bm25` — AITeamVN + Jina; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-aiteamvn-jina-extraction-anchors-reformulated-dense` — AITeamVN + Jina; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-aiteamvn-jina-extraction-anchors-reformulated-bm25` — AITeamVN + Jina; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-aiteamvn-jina-raw-extraction-anchors-original-dense` — AITeamVN + Jina; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-aiteamvn-jina-raw-extraction-anchors-original-bm25` — AITeamVN + Jina; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-aiteamvn-jina-raw-extraction-anchors-reformulated-dense` — AITeamVN + Jina; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-aiteamvn-jina-raw-extraction-anchors-reformulated-bm25` — AITeamVN + Jina; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### E5 + OpenAI + AITeamVN

- [ ] `ViRHE4QA/p3-e5-openai-aiteamvn-raw-original-dense` — E5 + OpenAI + AITeamVN; raw; original query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-openai-aiteamvn-raw-original-bm25` — E5 + OpenAI + AITeamVN; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-openai-aiteamvn-raw-reformulated-dense` — E5 + OpenAI + AITeamVN; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-openai-aiteamvn-raw-reformulated-bm25` — E5 + OpenAI + AITeamVN; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-openai-aiteamvn-extraction-original-dense` — E5 + OpenAI + AITeamVN; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-openai-aiteamvn-extraction-original-bm25` — E5 + OpenAI + AITeamVN; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-openai-aiteamvn-extraction-reformulated-dense` — E5 + OpenAI + AITeamVN; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-openai-aiteamvn-extraction-reformulated-bm25` — E5 + OpenAI + AITeamVN; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-openai-aiteamvn-anchors-original-dense` — E5 + OpenAI + AITeamVN; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-openai-aiteamvn-anchors-original-bm25` — E5 + OpenAI + AITeamVN; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-openai-aiteamvn-anchors-reformulated-dense` — E5 + OpenAI + AITeamVN; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-openai-aiteamvn-anchors-reformulated-bm25` — E5 + OpenAI + AITeamVN; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-openai-aiteamvn-raw-extraction-original-dense` — E5 + OpenAI + AITeamVN; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-openai-aiteamvn-raw-extraction-original-bm25` — E5 + OpenAI + AITeamVN; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-openai-aiteamvn-raw-extraction-reformulated-dense` — E5 + OpenAI + AITeamVN; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-openai-aiteamvn-raw-extraction-reformulated-bm25` — E5 + OpenAI + AITeamVN; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-openai-aiteamvn-raw-anchors-original-dense` — E5 + OpenAI + AITeamVN; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-openai-aiteamvn-raw-anchors-original-bm25` — E5 + OpenAI + AITeamVN; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-openai-aiteamvn-raw-anchors-reformulated-dense` — E5 + OpenAI + AITeamVN; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-openai-aiteamvn-raw-anchors-reformulated-bm25` — E5 + OpenAI + AITeamVN; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-openai-aiteamvn-extraction-anchors-original-dense` — E5 + OpenAI + AITeamVN; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-openai-aiteamvn-extraction-anchors-original-bm25` — E5 + OpenAI + AITeamVN; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-openai-aiteamvn-extraction-anchors-reformulated-dense` — E5 + OpenAI + AITeamVN; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-openai-aiteamvn-extraction-anchors-reformulated-bm25` — E5 + OpenAI + AITeamVN; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-openai-aiteamvn-raw-extraction-anchors-original-dense` — E5 + OpenAI + AITeamVN; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-openai-aiteamvn-raw-extraction-anchors-original-bm25` — E5 + OpenAI + AITeamVN; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-openai-aiteamvn-raw-extraction-anchors-reformulated-dense` — E5 + OpenAI + AITeamVN; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-openai-aiteamvn-raw-extraction-anchors-reformulated-bm25` — E5 + OpenAI + AITeamVN; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### E5 + OpenAI + Jina

- [ ] `ViRHE4QA/p3-e5-openai-jina-raw-original-dense` — E5 + OpenAI + Jina; raw; original query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-openai-jina-raw-original-bm25` — E5 + OpenAI + Jina; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-openai-jina-raw-reformulated-dense` — E5 + OpenAI + Jina; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-openai-jina-raw-reformulated-bm25` — E5 + OpenAI + Jina; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-openai-jina-extraction-original-dense` — E5 + OpenAI + Jina; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-openai-jina-extraction-original-bm25` — E5 + OpenAI + Jina; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-openai-jina-extraction-reformulated-dense` — E5 + OpenAI + Jina; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-openai-jina-extraction-reformulated-bm25` — E5 + OpenAI + Jina; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-openai-jina-anchors-original-dense` — E5 + OpenAI + Jina; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-openai-jina-anchors-original-bm25` — E5 + OpenAI + Jina; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-openai-jina-anchors-reformulated-dense` — E5 + OpenAI + Jina; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-openai-jina-anchors-reformulated-bm25` — E5 + OpenAI + Jina; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-openai-jina-raw-extraction-original-dense` — E5 + OpenAI + Jina; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-openai-jina-raw-extraction-original-bm25` — E5 + OpenAI + Jina; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-openai-jina-raw-extraction-reformulated-dense` — E5 + OpenAI + Jina; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-openai-jina-raw-extraction-reformulated-bm25` — E5 + OpenAI + Jina; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-openai-jina-raw-anchors-original-dense` — E5 + OpenAI + Jina; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-openai-jina-raw-anchors-original-bm25` — E5 + OpenAI + Jina; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-openai-jina-raw-anchors-reformulated-dense` — E5 + OpenAI + Jina; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-openai-jina-raw-anchors-reformulated-bm25` — E5 + OpenAI + Jina; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-openai-jina-extraction-anchors-original-dense` — E5 + OpenAI + Jina; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-openai-jina-extraction-anchors-original-bm25` — E5 + OpenAI + Jina; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-openai-jina-extraction-anchors-reformulated-dense` — E5 + OpenAI + Jina; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-openai-jina-extraction-anchors-reformulated-bm25` — E5 + OpenAI + Jina; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-openai-jina-raw-extraction-anchors-original-dense` — E5 + OpenAI + Jina; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-openai-jina-raw-extraction-anchors-original-bm25` — E5 + OpenAI + Jina; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-openai-jina-raw-extraction-anchors-reformulated-dense` — E5 + OpenAI + Jina; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-openai-jina-raw-extraction-anchors-reformulated-bm25` — E5 + OpenAI + Jina; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### E5 + AITeamVN + Jina

- [ ] `ViRHE4QA/p3-e5-aiteamvn-jina-raw-original-dense` — E5 + AITeamVN + Jina; raw; original query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-aiteamvn-jina-raw-original-bm25` — E5 + AITeamVN + Jina; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-aiteamvn-jina-raw-reformulated-dense` — E5 + AITeamVN + Jina; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-aiteamvn-jina-raw-reformulated-bm25` — E5 + AITeamVN + Jina; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-aiteamvn-jina-extraction-original-dense` — E5 + AITeamVN + Jina; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-aiteamvn-jina-extraction-original-bm25` — E5 + AITeamVN + Jina; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-aiteamvn-jina-extraction-reformulated-dense` — E5 + AITeamVN + Jina; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-aiteamvn-jina-extraction-reformulated-bm25` — E5 + AITeamVN + Jina; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-aiteamvn-jina-anchors-original-dense` — E5 + AITeamVN + Jina; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-aiteamvn-jina-anchors-original-bm25` — E5 + AITeamVN + Jina; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-aiteamvn-jina-anchors-reformulated-dense` — E5 + AITeamVN + Jina; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-aiteamvn-jina-anchors-reformulated-bm25` — E5 + AITeamVN + Jina; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-aiteamvn-jina-raw-extraction-original-dense` — E5 + AITeamVN + Jina; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-aiteamvn-jina-raw-extraction-original-bm25` — E5 + AITeamVN + Jina; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-aiteamvn-jina-raw-extraction-reformulated-dense` — E5 + AITeamVN + Jina; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-aiteamvn-jina-raw-extraction-reformulated-bm25` — E5 + AITeamVN + Jina; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-aiteamvn-jina-raw-anchors-original-dense` — E5 + AITeamVN + Jina; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-aiteamvn-jina-raw-anchors-original-bm25` — E5 + AITeamVN + Jina; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-aiteamvn-jina-raw-anchors-reformulated-dense` — E5 + AITeamVN + Jina; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-aiteamvn-jina-raw-anchors-reformulated-bm25` — E5 + AITeamVN + Jina; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-aiteamvn-jina-extraction-anchors-original-dense` — E5 + AITeamVN + Jina; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-aiteamvn-jina-extraction-anchors-original-bm25` — E5 + AITeamVN + Jina; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-aiteamvn-jina-extraction-anchors-reformulated-dense` — E5 + AITeamVN + Jina; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-aiteamvn-jina-extraction-anchors-reformulated-bm25` — E5 + AITeamVN + Jina; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-aiteamvn-jina-raw-extraction-anchors-original-dense` — E5 + AITeamVN + Jina; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-aiteamvn-jina-raw-extraction-anchors-original-bm25` — E5 + AITeamVN + Jina; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-aiteamvn-jina-raw-extraction-anchors-reformulated-dense` — E5 + AITeamVN + Jina; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-aiteamvn-jina-raw-extraction-anchors-reformulated-bm25` — E5 + AITeamVN + Jina; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### OpenAI + AITeamVN + Jina

- [ ] `ViRHE4QA/p3-openai-aiteamvn-jina-raw-original-dense` — OpenAI + AITeamVN + Jina; raw; original query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-openai-aiteamvn-jina-raw-original-bm25` — OpenAI + AITeamVN + Jina; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-openai-aiteamvn-jina-raw-reformulated-dense` — OpenAI + AITeamVN + Jina; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-openai-aiteamvn-jina-raw-reformulated-bm25` — OpenAI + AITeamVN + Jina; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-openai-aiteamvn-jina-extraction-original-dense` — OpenAI + AITeamVN + Jina; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-openai-aiteamvn-jina-extraction-original-bm25` — OpenAI + AITeamVN + Jina; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-openai-aiteamvn-jina-extraction-reformulated-dense` — OpenAI + AITeamVN + Jina; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-openai-aiteamvn-jina-extraction-reformulated-bm25` — OpenAI + AITeamVN + Jina; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-openai-aiteamvn-jina-anchors-original-dense` — OpenAI + AITeamVN + Jina; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-openai-aiteamvn-jina-anchors-original-bm25` — OpenAI + AITeamVN + Jina; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-openai-aiteamvn-jina-anchors-reformulated-dense` — OpenAI + AITeamVN + Jina; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-openai-aiteamvn-jina-anchors-reformulated-bm25` — OpenAI + AITeamVN + Jina; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-openai-aiteamvn-jina-raw-extraction-original-dense` — OpenAI + AITeamVN + Jina; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-openai-aiteamvn-jina-raw-extraction-original-bm25` — OpenAI + AITeamVN + Jina; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-openai-aiteamvn-jina-raw-extraction-reformulated-dense` — OpenAI + AITeamVN + Jina; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-openai-aiteamvn-jina-raw-extraction-reformulated-bm25` — OpenAI + AITeamVN + Jina; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-openai-aiteamvn-jina-raw-anchors-original-dense` — OpenAI + AITeamVN + Jina; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-openai-aiteamvn-jina-raw-anchors-original-bm25` — OpenAI + AITeamVN + Jina; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-openai-aiteamvn-jina-raw-anchors-reformulated-dense` — OpenAI + AITeamVN + Jina; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-openai-aiteamvn-jina-raw-anchors-reformulated-bm25` — OpenAI + AITeamVN + Jina; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-openai-aiteamvn-jina-extraction-anchors-original-dense` — OpenAI + AITeamVN + Jina; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-openai-aiteamvn-jina-extraction-anchors-original-bm25` — OpenAI + AITeamVN + Jina; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-openai-aiteamvn-jina-extraction-anchors-reformulated-dense` — OpenAI + AITeamVN + Jina; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-openai-aiteamvn-jina-extraction-anchors-reformulated-bm25` — OpenAI + AITeamVN + Jina; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-openai-aiteamvn-jina-raw-extraction-anchors-original-dense` — OpenAI + AITeamVN + Jina; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-openai-aiteamvn-jina-raw-extraction-anchors-original-bm25` — OpenAI + AITeamVN + Jina; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-openai-aiteamvn-jina-raw-extraction-anchors-reformulated-dense` — OpenAI + AITeamVN + Jina; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-openai-aiteamvn-jina-raw-extraction-anchors-reformulated-bm25` — OpenAI + AITeamVN + Jina; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### E5 + OpenAI + AITeamVN + Jina

- [ ] `ViRHE4QA/p3-e5-openai-aiteamvn-jina-raw-original-dense` — E5 + OpenAI + AITeamVN + Jina; raw; original query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-openai-aiteamvn-jina-raw-original-bm25` — E5 + OpenAI + AITeamVN + Jina; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-openai-aiteamvn-jina-raw-reformulated-dense` — E5 + OpenAI + AITeamVN + Jina; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-openai-aiteamvn-jina-raw-reformulated-bm25` — E5 + OpenAI + AITeamVN + Jina; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-openai-aiteamvn-jina-extraction-original-dense` — E5 + OpenAI + AITeamVN + Jina; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-openai-aiteamvn-jina-extraction-original-bm25` — E5 + OpenAI + AITeamVN + Jina; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-openai-aiteamvn-jina-extraction-reformulated-dense` — E5 + OpenAI + AITeamVN + Jina; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-openai-aiteamvn-jina-extraction-reformulated-bm25` — E5 + OpenAI + AITeamVN + Jina; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-openai-aiteamvn-jina-anchors-original-dense` — E5 + OpenAI + AITeamVN + Jina; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-openai-aiteamvn-jina-anchors-original-bm25` — E5 + OpenAI + AITeamVN + Jina; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-openai-aiteamvn-jina-anchors-reformulated-dense` — E5 + OpenAI + AITeamVN + Jina; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-openai-aiteamvn-jina-anchors-reformulated-bm25` — E5 + OpenAI + AITeamVN + Jina; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-openai-aiteamvn-jina-raw-extraction-original-dense` — E5 + OpenAI + AITeamVN + Jina; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-openai-aiteamvn-jina-raw-extraction-original-bm25` — E5 + OpenAI + AITeamVN + Jina; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-openai-aiteamvn-jina-raw-extraction-reformulated-dense` — E5 + OpenAI + AITeamVN + Jina; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-openai-aiteamvn-jina-raw-extraction-reformulated-bm25` — E5 + OpenAI + AITeamVN + Jina; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-openai-aiteamvn-jina-raw-anchors-original-dense` — E5 + OpenAI + AITeamVN + Jina; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-openai-aiteamvn-jina-raw-anchors-original-bm25` — E5 + OpenAI + AITeamVN + Jina; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-openai-aiteamvn-jina-raw-anchors-reformulated-dense` — E5 + OpenAI + AITeamVN + Jina; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-openai-aiteamvn-jina-raw-anchors-reformulated-bm25` — E5 + OpenAI + AITeamVN + Jina; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-openai-aiteamvn-jina-extraction-anchors-original-dense` — E5 + OpenAI + AITeamVN + Jina; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-openai-aiteamvn-jina-extraction-anchors-original-bm25` — E5 + OpenAI + AITeamVN + Jina; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-openai-aiteamvn-jina-extraction-anchors-reformulated-dense` — E5 + OpenAI + AITeamVN + Jina; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-openai-aiteamvn-jina-extraction-anchors-reformulated-bm25` — E5 + OpenAI + AITeamVN + Jina; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-openai-aiteamvn-jina-raw-extraction-anchors-original-dense` — E5 + OpenAI + AITeamVN + Jina; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-openai-aiteamvn-jina-raw-extraction-anchors-original-bm25` — E5 + OpenAI + AITeamVN + Jina; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-openai-aiteamvn-jina-raw-extraction-anchors-reformulated-dense` — E5 + OpenAI + AITeamVN + Jina; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViRHE4QA/p3-e5-openai-aiteamvn-jina-raw-extraction-anchors-reformulated-bm25` — E5 + OpenAI + AITeamVN + Jina; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.

#### ALQAC — 372 experiments

##### E5

- [ ] `ALQAC/p3-e5-raw-extraction-original-dense` — E5; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-raw-extraction-original-bm25` — E5; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-raw-extraction-reformulated-dense` — E5; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-raw-extraction-reformulated-bm25` — E5; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-raw-anchors-original-dense` — E5; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-raw-anchors-original-bm25` — E5; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-raw-anchors-reformulated-dense` — E5; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-raw-anchors-reformulated-bm25` — E5; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-extraction-anchors-original-dense` — E5; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-extraction-anchors-original-bm25` — E5; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-extraction-anchors-reformulated-dense` — E5; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-extraction-anchors-reformulated-bm25` — E5; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-raw-extraction-anchors-original-dense` — E5; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-raw-extraction-anchors-original-bm25` — E5; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-raw-extraction-anchors-reformulated-dense` — E5; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-raw-extraction-anchors-reformulated-bm25` — E5; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### OpenAI

- [ ] `ALQAC/p3-openai-raw-extraction-original-dense` — OpenAI; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-openai-raw-extraction-original-bm25` — OpenAI; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-openai-raw-extraction-reformulated-dense` — OpenAI; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-openai-raw-extraction-reformulated-bm25` — OpenAI; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-openai-raw-anchors-original-dense` — OpenAI; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-openai-raw-anchors-original-bm25` — OpenAI; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-openai-raw-anchors-reformulated-dense` — OpenAI; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-openai-raw-anchors-reformulated-bm25` — OpenAI; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-openai-extraction-anchors-original-dense` — OpenAI; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-openai-extraction-anchors-original-bm25` — OpenAI; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-openai-extraction-anchors-reformulated-dense` — OpenAI; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-openai-extraction-anchors-reformulated-bm25` — OpenAI; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-openai-raw-extraction-anchors-original-dense` — OpenAI; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-openai-raw-extraction-anchors-original-bm25` — OpenAI; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-openai-raw-extraction-anchors-reformulated-dense` — OpenAI; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-openai-raw-extraction-anchors-reformulated-bm25` — OpenAI; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### AITeamVN

- [ ] `ALQAC/p3-aiteamvn-raw-extraction-original-dense` — AITeamVN; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-aiteamvn-raw-extraction-original-bm25` — AITeamVN; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-aiteamvn-raw-extraction-reformulated-dense` — AITeamVN; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-aiteamvn-raw-extraction-reformulated-bm25` — AITeamVN; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-aiteamvn-raw-anchors-original-dense` — AITeamVN; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-aiteamvn-raw-anchors-original-bm25` — AITeamVN; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-aiteamvn-raw-anchors-reformulated-dense` — AITeamVN; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-aiteamvn-raw-anchors-reformulated-bm25` — AITeamVN; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-aiteamvn-extraction-anchors-original-dense` — AITeamVN; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-aiteamvn-extraction-anchors-original-bm25` — AITeamVN; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-aiteamvn-extraction-anchors-reformulated-dense` — AITeamVN; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-aiteamvn-extraction-anchors-reformulated-bm25` — AITeamVN; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-aiteamvn-raw-extraction-anchors-original-dense` — AITeamVN; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-aiteamvn-raw-extraction-anchors-original-bm25` — AITeamVN; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-aiteamvn-raw-extraction-anchors-reformulated-dense` — AITeamVN; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-aiteamvn-raw-extraction-anchors-reformulated-bm25` — AITeamVN; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### Jina

- [ ] `ALQAC/p3-jina-raw-extraction-original-dense` — Jina; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-jina-raw-extraction-original-bm25` — Jina; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-jina-raw-extraction-reformulated-dense` — Jina; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-jina-raw-extraction-reformulated-bm25` — Jina; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-jina-raw-anchors-original-dense` — Jina; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-jina-raw-anchors-original-bm25` — Jina; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-jina-raw-anchors-reformulated-dense` — Jina; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-jina-raw-anchors-reformulated-bm25` — Jina; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-jina-extraction-anchors-original-dense` — Jina; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-jina-extraction-anchors-original-bm25` — Jina; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-jina-extraction-anchors-reformulated-dense` — Jina; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-jina-extraction-anchors-reformulated-bm25` — Jina; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-jina-raw-extraction-anchors-original-dense` — Jina; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-jina-raw-extraction-anchors-original-bm25` — Jina; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-jina-raw-extraction-anchors-reformulated-dense` — Jina; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-jina-raw-extraction-anchors-reformulated-bm25` — Jina; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### E5 + OpenAI

- [ ] `ALQAC/p3-e5-openai-raw-original-dense` — E5 + OpenAI; raw; original query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-openai-raw-original-bm25` — E5 + OpenAI; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-openai-raw-reformulated-dense` — E5 + OpenAI; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-openai-raw-reformulated-bm25` — E5 + OpenAI; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-openai-extraction-original-dense` — E5 + OpenAI; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-openai-extraction-original-bm25` — E5 + OpenAI; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-openai-extraction-reformulated-dense` — E5 + OpenAI; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-openai-extraction-reformulated-bm25` — E5 + OpenAI; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-openai-anchors-original-dense` — E5 + OpenAI; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-openai-anchors-original-bm25` — E5 + OpenAI; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-openai-anchors-reformulated-dense` — E5 + OpenAI; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-openai-anchors-reformulated-bm25` — E5 + OpenAI; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-openai-raw-extraction-original-dense` — E5 + OpenAI; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-openai-raw-extraction-original-bm25` — E5 + OpenAI; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-openai-raw-extraction-reformulated-dense` — E5 + OpenAI; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-openai-raw-extraction-reformulated-bm25` — E5 + OpenAI; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-openai-raw-anchors-original-dense` — E5 + OpenAI; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-openai-raw-anchors-original-bm25` — E5 + OpenAI; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-openai-raw-anchors-reformulated-dense` — E5 + OpenAI; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-openai-raw-anchors-reformulated-bm25` — E5 + OpenAI; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-openai-extraction-anchors-original-dense` — E5 + OpenAI; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-openai-extraction-anchors-original-bm25` — E5 + OpenAI; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-openai-extraction-anchors-reformulated-dense` — E5 + OpenAI; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-openai-extraction-anchors-reformulated-bm25` — E5 + OpenAI; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-openai-raw-extraction-anchors-original-dense` — E5 + OpenAI; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-openai-raw-extraction-anchors-original-bm25` — E5 + OpenAI; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-openai-raw-extraction-anchors-reformulated-dense` — E5 + OpenAI; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-openai-raw-extraction-anchors-reformulated-bm25` — E5 + OpenAI; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### E5 + AITeamVN

- [ ] `ALQAC/p3-e5-aiteamvn-raw-original-dense` — E5 + AITeamVN; raw; original query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-aiteamvn-raw-original-bm25` — E5 + AITeamVN; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-aiteamvn-raw-reformulated-dense` — E5 + AITeamVN; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-aiteamvn-raw-reformulated-bm25` — E5 + AITeamVN; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-aiteamvn-extraction-original-dense` — E5 + AITeamVN; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-aiteamvn-extraction-original-bm25` — E5 + AITeamVN; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-aiteamvn-extraction-reformulated-dense` — E5 + AITeamVN; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-aiteamvn-extraction-reformulated-bm25` — E5 + AITeamVN; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-aiteamvn-anchors-original-dense` — E5 + AITeamVN; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-aiteamvn-anchors-original-bm25` — E5 + AITeamVN; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-aiteamvn-anchors-reformulated-dense` — E5 + AITeamVN; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-aiteamvn-anchors-reformulated-bm25` — E5 + AITeamVN; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-aiteamvn-raw-extraction-original-dense` — E5 + AITeamVN; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-aiteamvn-raw-extraction-original-bm25` — E5 + AITeamVN; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-aiteamvn-raw-extraction-reformulated-dense` — E5 + AITeamVN; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-aiteamvn-raw-extraction-reformulated-bm25` — E5 + AITeamVN; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-aiteamvn-raw-anchors-original-dense` — E5 + AITeamVN; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-aiteamvn-raw-anchors-original-bm25` — E5 + AITeamVN; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-aiteamvn-raw-anchors-reformulated-dense` — E5 + AITeamVN; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-aiteamvn-raw-anchors-reformulated-bm25` — E5 + AITeamVN; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-aiteamvn-extraction-anchors-original-dense` — E5 + AITeamVN; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-aiteamvn-extraction-anchors-original-bm25` — E5 + AITeamVN; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-aiteamvn-extraction-anchors-reformulated-dense` — E5 + AITeamVN; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-aiteamvn-extraction-anchors-reformulated-bm25` — E5 + AITeamVN; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-aiteamvn-raw-extraction-anchors-original-dense` — E5 + AITeamVN; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-aiteamvn-raw-extraction-anchors-original-bm25` — E5 + AITeamVN; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-aiteamvn-raw-extraction-anchors-reformulated-dense` — E5 + AITeamVN; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-aiteamvn-raw-extraction-anchors-reformulated-bm25` — E5 + AITeamVN; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### E5 + Jina

- [ ] `ALQAC/p3-e5-jina-raw-original-dense` — E5 + Jina; raw; original query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-jina-raw-original-bm25` — E5 + Jina; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-jina-raw-reformulated-dense` — E5 + Jina; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-jina-raw-reformulated-bm25` — E5 + Jina; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-jina-extraction-original-dense` — E5 + Jina; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-jina-extraction-original-bm25` — E5 + Jina; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-jina-extraction-reformulated-dense` — E5 + Jina; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-jina-extraction-reformulated-bm25` — E5 + Jina; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-jina-anchors-original-dense` — E5 + Jina; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-jina-anchors-original-bm25` — E5 + Jina; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-jina-anchors-reformulated-dense` — E5 + Jina; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-jina-anchors-reformulated-bm25` — E5 + Jina; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-jina-raw-extraction-original-dense` — E5 + Jina; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-jina-raw-extraction-original-bm25` — E5 + Jina; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-jina-raw-extraction-reformulated-dense` — E5 + Jina; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-jina-raw-extraction-reformulated-bm25` — E5 + Jina; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-jina-raw-anchors-original-dense` — E5 + Jina; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-jina-raw-anchors-original-bm25` — E5 + Jina; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-jina-raw-anchors-reformulated-dense` — E5 + Jina; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-jina-raw-anchors-reformulated-bm25` — E5 + Jina; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-jina-extraction-anchors-original-dense` — E5 + Jina; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-jina-extraction-anchors-original-bm25` — E5 + Jina; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-jina-extraction-anchors-reformulated-dense` — E5 + Jina; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-jina-extraction-anchors-reformulated-bm25` — E5 + Jina; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-jina-raw-extraction-anchors-original-dense` — E5 + Jina; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-jina-raw-extraction-anchors-original-bm25` — E5 + Jina; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-jina-raw-extraction-anchors-reformulated-dense` — E5 + Jina; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-jina-raw-extraction-anchors-reformulated-bm25` — E5 + Jina; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### OpenAI + AITeamVN

- [ ] `ALQAC/p3-openai-aiteamvn-raw-original-dense` — OpenAI + AITeamVN; raw; original query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-openai-aiteamvn-raw-original-bm25` — OpenAI + AITeamVN; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-openai-aiteamvn-raw-reformulated-dense` — OpenAI + AITeamVN; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-openai-aiteamvn-raw-reformulated-bm25` — OpenAI + AITeamVN; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-openai-aiteamvn-extraction-original-dense` — OpenAI + AITeamVN; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-openai-aiteamvn-extraction-original-bm25` — OpenAI + AITeamVN; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-openai-aiteamvn-extraction-reformulated-dense` — OpenAI + AITeamVN; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-openai-aiteamvn-extraction-reformulated-bm25` — OpenAI + AITeamVN; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-openai-aiteamvn-anchors-original-dense` — OpenAI + AITeamVN; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-openai-aiteamvn-anchors-original-bm25` — OpenAI + AITeamVN; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-openai-aiteamvn-anchors-reformulated-dense` — OpenAI + AITeamVN; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-openai-aiteamvn-anchors-reformulated-bm25` — OpenAI + AITeamVN; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-openai-aiteamvn-raw-extraction-original-dense` — OpenAI + AITeamVN; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-openai-aiteamvn-raw-extraction-original-bm25` — OpenAI + AITeamVN; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-openai-aiteamvn-raw-extraction-reformulated-dense` — OpenAI + AITeamVN; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-openai-aiteamvn-raw-extraction-reformulated-bm25` — OpenAI + AITeamVN; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-openai-aiteamvn-raw-anchors-original-dense` — OpenAI + AITeamVN; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-openai-aiteamvn-raw-anchors-original-bm25` — OpenAI + AITeamVN; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-openai-aiteamvn-raw-anchors-reformulated-dense` — OpenAI + AITeamVN; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-openai-aiteamvn-raw-anchors-reformulated-bm25` — OpenAI + AITeamVN; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-openai-aiteamvn-extraction-anchors-original-dense` — OpenAI + AITeamVN; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-openai-aiteamvn-extraction-anchors-original-bm25` — OpenAI + AITeamVN; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-openai-aiteamvn-extraction-anchors-reformulated-dense` — OpenAI + AITeamVN; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-openai-aiteamvn-extraction-anchors-reformulated-bm25` — OpenAI + AITeamVN; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-openai-aiteamvn-raw-extraction-anchors-original-dense` — OpenAI + AITeamVN; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-openai-aiteamvn-raw-extraction-anchors-original-bm25` — OpenAI + AITeamVN; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-openai-aiteamvn-raw-extraction-anchors-reformulated-dense` — OpenAI + AITeamVN; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-openai-aiteamvn-raw-extraction-anchors-reformulated-bm25` — OpenAI + AITeamVN; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### OpenAI + Jina

- [ ] `ALQAC/p3-openai-jina-raw-original-dense` — OpenAI + Jina; raw; original query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-openai-jina-raw-original-bm25` — OpenAI + Jina; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-openai-jina-raw-reformulated-dense` — OpenAI + Jina; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-openai-jina-raw-reformulated-bm25` — OpenAI + Jina; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-openai-jina-extraction-original-dense` — OpenAI + Jina; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-openai-jina-extraction-original-bm25` — OpenAI + Jina; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-openai-jina-extraction-reformulated-dense` — OpenAI + Jina; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-openai-jina-extraction-reformulated-bm25` — OpenAI + Jina; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-openai-jina-anchors-original-dense` — OpenAI + Jina; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-openai-jina-anchors-original-bm25` — OpenAI + Jina; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-openai-jina-anchors-reformulated-dense` — OpenAI + Jina; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-openai-jina-anchors-reformulated-bm25` — OpenAI + Jina; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-openai-jina-raw-extraction-original-dense` — OpenAI + Jina; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-openai-jina-raw-extraction-original-bm25` — OpenAI + Jina; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-openai-jina-raw-extraction-reformulated-dense` — OpenAI + Jina; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-openai-jina-raw-extraction-reformulated-bm25` — OpenAI + Jina; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-openai-jina-raw-anchors-original-dense` — OpenAI + Jina; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-openai-jina-raw-anchors-original-bm25` — OpenAI + Jina; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-openai-jina-raw-anchors-reformulated-dense` — OpenAI + Jina; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-openai-jina-raw-anchors-reformulated-bm25` — OpenAI + Jina; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-openai-jina-extraction-anchors-original-dense` — OpenAI + Jina; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-openai-jina-extraction-anchors-original-bm25` — OpenAI + Jina; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-openai-jina-extraction-anchors-reformulated-dense` — OpenAI + Jina; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-openai-jina-extraction-anchors-reformulated-bm25` — OpenAI + Jina; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-openai-jina-raw-extraction-anchors-original-dense` — OpenAI + Jina; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-openai-jina-raw-extraction-anchors-original-bm25` — OpenAI + Jina; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-openai-jina-raw-extraction-anchors-reformulated-dense` — OpenAI + Jina; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-openai-jina-raw-extraction-anchors-reformulated-bm25` — OpenAI + Jina; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### AITeamVN + Jina

- [ ] `ALQAC/p3-aiteamvn-jina-raw-original-dense` — AITeamVN + Jina; raw; original query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-aiteamvn-jina-raw-original-bm25` — AITeamVN + Jina; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-aiteamvn-jina-raw-reformulated-dense` — AITeamVN + Jina; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-aiteamvn-jina-raw-reformulated-bm25` — AITeamVN + Jina; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-aiteamvn-jina-extraction-original-dense` — AITeamVN + Jina; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-aiteamvn-jina-extraction-original-bm25` — AITeamVN + Jina; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-aiteamvn-jina-extraction-reformulated-dense` — AITeamVN + Jina; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-aiteamvn-jina-extraction-reformulated-bm25` — AITeamVN + Jina; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-aiteamvn-jina-anchors-original-dense` — AITeamVN + Jina; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-aiteamvn-jina-anchors-original-bm25` — AITeamVN + Jina; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-aiteamvn-jina-anchors-reformulated-dense` — AITeamVN + Jina; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-aiteamvn-jina-anchors-reformulated-bm25` — AITeamVN + Jina; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-aiteamvn-jina-raw-extraction-original-dense` — AITeamVN + Jina; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-aiteamvn-jina-raw-extraction-original-bm25` — AITeamVN + Jina; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-aiteamvn-jina-raw-extraction-reformulated-dense` — AITeamVN + Jina; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-aiteamvn-jina-raw-extraction-reformulated-bm25` — AITeamVN + Jina; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-aiteamvn-jina-raw-anchors-original-dense` — AITeamVN + Jina; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-aiteamvn-jina-raw-anchors-original-bm25` — AITeamVN + Jina; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-aiteamvn-jina-raw-anchors-reformulated-dense` — AITeamVN + Jina; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-aiteamvn-jina-raw-anchors-reformulated-bm25` — AITeamVN + Jina; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-aiteamvn-jina-extraction-anchors-original-dense` — AITeamVN + Jina; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-aiteamvn-jina-extraction-anchors-original-bm25` — AITeamVN + Jina; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-aiteamvn-jina-extraction-anchors-reformulated-dense` — AITeamVN + Jina; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-aiteamvn-jina-extraction-anchors-reformulated-bm25` — AITeamVN + Jina; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-aiteamvn-jina-raw-extraction-anchors-original-dense` — AITeamVN + Jina; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-aiteamvn-jina-raw-extraction-anchors-original-bm25` — AITeamVN + Jina; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-aiteamvn-jina-raw-extraction-anchors-reformulated-dense` — AITeamVN + Jina; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-aiteamvn-jina-raw-extraction-anchors-reformulated-bm25` — AITeamVN + Jina; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### E5 + OpenAI + AITeamVN

- [ ] `ALQAC/p3-e5-openai-aiteamvn-raw-original-dense` — E5 + OpenAI + AITeamVN; raw; original query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-openai-aiteamvn-raw-original-bm25` — E5 + OpenAI + AITeamVN; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-openai-aiteamvn-raw-reformulated-dense` — E5 + OpenAI + AITeamVN; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-openai-aiteamvn-raw-reformulated-bm25` — E5 + OpenAI + AITeamVN; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-openai-aiteamvn-extraction-original-dense` — E5 + OpenAI + AITeamVN; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-openai-aiteamvn-extraction-original-bm25` — E5 + OpenAI + AITeamVN; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-openai-aiteamvn-extraction-reformulated-dense` — E5 + OpenAI + AITeamVN; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-openai-aiteamvn-extraction-reformulated-bm25` — E5 + OpenAI + AITeamVN; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-openai-aiteamvn-anchors-original-dense` — E5 + OpenAI + AITeamVN; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-openai-aiteamvn-anchors-original-bm25` — E5 + OpenAI + AITeamVN; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-openai-aiteamvn-anchors-reformulated-dense` — E5 + OpenAI + AITeamVN; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-openai-aiteamvn-anchors-reformulated-bm25` — E5 + OpenAI + AITeamVN; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-openai-aiteamvn-raw-extraction-original-dense` — E5 + OpenAI + AITeamVN; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-openai-aiteamvn-raw-extraction-original-bm25` — E5 + OpenAI + AITeamVN; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-openai-aiteamvn-raw-extraction-reformulated-dense` — E5 + OpenAI + AITeamVN; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-openai-aiteamvn-raw-extraction-reformulated-bm25` — E5 + OpenAI + AITeamVN; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-openai-aiteamvn-raw-anchors-original-dense` — E5 + OpenAI + AITeamVN; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-openai-aiteamvn-raw-anchors-original-bm25` — E5 + OpenAI + AITeamVN; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-openai-aiteamvn-raw-anchors-reformulated-dense` — E5 + OpenAI + AITeamVN; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-openai-aiteamvn-raw-anchors-reformulated-bm25` — E5 + OpenAI + AITeamVN; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-openai-aiteamvn-extraction-anchors-original-dense` — E5 + OpenAI + AITeamVN; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-openai-aiteamvn-extraction-anchors-original-bm25` — E5 + OpenAI + AITeamVN; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-openai-aiteamvn-extraction-anchors-reformulated-dense` — E5 + OpenAI + AITeamVN; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-openai-aiteamvn-extraction-anchors-reformulated-bm25` — E5 + OpenAI + AITeamVN; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-openai-aiteamvn-raw-extraction-anchors-original-dense` — E5 + OpenAI + AITeamVN; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-openai-aiteamvn-raw-extraction-anchors-original-bm25` — E5 + OpenAI + AITeamVN; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-openai-aiteamvn-raw-extraction-anchors-reformulated-dense` — E5 + OpenAI + AITeamVN; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-openai-aiteamvn-raw-extraction-anchors-reformulated-bm25` — E5 + OpenAI + AITeamVN; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### E5 + OpenAI + Jina

- [ ] `ALQAC/p3-e5-openai-jina-raw-original-dense` — E5 + OpenAI + Jina; raw; original query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-openai-jina-raw-original-bm25` — E5 + OpenAI + Jina; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-openai-jina-raw-reformulated-dense` — E5 + OpenAI + Jina; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-openai-jina-raw-reformulated-bm25` — E5 + OpenAI + Jina; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-openai-jina-extraction-original-dense` — E5 + OpenAI + Jina; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-openai-jina-extraction-original-bm25` — E5 + OpenAI + Jina; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-openai-jina-extraction-reformulated-dense` — E5 + OpenAI + Jina; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-openai-jina-extraction-reformulated-bm25` — E5 + OpenAI + Jina; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-openai-jina-anchors-original-dense` — E5 + OpenAI + Jina; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-openai-jina-anchors-original-bm25` — E5 + OpenAI + Jina; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-openai-jina-anchors-reformulated-dense` — E5 + OpenAI + Jina; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-openai-jina-anchors-reformulated-bm25` — E5 + OpenAI + Jina; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-openai-jina-raw-extraction-original-dense` — E5 + OpenAI + Jina; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-openai-jina-raw-extraction-original-bm25` — E5 + OpenAI + Jina; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-openai-jina-raw-extraction-reformulated-dense` — E5 + OpenAI + Jina; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-openai-jina-raw-extraction-reformulated-bm25` — E5 + OpenAI + Jina; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-openai-jina-raw-anchors-original-dense` — E5 + OpenAI + Jina; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-openai-jina-raw-anchors-original-bm25` — E5 + OpenAI + Jina; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-openai-jina-raw-anchors-reformulated-dense` — E5 + OpenAI + Jina; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-openai-jina-raw-anchors-reformulated-bm25` — E5 + OpenAI + Jina; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-openai-jina-extraction-anchors-original-dense` — E5 + OpenAI + Jina; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-openai-jina-extraction-anchors-original-bm25` — E5 + OpenAI + Jina; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-openai-jina-extraction-anchors-reformulated-dense` — E5 + OpenAI + Jina; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-openai-jina-extraction-anchors-reformulated-bm25` — E5 + OpenAI + Jina; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-openai-jina-raw-extraction-anchors-original-dense` — E5 + OpenAI + Jina; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-openai-jina-raw-extraction-anchors-original-bm25` — E5 + OpenAI + Jina; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-openai-jina-raw-extraction-anchors-reformulated-dense` — E5 + OpenAI + Jina; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-openai-jina-raw-extraction-anchors-reformulated-bm25` — E5 + OpenAI + Jina; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### E5 + AITeamVN + Jina

- [ ] `ALQAC/p3-e5-aiteamvn-jina-raw-original-dense` — E5 + AITeamVN + Jina; raw; original query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-aiteamvn-jina-raw-original-bm25` — E5 + AITeamVN + Jina; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-aiteamvn-jina-raw-reformulated-dense` — E5 + AITeamVN + Jina; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-aiteamvn-jina-raw-reformulated-bm25` — E5 + AITeamVN + Jina; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-aiteamvn-jina-extraction-original-dense` — E5 + AITeamVN + Jina; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-aiteamvn-jina-extraction-original-bm25` — E5 + AITeamVN + Jina; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-aiteamvn-jina-extraction-reformulated-dense` — E5 + AITeamVN + Jina; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-aiteamvn-jina-extraction-reformulated-bm25` — E5 + AITeamVN + Jina; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-aiteamvn-jina-anchors-original-dense` — E5 + AITeamVN + Jina; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-aiteamvn-jina-anchors-original-bm25` — E5 + AITeamVN + Jina; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-aiteamvn-jina-anchors-reformulated-dense` — E5 + AITeamVN + Jina; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-aiteamvn-jina-anchors-reformulated-bm25` — E5 + AITeamVN + Jina; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-aiteamvn-jina-raw-extraction-original-dense` — E5 + AITeamVN + Jina; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-aiteamvn-jina-raw-extraction-original-bm25` — E5 + AITeamVN + Jina; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-aiteamvn-jina-raw-extraction-reformulated-dense` — E5 + AITeamVN + Jina; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-aiteamvn-jina-raw-extraction-reformulated-bm25` — E5 + AITeamVN + Jina; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-aiteamvn-jina-raw-anchors-original-dense` — E5 + AITeamVN + Jina; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-aiteamvn-jina-raw-anchors-original-bm25` — E5 + AITeamVN + Jina; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-aiteamvn-jina-raw-anchors-reformulated-dense` — E5 + AITeamVN + Jina; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-aiteamvn-jina-raw-anchors-reformulated-bm25` — E5 + AITeamVN + Jina; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-aiteamvn-jina-extraction-anchors-original-dense` — E5 + AITeamVN + Jina; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-aiteamvn-jina-extraction-anchors-original-bm25` — E5 + AITeamVN + Jina; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-aiteamvn-jina-extraction-anchors-reformulated-dense` — E5 + AITeamVN + Jina; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-aiteamvn-jina-extraction-anchors-reformulated-bm25` — E5 + AITeamVN + Jina; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-aiteamvn-jina-raw-extraction-anchors-original-dense` — E5 + AITeamVN + Jina; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-aiteamvn-jina-raw-extraction-anchors-original-bm25` — E5 + AITeamVN + Jina; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-aiteamvn-jina-raw-extraction-anchors-reformulated-dense` — E5 + AITeamVN + Jina; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-aiteamvn-jina-raw-extraction-anchors-reformulated-bm25` — E5 + AITeamVN + Jina; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### OpenAI + AITeamVN + Jina

- [ ] `ALQAC/p3-openai-aiteamvn-jina-raw-original-dense` — OpenAI + AITeamVN + Jina; raw; original query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-openai-aiteamvn-jina-raw-original-bm25` — OpenAI + AITeamVN + Jina; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-openai-aiteamvn-jina-raw-reformulated-dense` — OpenAI + AITeamVN + Jina; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-openai-aiteamvn-jina-raw-reformulated-bm25` — OpenAI + AITeamVN + Jina; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-openai-aiteamvn-jina-extraction-original-dense` — OpenAI + AITeamVN + Jina; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-openai-aiteamvn-jina-extraction-original-bm25` — OpenAI + AITeamVN + Jina; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-openai-aiteamvn-jina-extraction-reformulated-dense` — OpenAI + AITeamVN + Jina; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-openai-aiteamvn-jina-extraction-reformulated-bm25` — OpenAI + AITeamVN + Jina; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-openai-aiteamvn-jina-anchors-original-dense` — OpenAI + AITeamVN + Jina; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-openai-aiteamvn-jina-anchors-original-bm25` — OpenAI + AITeamVN + Jina; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-openai-aiteamvn-jina-anchors-reformulated-dense` — OpenAI + AITeamVN + Jina; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-openai-aiteamvn-jina-anchors-reformulated-bm25` — OpenAI + AITeamVN + Jina; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-openai-aiteamvn-jina-raw-extraction-original-dense` — OpenAI + AITeamVN + Jina; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-openai-aiteamvn-jina-raw-extraction-original-bm25` — OpenAI + AITeamVN + Jina; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-openai-aiteamvn-jina-raw-extraction-reformulated-dense` — OpenAI + AITeamVN + Jina; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-openai-aiteamvn-jina-raw-extraction-reformulated-bm25` — OpenAI + AITeamVN + Jina; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-openai-aiteamvn-jina-raw-anchors-original-dense` — OpenAI + AITeamVN + Jina; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-openai-aiteamvn-jina-raw-anchors-original-bm25` — OpenAI + AITeamVN + Jina; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-openai-aiteamvn-jina-raw-anchors-reformulated-dense` — OpenAI + AITeamVN + Jina; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-openai-aiteamvn-jina-raw-anchors-reformulated-bm25` — OpenAI + AITeamVN + Jina; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-openai-aiteamvn-jina-extraction-anchors-original-dense` — OpenAI + AITeamVN + Jina; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-openai-aiteamvn-jina-extraction-anchors-original-bm25` — OpenAI + AITeamVN + Jina; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-openai-aiteamvn-jina-extraction-anchors-reformulated-dense` — OpenAI + AITeamVN + Jina; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-openai-aiteamvn-jina-extraction-anchors-reformulated-bm25` — OpenAI + AITeamVN + Jina; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-openai-aiteamvn-jina-raw-extraction-anchors-original-dense` — OpenAI + AITeamVN + Jina; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-openai-aiteamvn-jina-raw-extraction-anchors-original-bm25` — OpenAI + AITeamVN + Jina; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-openai-aiteamvn-jina-raw-extraction-anchors-reformulated-dense` — OpenAI + AITeamVN + Jina; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-openai-aiteamvn-jina-raw-extraction-anchors-reformulated-bm25` — OpenAI + AITeamVN + Jina; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### E5 + OpenAI + AITeamVN + Jina

- [ ] `ALQAC/p3-e5-openai-aiteamvn-jina-raw-original-dense` — E5 + OpenAI + AITeamVN + Jina; raw; original query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-openai-aiteamvn-jina-raw-original-bm25` — E5 + OpenAI + AITeamVN + Jina; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-openai-aiteamvn-jina-raw-reformulated-dense` — E5 + OpenAI + AITeamVN + Jina; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-openai-aiteamvn-jina-raw-reformulated-bm25` — E5 + OpenAI + AITeamVN + Jina; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-openai-aiteamvn-jina-extraction-original-dense` — E5 + OpenAI + AITeamVN + Jina; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-openai-aiteamvn-jina-extraction-original-bm25` — E5 + OpenAI + AITeamVN + Jina; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-openai-aiteamvn-jina-extraction-reformulated-dense` — E5 + OpenAI + AITeamVN + Jina; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-openai-aiteamvn-jina-extraction-reformulated-bm25` — E5 + OpenAI + AITeamVN + Jina; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-openai-aiteamvn-jina-anchors-original-dense` — E5 + OpenAI + AITeamVN + Jina; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-openai-aiteamvn-jina-anchors-original-bm25` — E5 + OpenAI + AITeamVN + Jina; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-openai-aiteamvn-jina-anchors-reformulated-dense` — E5 + OpenAI + AITeamVN + Jina; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-openai-aiteamvn-jina-anchors-reformulated-bm25` — E5 + OpenAI + AITeamVN + Jina; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-openai-aiteamvn-jina-raw-extraction-original-dense` — E5 + OpenAI + AITeamVN + Jina; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-openai-aiteamvn-jina-raw-extraction-original-bm25` — E5 + OpenAI + AITeamVN + Jina; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-openai-aiteamvn-jina-raw-extraction-reformulated-dense` — E5 + OpenAI + AITeamVN + Jina; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-openai-aiteamvn-jina-raw-extraction-reformulated-bm25` — E5 + OpenAI + AITeamVN + Jina; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-openai-aiteamvn-jina-raw-anchors-original-dense` — E5 + OpenAI + AITeamVN + Jina; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-openai-aiteamvn-jina-raw-anchors-original-bm25` — E5 + OpenAI + AITeamVN + Jina; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-openai-aiteamvn-jina-raw-anchors-reformulated-dense` — E5 + OpenAI + AITeamVN + Jina; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-openai-aiteamvn-jina-raw-anchors-reformulated-bm25` — E5 + OpenAI + AITeamVN + Jina; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-openai-aiteamvn-jina-extraction-anchors-original-dense` — E5 + OpenAI + AITeamVN + Jina; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-openai-aiteamvn-jina-extraction-anchors-original-bm25` — E5 + OpenAI + AITeamVN + Jina; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-openai-aiteamvn-jina-extraction-anchors-reformulated-dense` — E5 + OpenAI + AITeamVN + Jina; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-openai-aiteamvn-jina-extraction-anchors-reformulated-bm25` — E5 + OpenAI + AITeamVN + Jina; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-openai-aiteamvn-jina-raw-extraction-anchors-original-dense` — E5 + OpenAI + AITeamVN + Jina; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-openai-aiteamvn-jina-raw-extraction-anchors-original-bm25` — E5 + OpenAI + AITeamVN + Jina; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-openai-aiteamvn-jina-raw-extraction-anchors-reformulated-dense` — E5 + OpenAI + AITeamVN + Jina; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ALQAC/p3-e5-openai-aiteamvn-jina-raw-extraction-anchors-reformulated-bm25` — E5 + OpenAI + AITeamVN + Jina; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.

#### ZaloLegalQA — 372 experiments

##### E5

- [ ] `ZaloLegalQA/p3-e5-raw-extraction-original-dense` — E5; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-raw-extraction-original-bm25` — E5; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-raw-extraction-reformulated-dense` — E5; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-raw-extraction-reformulated-bm25` — E5; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-raw-anchors-original-dense` — E5; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-raw-anchors-original-bm25` — E5; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-raw-anchors-reformulated-dense` — E5; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-raw-anchors-reformulated-bm25` — E5; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-extraction-anchors-original-dense` — E5; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-extraction-anchors-original-bm25` — E5; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-extraction-anchors-reformulated-dense` — E5; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-extraction-anchors-reformulated-bm25` — E5; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-raw-extraction-anchors-original-dense` — E5; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-raw-extraction-anchors-original-bm25` — E5; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-raw-extraction-anchors-reformulated-dense` — E5; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-raw-extraction-anchors-reformulated-bm25` — E5; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### OpenAI

- [ ] `ZaloLegalQA/p3-openai-raw-extraction-original-dense` — OpenAI; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-openai-raw-extraction-original-bm25` — OpenAI; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-openai-raw-extraction-reformulated-dense` — OpenAI; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-openai-raw-extraction-reformulated-bm25` — OpenAI; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-openai-raw-anchors-original-dense` — OpenAI; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-openai-raw-anchors-original-bm25` — OpenAI; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-openai-raw-anchors-reformulated-dense` — OpenAI; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-openai-raw-anchors-reformulated-bm25` — OpenAI; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-openai-extraction-anchors-original-dense` — OpenAI; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-openai-extraction-anchors-original-bm25` — OpenAI; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-openai-extraction-anchors-reformulated-dense` — OpenAI; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-openai-extraction-anchors-reformulated-bm25` — OpenAI; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-openai-raw-extraction-anchors-original-dense` — OpenAI; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-openai-raw-extraction-anchors-original-bm25` — OpenAI; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-openai-raw-extraction-anchors-reformulated-dense` — OpenAI; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-openai-raw-extraction-anchors-reformulated-bm25` — OpenAI; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### AITeamVN

- [ ] `ZaloLegalQA/p3-aiteamvn-raw-extraction-original-dense` — AITeamVN; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-aiteamvn-raw-extraction-original-bm25` — AITeamVN; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-aiteamvn-raw-extraction-reformulated-dense` — AITeamVN; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-aiteamvn-raw-extraction-reformulated-bm25` — AITeamVN; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-aiteamvn-raw-anchors-original-dense` — AITeamVN; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-aiteamvn-raw-anchors-original-bm25` — AITeamVN; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-aiteamvn-raw-anchors-reformulated-dense` — AITeamVN; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-aiteamvn-raw-anchors-reformulated-bm25` — AITeamVN; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-aiteamvn-extraction-anchors-original-dense` — AITeamVN; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-aiteamvn-extraction-anchors-original-bm25` — AITeamVN; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-aiteamvn-extraction-anchors-reformulated-dense` — AITeamVN; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-aiteamvn-extraction-anchors-reformulated-bm25` — AITeamVN; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-aiteamvn-raw-extraction-anchors-original-dense` — AITeamVN; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-aiteamvn-raw-extraction-anchors-original-bm25` — AITeamVN; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-aiteamvn-raw-extraction-anchors-reformulated-dense` — AITeamVN; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-aiteamvn-raw-extraction-anchors-reformulated-bm25` — AITeamVN; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### Jina

- [ ] `ZaloLegalQA/p3-jina-raw-extraction-original-dense` — Jina; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-jina-raw-extraction-original-bm25` — Jina; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-jina-raw-extraction-reformulated-dense` — Jina; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-jina-raw-extraction-reformulated-bm25` — Jina; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-jina-raw-anchors-original-dense` — Jina; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-jina-raw-anchors-original-bm25` — Jina; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-jina-raw-anchors-reformulated-dense` — Jina; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-jina-raw-anchors-reformulated-bm25` — Jina; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-jina-extraction-anchors-original-dense` — Jina; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-jina-extraction-anchors-original-bm25` — Jina; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-jina-extraction-anchors-reformulated-dense` — Jina; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-jina-extraction-anchors-reformulated-bm25` — Jina; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-jina-raw-extraction-anchors-original-dense` — Jina; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-jina-raw-extraction-anchors-original-bm25` — Jina; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-jina-raw-extraction-anchors-reformulated-dense` — Jina; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-jina-raw-extraction-anchors-reformulated-bm25` — Jina; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### E5 + OpenAI

- [ ] `ZaloLegalQA/p3-e5-openai-raw-original-dense` — E5 + OpenAI; raw; original query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-openai-raw-original-bm25` — E5 + OpenAI; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-openai-raw-reformulated-dense` — E5 + OpenAI; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-openai-raw-reformulated-bm25` — E5 + OpenAI; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-openai-extraction-original-dense` — E5 + OpenAI; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-openai-extraction-original-bm25` — E5 + OpenAI; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-openai-extraction-reformulated-dense` — E5 + OpenAI; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-openai-extraction-reformulated-bm25` — E5 + OpenAI; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-openai-anchors-original-dense` — E5 + OpenAI; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-openai-anchors-original-bm25` — E5 + OpenAI; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-openai-anchors-reformulated-dense` — E5 + OpenAI; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-openai-anchors-reformulated-bm25` — E5 + OpenAI; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-openai-raw-extraction-original-dense` — E5 + OpenAI; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-openai-raw-extraction-original-bm25` — E5 + OpenAI; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-openai-raw-extraction-reformulated-dense` — E5 + OpenAI; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-openai-raw-extraction-reformulated-bm25` — E5 + OpenAI; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-openai-raw-anchors-original-dense` — E5 + OpenAI; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-openai-raw-anchors-original-bm25` — E5 + OpenAI; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-openai-raw-anchors-reformulated-dense` — E5 + OpenAI; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-openai-raw-anchors-reformulated-bm25` — E5 + OpenAI; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-openai-extraction-anchors-original-dense` — E5 + OpenAI; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-openai-extraction-anchors-original-bm25` — E5 + OpenAI; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-openai-extraction-anchors-reformulated-dense` — E5 + OpenAI; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-openai-extraction-anchors-reformulated-bm25` — E5 + OpenAI; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-openai-raw-extraction-anchors-original-dense` — E5 + OpenAI; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-openai-raw-extraction-anchors-original-bm25` — E5 + OpenAI; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-openai-raw-extraction-anchors-reformulated-dense` — E5 + OpenAI; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-openai-raw-extraction-anchors-reformulated-bm25` — E5 + OpenAI; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### E5 + AITeamVN

- [ ] `ZaloLegalQA/p3-e5-aiteamvn-raw-original-dense` — E5 + AITeamVN; raw; original query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-aiteamvn-raw-original-bm25` — E5 + AITeamVN; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-aiteamvn-raw-reformulated-dense` — E5 + AITeamVN; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-aiteamvn-raw-reformulated-bm25` — E5 + AITeamVN; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-aiteamvn-extraction-original-dense` — E5 + AITeamVN; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-aiteamvn-extraction-original-bm25` — E5 + AITeamVN; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-aiteamvn-extraction-reformulated-dense` — E5 + AITeamVN; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-aiteamvn-extraction-reformulated-bm25` — E5 + AITeamVN; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-aiteamvn-anchors-original-dense` — E5 + AITeamVN; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-aiteamvn-anchors-original-bm25` — E5 + AITeamVN; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-aiteamvn-anchors-reformulated-dense` — E5 + AITeamVN; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-aiteamvn-anchors-reformulated-bm25` — E5 + AITeamVN; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-aiteamvn-raw-extraction-original-dense` — E5 + AITeamVN; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-aiteamvn-raw-extraction-original-bm25` — E5 + AITeamVN; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-aiteamvn-raw-extraction-reformulated-dense` — E5 + AITeamVN; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-aiteamvn-raw-extraction-reformulated-bm25` — E5 + AITeamVN; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-aiteamvn-raw-anchors-original-dense` — E5 + AITeamVN; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-aiteamvn-raw-anchors-original-bm25` — E5 + AITeamVN; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-aiteamvn-raw-anchors-reformulated-dense` — E5 + AITeamVN; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-aiteamvn-raw-anchors-reformulated-bm25` — E5 + AITeamVN; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-aiteamvn-extraction-anchors-original-dense` — E5 + AITeamVN; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-aiteamvn-extraction-anchors-original-bm25` — E5 + AITeamVN; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-aiteamvn-extraction-anchors-reformulated-dense` — E5 + AITeamVN; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-aiteamvn-extraction-anchors-reformulated-bm25` — E5 + AITeamVN; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-aiteamvn-raw-extraction-anchors-original-dense` — E5 + AITeamVN; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-aiteamvn-raw-extraction-anchors-original-bm25` — E5 + AITeamVN; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-aiteamvn-raw-extraction-anchors-reformulated-dense` — E5 + AITeamVN; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-aiteamvn-raw-extraction-anchors-reformulated-bm25` — E5 + AITeamVN; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### E5 + Jina

- [ ] `ZaloLegalQA/p3-e5-jina-raw-original-dense` — E5 + Jina; raw; original query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-jina-raw-original-bm25` — E5 + Jina; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-jina-raw-reformulated-dense` — E5 + Jina; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-jina-raw-reformulated-bm25` — E5 + Jina; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-jina-extraction-original-dense` — E5 + Jina; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-jina-extraction-original-bm25` — E5 + Jina; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-jina-extraction-reformulated-dense` — E5 + Jina; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-jina-extraction-reformulated-bm25` — E5 + Jina; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-jina-anchors-original-dense` — E5 + Jina; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-jina-anchors-original-bm25` — E5 + Jina; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-jina-anchors-reformulated-dense` — E5 + Jina; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-jina-anchors-reformulated-bm25` — E5 + Jina; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-jina-raw-extraction-original-dense` — E5 + Jina; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-jina-raw-extraction-original-bm25` — E5 + Jina; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-jina-raw-extraction-reformulated-dense` — E5 + Jina; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-jina-raw-extraction-reformulated-bm25` — E5 + Jina; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-jina-raw-anchors-original-dense` — E5 + Jina; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-jina-raw-anchors-original-bm25` — E5 + Jina; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-jina-raw-anchors-reformulated-dense` — E5 + Jina; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-jina-raw-anchors-reformulated-bm25` — E5 + Jina; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-jina-extraction-anchors-original-dense` — E5 + Jina; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-jina-extraction-anchors-original-bm25` — E5 + Jina; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-jina-extraction-anchors-reformulated-dense` — E5 + Jina; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-jina-extraction-anchors-reformulated-bm25` — E5 + Jina; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-jina-raw-extraction-anchors-original-dense` — E5 + Jina; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-jina-raw-extraction-anchors-original-bm25` — E5 + Jina; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-jina-raw-extraction-anchors-reformulated-dense` — E5 + Jina; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-jina-raw-extraction-anchors-reformulated-bm25` — E5 + Jina; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### OpenAI + AITeamVN

- [ ] `ZaloLegalQA/p3-openai-aiteamvn-raw-original-dense` — OpenAI + AITeamVN; raw; original query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-openai-aiteamvn-raw-original-bm25` — OpenAI + AITeamVN; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-openai-aiteamvn-raw-reformulated-dense` — OpenAI + AITeamVN; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-openai-aiteamvn-raw-reformulated-bm25` — OpenAI + AITeamVN; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-openai-aiteamvn-extraction-original-dense` — OpenAI + AITeamVN; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-openai-aiteamvn-extraction-original-bm25` — OpenAI + AITeamVN; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-openai-aiteamvn-extraction-reformulated-dense` — OpenAI + AITeamVN; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-openai-aiteamvn-extraction-reformulated-bm25` — OpenAI + AITeamVN; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-openai-aiteamvn-anchors-original-dense` — OpenAI + AITeamVN; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-openai-aiteamvn-anchors-original-bm25` — OpenAI + AITeamVN; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-openai-aiteamvn-anchors-reformulated-dense` — OpenAI + AITeamVN; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-openai-aiteamvn-anchors-reformulated-bm25` — OpenAI + AITeamVN; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-openai-aiteamvn-raw-extraction-original-dense` — OpenAI + AITeamVN; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-openai-aiteamvn-raw-extraction-original-bm25` — OpenAI + AITeamVN; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-openai-aiteamvn-raw-extraction-reformulated-dense` — OpenAI + AITeamVN; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-openai-aiteamvn-raw-extraction-reformulated-bm25` — OpenAI + AITeamVN; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-openai-aiteamvn-raw-anchors-original-dense` — OpenAI + AITeamVN; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-openai-aiteamvn-raw-anchors-original-bm25` — OpenAI + AITeamVN; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-openai-aiteamvn-raw-anchors-reformulated-dense` — OpenAI + AITeamVN; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-openai-aiteamvn-raw-anchors-reformulated-bm25` — OpenAI + AITeamVN; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-openai-aiteamvn-extraction-anchors-original-dense` — OpenAI + AITeamVN; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-openai-aiteamvn-extraction-anchors-original-bm25` — OpenAI + AITeamVN; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-openai-aiteamvn-extraction-anchors-reformulated-dense` — OpenAI + AITeamVN; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-openai-aiteamvn-extraction-anchors-reformulated-bm25` — OpenAI + AITeamVN; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-openai-aiteamvn-raw-extraction-anchors-original-dense` — OpenAI + AITeamVN; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-openai-aiteamvn-raw-extraction-anchors-original-bm25` — OpenAI + AITeamVN; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-openai-aiteamvn-raw-extraction-anchors-reformulated-dense` — OpenAI + AITeamVN; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-openai-aiteamvn-raw-extraction-anchors-reformulated-bm25` — OpenAI + AITeamVN; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### OpenAI + Jina

- [ ] `ZaloLegalQA/p3-openai-jina-raw-original-dense` — OpenAI + Jina; raw; original query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-openai-jina-raw-original-bm25` — OpenAI + Jina; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-openai-jina-raw-reformulated-dense` — OpenAI + Jina; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-openai-jina-raw-reformulated-bm25` — OpenAI + Jina; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-openai-jina-extraction-original-dense` — OpenAI + Jina; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-openai-jina-extraction-original-bm25` — OpenAI + Jina; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-openai-jina-extraction-reformulated-dense` — OpenAI + Jina; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-openai-jina-extraction-reformulated-bm25` — OpenAI + Jina; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-openai-jina-anchors-original-dense` — OpenAI + Jina; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-openai-jina-anchors-original-bm25` — OpenAI + Jina; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-openai-jina-anchors-reformulated-dense` — OpenAI + Jina; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-openai-jina-anchors-reformulated-bm25` — OpenAI + Jina; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-openai-jina-raw-extraction-original-dense` — OpenAI + Jina; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-openai-jina-raw-extraction-original-bm25` — OpenAI + Jina; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-openai-jina-raw-extraction-reformulated-dense` — OpenAI + Jina; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-openai-jina-raw-extraction-reformulated-bm25` — OpenAI + Jina; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-openai-jina-raw-anchors-original-dense` — OpenAI + Jina; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-openai-jina-raw-anchors-original-bm25` — OpenAI + Jina; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-openai-jina-raw-anchors-reformulated-dense` — OpenAI + Jina; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-openai-jina-raw-anchors-reformulated-bm25` — OpenAI + Jina; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-openai-jina-extraction-anchors-original-dense` — OpenAI + Jina; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-openai-jina-extraction-anchors-original-bm25` — OpenAI + Jina; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-openai-jina-extraction-anchors-reformulated-dense` — OpenAI + Jina; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-openai-jina-extraction-anchors-reformulated-bm25` — OpenAI + Jina; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-openai-jina-raw-extraction-anchors-original-dense` — OpenAI + Jina; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-openai-jina-raw-extraction-anchors-original-bm25` — OpenAI + Jina; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-openai-jina-raw-extraction-anchors-reformulated-dense` — OpenAI + Jina; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-openai-jina-raw-extraction-anchors-reformulated-bm25` — OpenAI + Jina; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### AITeamVN + Jina

- [ ] `ZaloLegalQA/p3-aiteamvn-jina-raw-original-dense` — AITeamVN + Jina; raw; original query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-aiteamvn-jina-raw-original-bm25` — AITeamVN + Jina; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-aiteamvn-jina-raw-reformulated-dense` — AITeamVN + Jina; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-aiteamvn-jina-raw-reformulated-bm25` — AITeamVN + Jina; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-aiteamvn-jina-extraction-original-dense` — AITeamVN + Jina; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-aiteamvn-jina-extraction-original-bm25` — AITeamVN + Jina; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-aiteamvn-jina-extraction-reformulated-dense` — AITeamVN + Jina; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-aiteamvn-jina-extraction-reformulated-bm25` — AITeamVN + Jina; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-aiteamvn-jina-anchors-original-dense` — AITeamVN + Jina; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-aiteamvn-jina-anchors-original-bm25` — AITeamVN + Jina; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-aiteamvn-jina-anchors-reformulated-dense` — AITeamVN + Jina; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-aiteamvn-jina-anchors-reformulated-bm25` — AITeamVN + Jina; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-aiteamvn-jina-raw-extraction-original-dense` — AITeamVN + Jina; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-aiteamvn-jina-raw-extraction-original-bm25` — AITeamVN + Jina; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-aiteamvn-jina-raw-extraction-reformulated-dense` — AITeamVN + Jina; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-aiteamvn-jina-raw-extraction-reformulated-bm25` — AITeamVN + Jina; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-aiteamvn-jina-raw-anchors-original-dense` — AITeamVN + Jina; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-aiteamvn-jina-raw-anchors-original-bm25` — AITeamVN + Jina; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-aiteamvn-jina-raw-anchors-reformulated-dense` — AITeamVN + Jina; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-aiteamvn-jina-raw-anchors-reformulated-bm25` — AITeamVN + Jina; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-aiteamvn-jina-extraction-anchors-original-dense` — AITeamVN + Jina; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-aiteamvn-jina-extraction-anchors-original-bm25` — AITeamVN + Jina; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-aiteamvn-jina-extraction-anchors-reformulated-dense` — AITeamVN + Jina; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-aiteamvn-jina-extraction-anchors-reformulated-bm25` — AITeamVN + Jina; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-aiteamvn-jina-raw-extraction-anchors-original-dense` — AITeamVN + Jina; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-aiteamvn-jina-raw-extraction-anchors-original-bm25` — AITeamVN + Jina; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-aiteamvn-jina-raw-extraction-anchors-reformulated-dense` — AITeamVN + Jina; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-aiteamvn-jina-raw-extraction-anchors-reformulated-bm25` — AITeamVN + Jina; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### E5 + OpenAI + AITeamVN

- [ ] `ZaloLegalQA/p3-e5-openai-aiteamvn-raw-original-dense` — E5 + OpenAI + AITeamVN; raw; original query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-openai-aiteamvn-raw-original-bm25` — E5 + OpenAI + AITeamVN; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-openai-aiteamvn-raw-reformulated-dense` — E5 + OpenAI + AITeamVN; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-openai-aiteamvn-raw-reformulated-bm25` — E5 + OpenAI + AITeamVN; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-openai-aiteamvn-extraction-original-dense` — E5 + OpenAI + AITeamVN; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-openai-aiteamvn-extraction-original-bm25` — E5 + OpenAI + AITeamVN; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-openai-aiteamvn-extraction-reformulated-dense` — E5 + OpenAI + AITeamVN; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-openai-aiteamvn-extraction-reformulated-bm25` — E5 + OpenAI + AITeamVN; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-openai-aiteamvn-anchors-original-dense` — E5 + OpenAI + AITeamVN; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-openai-aiteamvn-anchors-original-bm25` — E5 + OpenAI + AITeamVN; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-openai-aiteamvn-anchors-reformulated-dense` — E5 + OpenAI + AITeamVN; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-openai-aiteamvn-anchors-reformulated-bm25` — E5 + OpenAI + AITeamVN; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-openai-aiteamvn-raw-extraction-original-dense` — E5 + OpenAI + AITeamVN; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-openai-aiteamvn-raw-extraction-original-bm25` — E5 + OpenAI + AITeamVN; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-openai-aiteamvn-raw-extraction-reformulated-dense` — E5 + OpenAI + AITeamVN; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-openai-aiteamvn-raw-extraction-reformulated-bm25` — E5 + OpenAI + AITeamVN; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-openai-aiteamvn-raw-anchors-original-dense` — E5 + OpenAI + AITeamVN; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-openai-aiteamvn-raw-anchors-original-bm25` — E5 + OpenAI + AITeamVN; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-openai-aiteamvn-raw-anchors-reformulated-dense` — E5 + OpenAI + AITeamVN; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-openai-aiteamvn-raw-anchors-reformulated-bm25` — E5 + OpenAI + AITeamVN; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-openai-aiteamvn-extraction-anchors-original-dense` — E5 + OpenAI + AITeamVN; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-openai-aiteamvn-extraction-anchors-original-bm25` — E5 + OpenAI + AITeamVN; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-openai-aiteamvn-extraction-anchors-reformulated-dense` — E5 + OpenAI + AITeamVN; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-openai-aiteamvn-extraction-anchors-reformulated-bm25` — E5 + OpenAI + AITeamVN; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-openai-aiteamvn-raw-extraction-anchors-original-dense` — E5 + OpenAI + AITeamVN; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-openai-aiteamvn-raw-extraction-anchors-original-bm25` — E5 + OpenAI + AITeamVN; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-openai-aiteamvn-raw-extraction-anchors-reformulated-dense` — E5 + OpenAI + AITeamVN; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-openai-aiteamvn-raw-extraction-anchors-reformulated-bm25` — E5 + OpenAI + AITeamVN; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### E5 + OpenAI + Jina

- [ ] `ZaloLegalQA/p3-e5-openai-jina-raw-original-dense` — E5 + OpenAI + Jina; raw; original query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-openai-jina-raw-original-bm25` — E5 + OpenAI + Jina; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-openai-jina-raw-reformulated-dense` — E5 + OpenAI + Jina; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-openai-jina-raw-reformulated-bm25` — E5 + OpenAI + Jina; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-openai-jina-extraction-original-dense` — E5 + OpenAI + Jina; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-openai-jina-extraction-original-bm25` — E5 + OpenAI + Jina; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-openai-jina-extraction-reformulated-dense` — E5 + OpenAI + Jina; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-openai-jina-extraction-reformulated-bm25` — E5 + OpenAI + Jina; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-openai-jina-anchors-original-dense` — E5 + OpenAI + Jina; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-openai-jina-anchors-original-bm25` — E5 + OpenAI + Jina; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-openai-jina-anchors-reformulated-dense` — E5 + OpenAI + Jina; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-openai-jina-anchors-reformulated-bm25` — E5 + OpenAI + Jina; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-openai-jina-raw-extraction-original-dense` — E5 + OpenAI + Jina; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-openai-jina-raw-extraction-original-bm25` — E5 + OpenAI + Jina; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-openai-jina-raw-extraction-reformulated-dense` — E5 + OpenAI + Jina; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-openai-jina-raw-extraction-reformulated-bm25` — E5 + OpenAI + Jina; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-openai-jina-raw-anchors-original-dense` — E5 + OpenAI + Jina; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-openai-jina-raw-anchors-original-bm25` — E5 + OpenAI + Jina; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-openai-jina-raw-anchors-reformulated-dense` — E5 + OpenAI + Jina; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-openai-jina-raw-anchors-reformulated-bm25` — E5 + OpenAI + Jina; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-openai-jina-extraction-anchors-original-dense` — E5 + OpenAI + Jina; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-openai-jina-extraction-anchors-original-bm25` — E5 + OpenAI + Jina; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-openai-jina-extraction-anchors-reformulated-dense` — E5 + OpenAI + Jina; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-openai-jina-extraction-anchors-reformulated-bm25` — E5 + OpenAI + Jina; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-openai-jina-raw-extraction-anchors-original-dense` — E5 + OpenAI + Jina; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-openai-jina-raw-extraction-anchors-original-bm25` — E5 + OpenAI + Jina; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-openai-jina-raw-extraction-anchors-reformulated-dense` — E5 + OpenAI + Jina; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-openai-jina-raw-extraction-anchors-reformulated-bm25` — E5 + OpenAI + Jina; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### E5 + AITeamVN + Jina

- [ ] `ZaloLegalQA/p3-e5-aiteamvn-jina-raw-original-dense` — E5 + AITeamVN + Jina; raw; original query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-aiteamvn-jina-raw-original-bm25` — E5 + AITeamVN + Jina; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-aiteamvn-jina-raw-reformulated-dense` — E5 + AITeamVN + Jina; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-aiteamvn-jina-raw-reformulated-bm25` — E5 + AITeamVN + Jina; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-aiteamvn-jina-extraction-original-dense` — E5 + AITeamVN + Jina; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-aiteamvn-jina-extraction-original-bm25` — E5 + AITeamVN + Jina; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-aiteamvn-jina-extraction-reformulated-dense` — E5 + AITeamVN + Jina; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-aiteamvn-jina-extraction-reformulated-bm25` — E5 + AITeamVN + Jina; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-aiteamvn-jina-anchors-original-dense` — E5 + AITeamVN + Jina; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-aiteamvn-jina-anchors-original-bm25` — E5 + AITeamVN + Jina; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-aiteamvn-jina-anchors-reformulated-dense` — E5 + AITeamVN + Jina; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-aiteamvn-jina-anchors-reformulated-bm25` — E5 + AITeamVN + Jina; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-aiteamvn-jina-raw-extraction-original-dense` — E5 + AITeamVN + Jina; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-aiteamvn-jina-raw-extraction-original-bm25` — E5 + AITeamVN + Jina; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-aiteamvn-jina-raw-extraction-reformulated-dense` — E5 + AITeamVN + Jina; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-aiteamvn-jina-raw-extraction-reformulated-bm25` — E5 + AITeamVN + Jina; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-aiteamvn-jina-raw-anchors-original-dense` — E5 + AITeamVN + Jina; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-aiteamvn-jina-raw-anchors-original-bm25` — E5 + AITeamVN + Jina; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-aiteamvn-jina-raw-anchors-reformulated-dense` — E5 + AITeamVN + Jina; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-aiteamvn-jina-raw-anchors-reformulated-bm25` — E5 + AITeamVN + Jina; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-aiteamvn-jina-extraction-anchors-original-dense` — E5 + AITeamVN + Jina; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-aiteamvn-jina-extraction-anchors-original-bm25` — E5 + AITeamVN + Jina; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-aiteamvn-jina-extraction-anchors-reformulated-dense` — E5 + AITeamVN + Jina; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-aiteamvn-jina-extraction-anchors-reformulated-bm25` — E5 + AITeamVN + Jina; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-aiteamvn-jina-raw-extraction-anchors-original-dense` — E5 + AITeamVN + Jina; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-aiteamvn-jina-raw-extraction-anchors-original-bm25` — E5 + AITeamVN + Jina; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-aiteamvn-jina-raw-extraction-anchors-reformulated-dense` — E5 + AITeamVN + Jina; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-aiteamvn-jina-raw-extraction-anchors-reformulated-bm25` — E5 + AITeamVN + Jina; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### OpenAI + AITeamVN + Jina

- [ ] `ZaloLegalQA/p3-openai-aiteamvn-jina-raw-original-dense` — OpenAI + AITeamVN + Jina; raw; original query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-openai-aiteamvn-jina-raw-original-bm25` — OpenAI + AITeamVN + Jina; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-openai-aiteamvn-jina-raw-reformulated-dense` — OpenAI + AITeamVN + Jina; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-openai-aiteamvn-jina-raw-reformulated-bm25` — OpenAI + AITeamVN + Jina; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-openai-aiteamvn-jina-extraction-original-dense` — OpenAI + AITeamVN + Jina; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-openai-aiteamvn-jina-extraction-original-bm25` — OpenAI + AITeamVN + Jina; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-openai-aiteamvn-jina-extraction-reformulated-dense` — OpenAI + AITeamVN + Jina; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-openai-aiteamvn-jina-extraction-reformulated-bm25` — OpenAI + AITeamVN + Jina; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-openai-aiteamvn-jina-anchors-original-dense` — OpenAI + AITeamVN + Jina; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-openai-aiteamvn-jina-anchors-original-bm25` — OpenAI + AITeamVN + Jina; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-openai-aiteamvn-jina-anchors-reformulated-dense` — OpenAI + AITeamVN + Jina; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-openai-aiteamvn-jina-anchors-reformulated-bm25` — OpenAI + AITeamVN + Jina; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-openai-aiteamvn-jina-raw-extraction-original-dense` — OpenAI + AITeamVN + Jina; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-openai-aiteamvn-jina-raw-extraction-original-bm25` — OpenAI + AITeamVN + Jina; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-openai-aiteamvn-jina-raw-extraction-reformulated-dense` — OpenAI + AITeamVN + Jina; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-openai-aiteamvn-jina-raw-extraction-reformulated-bm25` — OpenAI + AITeamVN + Jina; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-openai-aiteamvn-jina-raw-anchors-original-dense` — OpenAI + AITeamVN + Jina; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-openai-aiteamvn-jina-raw-anchors-original-bm25` — OpenAI + AITeamVN + Jina; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-openai-aiteamvn-jina-raw-anchors-reformulated-dense` — OpenAI + AITeamVN + Jina; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-openai-aiteamvn-jina-raw-anchors-reformulated-bm25` — OpenAI + AITeamVN + Jina; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-openai-aiteamvn-jina-extraction-anchors-original-dense` — OpenAI + AITeamVN + Jina; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-openai-aiteamvn-jina-extraction-anchors-original-bm25` — OpenAI + AITeamVN + Jina; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-openai-aiteamvn-jina-extraction-anchors-reformulated-dense` — OpenAI + AITeamVN + Jina; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-openai-aiteamvn-jina-extraction-anchors-reformulated-bm25` — OpenAI + AITeamVN + Jina; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-openai-aiteamvn-jina-raw-extraction-anchors-original-dense` — OpenAI + AITeamVN + Jina; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-openai-aiteamvn-jina-raw-extraction-anchors-original-bm25` — OpenAI + AITeamVN + Jina; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-openai-aiteamvn-jina-raw-extraction-anchors-reformulated-dense` — OpenAI + AITeamVN + Jina; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-openai-aiteamvn-jina-raw-extraction-anchors-reformulated-bm25` — OpenAI + AITeamVN + Jina; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### E5 + OpenAI + AITeamVN + Jina

- [ ] `ZaloLegalQA/p3-e5-openai-aiteamvn-jina-raw-original-dense` — E5 + OpenAI + AITeamVN + Jina; raw; original query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-openai-aiteamvn-jina-raw-original-bm25` — E5 + OpenAI + AITeamVN + Jina; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-openai-aiteamvn-jina-raw-reformulated-dense` — E5 + OpenAI + AITeamVN + Jina; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-openai-aiteamvn-jina-raw-reformulated-bm25` — E5 + OpenAI + AITeamVN + Jina; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-openai-aiteamvn-jina-extraction-original-dense` — E5 + OpenAI + AITeamVN + Jina; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-openai-aiteamvn-jina-extraction-original-bm25` — E5 + OpenAI + AITeamVN + Jina; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-openai-aiteamvn-jina-extraction-reformulated-dense` — E5 + OpenAI + AITeamVN + Jina; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-openai-aiteamvn-jina-extraction-reformulated-bm25` — E5 + OpenAI + AITeamVN + Jina; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-openai-aiteamvn-jina-anchors-original-dense` — E5 + OpenAI + AITeamVN + Jina; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-openai-aiteamvn-jina-anchors-original-bm25` — E5 + OpenAI + AITeamVN + Jina; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-openai-aiteamvn-jina-anchors-reformulated-dense` — E5 + OpenAI + AITeamVN + Jina; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-openai-aiteamvn-jina-anchors-reformulated-bm25` — E5 + OpenAI + AITeamVN + Jina; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-openai-aiteamvn-jina-raw-extraction-original-dense` — E5 + OpenAI + AITeamVN + Jina; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-openai-aiteamvn-jina-raw-extraction-original-bm25` — E5 + OpenAI + AITeamVN + Jina; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-openai-aiteamvn-jina-raw-extraction-reformulated-dense` — E5 + OpenAI + AITeamVN + Jina; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-openai-aiteamvn-jina-raw-extraction-reformulated-bm25` — E5 + OpenAI + AITeamVN + Jina; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-openai-aiteamvn-jina-raw-anchors-original-dense` — E5 + OpenAI + AITeamVN + Jina; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-openai-aiteamvn-jina-raw-anchors-original-bm25` — E5 + OpenAI + AITeamVN + Jina; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-openai-aiteamvn-jina-raw-anchors-reformulated-dense` — E5 + OpenAI + AITeamVN + Jina; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-openai-aiteamvn-jina-raw-anchors-reformulated-bm25` — E5 + OpenAI + AITeamVN + Jina; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-openai-aiteamvn-jina-extraction-anchors-original-dense` — E5 + OpenAI + AITeamVN + Jina; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-openai-aiteamvn-jina-extraction-anchors-original-bm25` — E5 + OpenAI + AITeamVN + Jina; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-openai-aiteamvn-jina-extraction-anchors-reformulated-dense` — E5 + OpenAI + AITeamVN + Jina; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-openai-aiteamvn-jina-extraction-anchors-reformulated-bm25` — E5 + OpenAI + AITeamVN + Jina; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-openai-aiteamvn-jina-raw-extraction-anchors-original-dense` — E5 + OpenAI + AITeamVN + Jina; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-openai-aiteamvn-jina-raw-extraction-anchors-original-bm25` — E5 + OpenAI + AITeamVN + Jina; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-openai-aiteamvn-jina-raw-extraction-anchors-reformulated-dense` — E5 + OpenAI + AITeamVN + Jina; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ZaloLegalQA/p3-e5-openai-aiteamvn-jina-raw-extraction-anchors-reformulated-bm25` — E5 + OpenAI + AITeamVN + Jina; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.

#### ViNewsQA — 372 experiments

##### E5

- [ ] `ViNewsQA/p3-e5-raw-extraction-original-dense` — E5; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-raw-extraction-original-bm25` — E5; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-raw-extraction-reformulated-dense` — E5; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-raw-extraction-reformulated-bm25` — E5; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-raw-anchors-original-dense` — E5; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-raw-anchors-original-bm25` — E5; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-raw-anchors-reformulated-dense` — E5; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-raw-anchors-reformulated-bm25` — E5; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-extraction-anchors-original-dense` — E5; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-extraction-anchors-original-bm25` — E5; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-extraction-anchors-reformulated-dense` — E5; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-extraction-anchors-reformulated-bm25` — E5; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-raw-extraction-anchors-original-dense` — E5; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-raw-extraction-anchors-original-bm25` — E5; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-raw-extraction-anchors-reformulated-dense` — E5; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-raw-extraction-anchors-reformulated-bm25` — E5; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### OpenAI

- [ ] `ViNewsQA/p3-openai-raw-extraction-original-dense` — OpenAI; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-openai-raw-extraction-original-bm25` — OpenAI; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-openai-raw-extraction-reformulated-dense` — OpenAI; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-openai-raw-extraction-reformulated-bm25` — OpenAI; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-openai-raw-anchors-original-dense` — OpenAI; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-openai-raw-anchors-original-bm25` — OpenAI; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-openai-raw-anchors-reformulated-dense` — OpenAI; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-openai-raw-anchors-reformulated-bm25` — OpenAI; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-openai-extraction-anchors-original-dense` — OpenAI; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-openai-extraction-anchors-original-bm25` — OpenAI; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-openai-extraction-anchors-reformulated-dense` — OpenAI; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-openai-extraction-anchors-reformulated-bm25` — OpenAI; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-openai-raw-extraction-anchors-original-dense` — OpenAI; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-openai-raw-extraction-anchors-original-bm25` — OpenAI; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-openai-raw-extraction-anchors-reformulated-dense` — OpenAI; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-openai-raw-extraction-anchors-reformulated-bm25` — OpenAI; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### AITeamVN

- [ ] `ViNewsQA/p3-aiteamvn-raw-extraction-original-dense` — AITeamVN; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-aiteamvn-raw-extraction-original-bm25` — AITeamVN; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-aiteamvn-raw-extraction-reformulated-dense` — AITeamVN; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-aiteamvn-raw-extraction-reformulated-bm25` — AITeamVN; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-aiteamvn-raw-anchors-original-dense` — AITeamVN; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-aiteamvn-raw-anchors-original-bm25` — AITeamVN; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-aiteamvn-raw-anchors-reformulated-dense` — AITeamVN; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-aiteamvn-raw-anchors-reformulated-bm25` — AITeamVN; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-aiteamvn-extraction-anchors-original-dense` — AITeamVN; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-aiteamvn-extraction-anchors-original-bm25` — AITeamVN; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-aiteamvn-extraction-anchors-reformulated-dense` — AITeamVN; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-aiteamvn-extraction-anchors-reformulated-bm25` — AITeamVN; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-aiteamvn-raw-extraction-anchors-original-dense` — AITeamVN; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-aiteamvn-raw-extraction-anchors-original-bm25` — AITeamVN; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-aiteamvn-raw-extraction-anchors-reformulated-dense` — AITeamVN; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-aiteamvn-raw-extraction-anchors-reformulated-bm25` — AITeamVN; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### Jina

- [ ] `ViNewsQA/p3-jina-raw-extraction-original-dense` — Jina; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-jina-raw-extraction-original-bm25` — Jina; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-jina-raw-extraction-reformulated-dense` — Jina; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-jina-raw-extraction-reformulated-bm25` — Jina; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-jina-raw-anchors-original-dense` — Jina; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-jina-raw-anchors-original-bm25` — Jina; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-jina-raw-anchors-reformulated-dense` — Jina; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-jina-raw-anchors-reformulated-bm25` — Jina; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-jina-extraction-anchors-original-dense` — Jina; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-jina-extraction-anchors-original-bm25` — Jina; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-jina-extraction-anchors-reformulated-dense` — Jina; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-jina-extraction-anchors-reformulated-bm25` — Jina; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-jina-raw-extraction-anchors-original-dense` — Jina; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-jina-raw-extraction-anchors-original-bm25` — Jina; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-jina-raw-extraction-anchors-reformulated-dense` — Jina; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-jina-raw-extraction-anchors-reformulated-bm25` — Jina; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### E5 + OpenAI

- [ ] `ViNewsQA/p3-e5-openai-raw-original-dense` — E5 + OpenAI; raw; original query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-openai-raw-original-bm25` — E5 + OpenAI; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-openai-raw-reformulated-dense` — E5 + OpenAI; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-openai-raw-reformulated-bm25` — E5 + OpenAI; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-openai-extraction-original-dense` — E5 + OpenAI; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-openai-extraction-original-bm25` — E5 + OpenAI; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-openai-extraction-reformulated-dense` — E5 + OpenAI; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-openai-extraction-reformulated-bm25` — E5 + OpenAI; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-openai-anchors-original-dense` — E5 + OpenAI; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-openai-anchors-original-bm25` — E5 + OpenAI; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-openai-anchors-reformulated-dense` — E5 + OpenAI; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-openai-anchors-reformulated-bm25` — E5 + OpenAI; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-openai-raw-extraction-original-dense` — E5 + OpenAI; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-openai-raw-extraction-original-bm25` — E5 + OpenAI; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-openai-raw-extraction-reformulated-dense` — E5 + OpenAI; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-openai-raw-extraction-reformulated-bm25` — E5 + OpenAI; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-openai-raw-anchors-original-dense` — E5 + OpenAI; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-openai-raw-anchors-original-bm25` — E5 + OpenAI; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-openai-raw-anchors-reformulated-dense` — E5 + OpenAI; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-openai-raw-anchors-reformulated-bm25` — E5 + OpenAI; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-openai-extraction-anchors-original-dense` — E5 + OpenAI; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-openai-extraction-anchors-original-bm25` — E5 + OpenAI; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-openai-extraction-anchors-reformulated-dense` — E5 + OpenAI; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-openai-extraction-anchors-reformulated-bm25` — E5 + OpenAI; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-openai-raw-extraction-anchors-original-dense` — E5 + OpenAI; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-openai-raw-extraction-anchors-original-bm25` — E5 + OpenAI; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-openai-raw-extraction-anchors-reformulated-dense` — E5 + OpenAI; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-openai-raw-extraction-anchors-reformulated-bm25` — E5 + OpenAI; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### E5 + AITeamVN

- [ ] `ViNewsQA/p3-e5-aiteamvn-raw-original-dense` — E5 + AITeamVN; raw; original query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-aiteamvn-raw-original-bm25` — E5 + AITeamVN; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-aiteamvn-raw-reformulated-dense` — E5 + AITeamVN; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-aiteamvn-raw-reformulated-bm25` — E5 + AITeamVN; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-aiteamvn-extraction-original-dense` — E5 + AITeamVN; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-aiteamvn-extraction-original-bm25` — E5 + AITeamVN; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-aiteamvn-extraction-reformulated-dense` — E5 + AITeamVN; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-aiteamvn-extraction-reformulated-bm25` — E5 + AITeamVN; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-aiteamvn-anchors-original-dense` — E5 + AITeamVN; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-aiteamvn-anchors-original-bm25` — E5 + AITeamVN; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-aiteamvn-anchors-reformulated-dense` — E5 + AITeamVN; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-aiteamvn-anchors-reformulated-bm25` — E5 + AITeamVN; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-aiteamvn-raw-extraction-original-dense` — E5 + AITeamVN; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-aiteamvn-raw-extraction-original-bm25` — E5 + AITeamVN; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-aiteamvn-raw-extraction-reformulated-dense` — E5 + AITeamVN; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-aiteamvn-raw-extraction-reformulated-bm25` — E5 + AITeamVN; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-aiteamvn-raw-anchors-original-dense` — E5 + AITeamVN; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-aiteamvn-raw-anchors-original-bm25` — E5 + AITeamVN; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-aiteamvn-raw-anchors-reformulated-dense` — E5 + AITeamVN; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-aiteamvn-raw-anchors-reformulated-bm25` — E5 + AITeamVN; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-aiteamvn-extraction-anchors-original-dense` — E5 + AITeamVN; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-aiteamvn-extraction-anchors-original-bm25` — E5 + AITeamVN; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-aiteamvn-extraction-anchors-reformulated-dense` — E5 + AITeamVN; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-aiteamvn-extraction-anchors-reformulated-bm25` — E5 + AITeamVN; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-aiteamvn-raw-extraction-anchors-original-dense` — E5 + AITeamVN; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-aiteamvn-raw-extraction-anchors-original-bm25` — E5 + AITeamVN; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-aiteamvn-raw-extraction-anchors-reformulated-dense` — E5 + AITeamVN; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-aiteamvn-raw-extraction-anchors-reformulated-bm25` — E5 + AITeamVN; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### E5 + Jina

- [ ] `ViNewsQA/p3-e5-jina-raw-original-dense` — E5 + Jina; raw; original query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-jina-raw-original-bm25` — E5 + Jina; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-jina-raw-reformulated-dense` — E5 + Jina; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-jina-raw-reformulated-bm25` — E5 + Jina; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-jina-extraction-original-dense` — E5 + Jina; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-jina-extraction-original-bm25` — E5 + Jina; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-jina-extraction-reformulated-dense` — E5 + Jina; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-jina-extraction-reformulated-bm25` — E5 + Jina; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-jina-anchors-original-dense` — E5 + Jina; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-jina-anchors-original-bm25` — E5 + Jina; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-jina-anchors-reformulated-dense` — E5 + Jina; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-jina-anchors-reformulated-bm25` — E5 + Jina; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-jina-raw-extraction-original-dense` — E5 + Jina; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-jina-raw-extraction-original-bm25` — E5 + Jina; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-jina-raw-extraction-reformulated-dense` — E5 + Jina; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-jina-raw-extraction-reformulated-bm25` — E5 + Jina; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-jina-raw-anchors-original-dense` — E5 + Jina; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-jina-raw-anchors-original-bm25` — E5 + Jina; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-jina-raw-anchors-reformulated-dense` — E5 + Jina; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-jina-raw-anchors-reformulated-bm25` — E5 + Jina; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-jina-extraction-anchors-original-dense` — E5 + Jina; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-jina-extraction-anchors-original-bm25` — E5 + Jina; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-jina-extraction-anchors-reformulated-dense` — E5 + Jina; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-jina-extraction-anchors-reformulated-bm25` — E5 + Jina; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-jina-raw-extraction-anchors-original-dense` — E5 + Jina; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-jina-raw-extraction-anchors-original-bm25` — E5 + Jina; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-jina-raw-extraction-anchors-reformulated-dense` — E5 + Jina; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-jina-raw-extraction-anchors-reformulated-bm25` — E5 + Jina; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### OpenAI + AITeamVN

- [ ] `ViNewsQA/p3-openai-aiteamvn-raw-original-dense` — OpenAI + AITeamVN; raw; original query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-openai-aiteamvn-raw-original-bm25` — OpenAI + AITeamVN; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-openai-aiteamvn-raw-reformulated-dense` — OpenAI + AITeamVN; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-openai-aiteamvn-raw-reformulated-bm25` — OpenAI + AITeamVN; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-openai-aiteamvn-extraction-original-dense` — OpenAI + AITeamVN; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-openai-aiteamvn-extraction-original-bm25` — OpenAI + AITeamVN; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-openai-aiteamvn-extraction-reformulated-dense` — OpenAI + AITeamVN; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-openai-aiteamvn-extraction-reformulated-bm25` — OpenAI + AITeamVN; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-openai-aiteamvn-anchors-original-dense` — OpenAI + AITeamVN; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-openai-aiteamvn-anchors-original-bm25` — OpenAI + AITeamVN; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-openai-aiteamvn-anchors-reformulated-dense` — OpenAI + AITeamVN; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-openai-aiteamvn-anchors-reformulated-bm25` — OpenAI + AITeamVN; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-openai-aiteamvn-raw-extraction-original-dense` — OpenAI + AITeamVN; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-openai-aiteamvn-raw-extraction-original-bm25` — OpenAI + AITeamVN; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-openai-aiteamvn-raw-extraction-reformulated-dense` — OpenAI + AITeamVN; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-openai-aiteamvn-raw-extraction-reformulated-bm25` — OpenAI + AITeamVN; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-openai-aiteamvn-raw-anchors-original-dense` — OpenAI + AITeamVN; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-openai-aiteamvn-raw-anchors-original-bm25` — OpenAI + AITeamVN; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-openai-aiteamvn-raw-anchors-reformulated-dense` — OpenAI + AITeamVN; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-openai-aiteamvn-raw-anchors-reformulated-bm25` — OpenAI + AITeamVN; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-openai-aiteamvn-extraction-anchors-original-dense` — OpenAI + AITeamVN; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-openai-aiteamvn-extraction-anchors-original-bm25` — OpenAI + AITeamVN; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-openai-aiteamvn-extraction-anchors-reformulated-dense` — OpenAI + AITeamVN; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-openai-aiteamvn-extraction-anchors-reformulated-bm25` — OpenAI + AITeamVN; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-openai-aiteamvn-raw-extraction-anchors-original-dense` — OpenAI + AITeamVN; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-openai-aiteamvn-raw-extraction-anchors-original-bm25` — OpenAI + AITeamVN; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-openai-aiteamvn-raw-extraction-anchors-reformulated-dense` — OpenAI + AITeamVN; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-openai-aiteamvn-raw-extraction-anchors-reformulated-bm25` — OpenAI + AITeamVN; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### OpenAI + Jina

- [ ] `ViNewsQA/p3-openai-jina-raw-original-dense` — OpenAI + Jina; raw; original query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-openai-jina-raw-original-bm25` — OpenAI + Jina; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-openai-jina-raw-reformulated-dense` — OpenAI + Jina; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-openai-jina-raw-reformulated-bm25` — OpenAI + Jina; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-openai-jina-extraction-original-dense` — OpenAI + Jina; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-openai-jina-extraction-original-bm25` — OpenAI + Jina; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-openai-jina-extraction-reformulated-dense` — OpenAI + Jina; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-openai-jina-extraction-reformulated-bm25` — OpenAI + Jina; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-openai-jina-anchors-original-dense` — OpenAI + Jina; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-openai-jina-anchors-original-bm25` — OpenAI + Jina; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-openai-jina-anchors-reformulated-dense` — OpenAI + Jina; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-openai-jina-anchors-reformulated-bm25` — OpenAI + Jina; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-openai-jina-raw-extraction-original-dense` — OpenAI + Jina; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-openai-jina-raw-extraction-original-bm25` — OpenAI + Jina; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-openai-jina-raw-extraction-reformulated-dense` — OpenAI + Jina; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-openai-jina-raw-extraction-reformulated-bm25` — OpenAI + Jina; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-openai-jina-raw-anchors-original-dense` — OpenAI + Jina; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-openai-jina-raw-anchors-original-bm25` — OpenAI + Jina; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-openai-jina-raw-anchors-reformulated-dense` — OpenAI + Jina; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-openai-jina-raw-anchors-reformulated-bm25` — OpenAI + Jina; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-openai-jina-extraction-anchors-original-dense` — OpenAI + Jina; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-openai-jina-extraction-anchors-original-bm25` — OpenAI + Jina; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-openai-jina-extraction-anchors-reformulated-dense` — OpenAI + Jina; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-openai-jina-extraction-anchors-reformulated-bm25` — OpenAI + Jina; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-openai-jina-raw-extraction-anchors-original-dense` — OpenAI + Jina; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-openai-jina-raw-extraction-anchors-original-bm25` — OpenAI + Jina; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-openai-jina-raw-extraction-anchors-reformulated-dense` — OpenAI + Jina; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-openai-jina-raw-extraction-anchors-reformulated-bm25` — OpenAI + Jina; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### AITeamVN + Jina

- [ ] `ViNewsQA/p3-aiteamvn-jina-raw-original-dense` — AITeamVN + Jina; raw; original query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-aiteamvn-jina-raw-original-bm25` — AITeamVN + Jina; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-aiteamvn-jina-raw-reformulated-dense` — AITeamVN + Jina; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-aiteamvn-jina-raw-reformulated-bm25` — AITeamVN + Jina; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-aiteamvn-jina-extraction-original-dense` — AITeamVN + Jina; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-aiteamvn-jina-extraction-original-bm25` — AITeamVN + Jina; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-aiteamvn-jina-extraction-reformulated-dense` — AITeamVN + Jina; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-aiteamvn-jina-extraction-reformulated-bm25` — AITeamVN + Jina; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-aiteamvn-jina-anchors-original-dense` — AITeamVN + Jina; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-aiteamvn-jina-anchors-original-bm25` — AITeamVN + Jina; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-aiteamvn-jina-anchors-reformulated-dense` — AITeamVN + Jina; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-aiteamvn-jina-anchors-reformulated-bm25` — AITeamVN + Jina; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-aiteamvn-jina-raw-extraction-original-dense` — AITeamVN + Jina; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-aiteamvn-jina-raw-extraction-original-bm25` — AITeamVN + Jina; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-aiteamvn-jina-raw-extraction-reformulated-dense` — AITeamVN + Jina; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-aiteamvn-jina-raw-extraction-reformulated-bm25` — AITeamVN + Jina; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-aiteamvn-jina-raw-anchors-original-dense` — AITeamVN + Jina; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-aiteamvn-jina-raw-anchors-original-bm25` — AITeamVN + Jina; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-aiteamvn-jina-raw-anchors-reformulated-dense` — AITeamVN + Jina; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-aiteamvn-jina-raw-anchors-reformulated-bm25` — AITeamVN + Jina; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-aiteamvn-jina-extraction-anchors-original-dense` — AITeamVN + Jina; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-aiteamvn-jina-extraction-anchors-original-bm25` — AITeamVN + Jina; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-aiteamvn-jina-extraction-anchors-reformulated-dense` — AITeamVN + Jina; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-aiteamvn-jina-extraction-anchors-reformulated-bm25` — AITeamVN + Jina; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-aiteamvn-jina-raw-extraction-anchors-original-dense` — AITeamVN + Jina; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-aiteamvn-jina-raw-extraction-anchors-original-bm25` — AITeamVN + Jina; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-aiteamvn-jina-raw-extraction-anchors-reformulated-dense` — AITeamVN + Jina; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-aiteamvn-jina-raw-extraction-anchors-reformulated-bm25` — AITeamVN + Jina; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### E5 + OpenAI + AITeamVN

- [ ] `ViNewsQA/p3-e5-openai-aiteamvn-raw-original-dense` — E5 + OpenAI + AITeamVN; raw; original query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-openai-aiteamvn-raw-original-bm25` — E5 + OpenAI + AITeamVN; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-openai-aiteamvn-raw-reformulated-dense` — E5 + OpenAI + AITeamVN; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-openai-aiteamvn-raw-reformulated-bm25` — E5 + OpenAI + AITeamVN; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-openai-aiteamvn-extraction-original-dense` — E5 + OpenAI + AITeamVN; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-openai-aiteamvn-extraction-original-bm25` — E5 + OpenAI + AITeamVN; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-openai-aiteamvn-extraction-reformulated-dense` — E5 + OpenAI + AITeamVN; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-openai-aiteamvn-extraction-reformulated-bm25` — E5 + OpenAI + AITeamVN; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-openai-aiteamvn-anchors-original-dense` — E5 + OpenAI + AITeamVN; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-openai-aiteamvn-anchors-original-bm25` — E5 + OpenAI + AITeamVN; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-openai-aiteamvn-anchors-reformulated-dense` — E5 + OpenAI + AITeamVN; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-openai-aiteamvn-anchors-reformulated-bm25` — E5 + OpenAI + AITeamVN; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-openai-aiteamvn-raw-extraction-original-dense` — E5 + OpenAI + AITeamVN; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-openai-aiteamvn-raw-extraction-original-bm25` — E5 + OpenAI + AITeamVN; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-openai-aiteamvn-raw-extraction-reformulated-dense` — E5 + OpenAI + AITeamVN; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-openai-aiteamvn-raw-extraction-reformulated-bm25` — E5 + OpenAI + AITeamVN; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-openai-aiteamvn-raw-anchors-original-dense` — E5 + OpenAI + AITeamVN; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-openai-aiteamvn-raw-anchors-original-bm25` — E5 + OpenAI + AITeamVN; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-openai-aiteamvn-raw-anchors-reformulated-dense` — E5 + OpenAI + AITeamVN; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-openai-aiteamvn-raw-anchors-reformulated-bm25` — E5 + OpenAI + AITeamVN; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-openai-aiteamvn-extraction-anchors-original-dense` — E5 + OpenAI + AITeamVN; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-openai-aiteamvn-extraction-anchors-original-bm25` — E5 + OpenAI + AITeamVN; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-openai-aiteamvn-extraction-anchors-reformulated-dense` — E5 + OpenAI + AITeamVN; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-openai-aiteamvn-extraction-anchors-reformulated-bm25` — E5 + OpenAI + AITeamVN; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-openai-aiteamvn-raw-extraction-anchors-original-dense` — E5 + OpenAI + AITeamVN; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-openai-aiteamvn-raw-extraction-anchors-original-bm25` — E5 + OpenAI + AITeamVN; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-openai-aiteamvn-raw-extraction-anchors-reformulated-dense` — E5 + OpenAI + AITeamVN; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-openai-aiteamvn-raw-extraction-anchors-reformulated-bm25` — E5 + OpenAI + AITeamVN; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### E5 + OpenAI + Jina

- [ ] `ViNewsQA/p3-e5-openai-jina-raw-original-dense` — E5 + OpenAI + Jina; raw; original query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-openai-jina-raw-original-bm25` — E5 + OpenAI + Jina; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-openai-jina-raw-reformulated-dense` — E5 + OpenAI + Jina; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-openai-jina-raw-reformulated-bm25` — E5 + OpenAI + Jina; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-openai-jina-extraction-original-dense` — E5 + OpenAI + Jina; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-openai-jina-extraction-original-bm25` — E5 + OpenAI + Jina; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-openai-jina-extraction-reformulated-dense` — E5 + OpenAI + Jina; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-openai-jina-extraction-reformulated-bm25` — E5 + OpenAI + Jina; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-openai-jina-anchors-original-dense` — E5 + OpenAI + Jina; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-openai-jina-anchors-original-bm25` — E5 + OpenAI + Jina; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-openai-jina-anchors-reformulated-dense` — E5 + OpenAI + Jina; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-openai-jina-anchors-reformulated-bm25` — E5 + OpenAI + Jina; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-openai-jina-raw-extraction-original-dense` — E5 + OpenAI + Jina; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-openai-jina-raw-extraction-original-bm25` — E5 + OpenAI + Jina; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-openai-jina-raw-extraction-reformulated-dense` — E5 + OpenAI + Jina; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-openai-jina-raw-extraction-reformulated-bm25` — E5 + OpenAI + Jina; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-openai-jina-raw-anchors-original-dense` — E5 + OpenAI + Jina; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-openai-jina-raw-anchors-original-bm25` — E5 + OpenAI + Jina; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-openai-jina-raw-anchors-reformulated-dense` — E5 + OpenAI + Jina; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-openai-jina-raw-anchors-reformulated-bm25` — E5 + OpenAI + Jina; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-openai-jina-extraction-anchors-original-dense` — E5 + OpenAI + Jina; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-openai-jina-extraction-anchors-original-bm25` — E5 + OpenAI + Jina; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-openai-jina-extraction-anchors-reformulated-dense` — E5 + OpenAI + Jina; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-openai-jina-extraction-anchors-reformulated-bm25` — E5 + OpenAI + Jina; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-openai-jina-raw-extraction-anchors-original-dense` — E5 + OpenAI + Jina; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-openai-jina-raw-extraction-anchors-original-bm25` — E5 + OpenAI + Jina; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-openai-jina-raw-extraction-anchors-reformulated-dense` — E5 + OpenAI + Jina; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-openai-jina-raw-extraction-anchors-reformulated-bm25` — E5 + OpenAI + Jina; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### E5 + AITeamVN + Jina

- [ ] `ViNewsQA/p3-e5-aiteamvn-jina-raw-original-dense` — E5 + AITeamVN + Jina; raw; original query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-aiteamvn-jina-raw-original-bm25` — E5 + AITeamVN + Jina; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-aiteamvn-jina-raw-reformulated-dense` — E5 + AITeamVN + Jina; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-aiteamvn-jina-raw-reformulated-bm25` — E5 + AITeamVN + Jina; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-aiteamvn-jina-extraction-original-dense` — E5 + AITeamVN + Jina; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-aiteamvn-jina-extraction-original-bm25` — E5 + AITeamVN + Jina; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-aiteamvn-jina-extraction-reformulated-dense` — E5 + AITeamVN + Jina; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-aiteamvn-jina-extraction-reformulated-bm25` — E5 + AITeamVN + Jina; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-aiteamvn-jina-anchors-original-dense` — E5 + AITeamVN + Jina; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-aiteamvn-jina-anchors-original-bm25` — E5 + AITeamVN + Jina; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-aiteamvn-jina-anchors-reformulated-dense` — E5 + AITeamVN + Jina; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-aiteamvn-jina-anchors-reformulated-bm25` — E5 + AITeamVN + Jina; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-aiteamvn-jina-raw-extraction-original-dense` — E5 + AITeamVN + Jina; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-aiteamvn-jina-raw-extraction-original-bm25` — E5 + AITeamVN + Jina; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-aiteamvn-jina-raw-extraction-reformulated-dense` — E5 + AITeamVN + Jina; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-aiteamvn-jina-raw-extraction-reformulated-bm25` — E5 + AITeamVN + Jina; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-aiteamvn-jina-raw-anchors-original-dense` — E5 + AITeamVN + Jina; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-aiteamvn-jina-raw-anchors-original-bm25` — E5 + AITeamVN + Jina; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-aiteamvn-jina-raw-anchors-reformulated-dense` — E5 + AITeamVN + Jina; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-aiteamvn-jina-raw-anchors-reformulated-bm25` — E5 + AITeamVN + Jina; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-aiteamvn-jina-extraction-anchors-original-dense` — E5 + AITeamVN + Jina; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-aiteamvn-jina-extraction-anchors-original-bm25` — E5 + AITeamVN + Jina; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-aiteamvn-jina-extraction-anchors-reformulated-dense` — E5 + AITeamVN + Jina; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-aiteamvn-jina-extraction-anchors-reformulated-bm25` — E5 + AITeamVN + Jina; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-aiteamvn-jina-raw-extraction-anchors-original-dense` — E5 + AITeamVN + Jina; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-aiteamvn-jina-raw-extraction-anchors-original-bm25` — E5 + AITeamVN + Jina; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-aiteamvn-jina-raw-extraction-anchors-reformulated-dense` — E5 + AITeamVN + Jina; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-aiteamvn-jina-raw-extraction-anchors-reformulated-bm25` — E5 + AITeamVN + Jina; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### OpenAI + AITeamVN + Jina

- [ ] `ViNewsQA/p3-openai-aiteamvn-jina-raw-original-dense` — OpenAI + AITeamVN + Jina; raw; original query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-openai-aiteamvn-jina-raw-original-bm25` — OpenAI + AITeamVN + Jina; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-openai-aiteamvn-jina-raw-reformulated-dense` — OpenAI + AITeamVN + Jina; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-openai-aiteamvn-jina-raw-reformulated-bm25` — OpenAI + AITeamVN + Jina; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-openai-aiteamvn-jina-extraction-original-dense` — OpenAI + AITeamVN + Jina; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-openai-aiteamvn-jina-extraction-original-bm25` — OpenAI + AITeamVN + Jina; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-openai-aiteamvn-jina-extraction-reformulated-dense` — OpenAI + AITeamVN + Jina; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-openai-aiteamvn-jina-extraction-reformulated-bm25` — OpenAI + AITeamVN + Jina; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-openai-aiteamvn-jina-anchors-original-dense` — OpenAI + AITeamVN + Jina; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-openai-aiteamvn-jina-anchors-original-bm25` — OpenAI + AITeamVN + Jina; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-openai-aiteamvn-jina-anchors-reformulated-dense` — OpenAI + AITeamVN + Jina; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-openai-aiteamvn-jina-anchors-reformulated-bm25` — OpenAI + AITeamVN + Jina; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-openai-aiteamvn-jina-raw-extraction-original-dense` — OpenAI + AITeamVN + Jina; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-openai-aiteamvn-jina-raw-extraction-original-bm25` — OpenAI + AITeamVN + Jina; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-openai-aiteamvn-jina-raw-extraction-reformulated-dense` — OpenAI + AITeamVN + Jina; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-openai-aiteamvn-jina-raw-extraction-reformulated-bm25` — OpenAI + AITeamVN + Jina; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-openai-aiteamvn-jina-raw-anchors-original-dense` — OpenAI + AITeamVN + Jina; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-openai-aiteamvn-jina-raw-anchors-original-bm25` — OpenAI + AITeamVN + Jina; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-openai-aiteamvn-jina-raw-anchors-reformulated-dense` — OpenAI + AITeamVN + Jina; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-openai-aiteamvn-jina-raw-anchors-reformulated-bm25` — OpenAI + AITeamVN + Jina; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-openai-aiteamvn-jina-extraction-anchors-original-dense` — OpenAI + AITeamVN + Jina; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-openai-aiteamvn-jina-extraction-anchors-original-bm25` — OpenAI + AITeamVN + Jina; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-openai-aiteamvn-jina-extraction-anchors-reformulated-dense` — OpenAI + AITeamVN + Jina; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-openai-aiteamvn-jina-extraction-anchors-reformulated-bm25` — OpenAI + AITeamVN + Jina; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-openai-aiteamvn-jina-raw-extraction-anchors-original-dense` — OpenAI + AITeamVN + Jina; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-openai-aiteamvn-jina-raw-extraction-anchors-original-bm25` — OpenAI + AITeamVN + Jina; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-openai-aiteamvn-jina-raw-extraction-anchors-reformulated-dense` — OpenAI + AITeamVN + Jina; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-openai-aiteamvn-jina-raw-extraction-anchors-reformulated-bm25` — OpenAI + AITeamVN + Jina; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### E5 + OpenAI + AITeamVN + Jina

- [ ] `ViNewsQA/p3-e5-openai-aiteamvn-jina-raw-original-dense` — E5 + OpenAI + AITeamVN + Jina; raw; original query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-openai-aiteamvn-jina-raw-original-bm25` — E5 + OpenAI + AITeamVN + Jina; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-openai-aiteamvn-jina-raw-reformulated-dense` — E5 + OpenAI + AITeamVN + Jina; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-openai-aiteamvn-jina-raw-reformulated-bm25` — E5 + OpenAI + AITeamVN + Jina; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-openai-aiteamvn-jina-extraction-original-dense` — E5 + OpenAI + AITeamVN + Jina; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-openai-aiteamvn-jina-extraction-original-bm25` — E5 + OpenAI + AITeamVN + Jina; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-openai-aiteamvn-jina-extraction-reformulated-dense` — E5 + OpenAI + AITeamVN + Jina; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-openai-aiteamvn-jina-extraction-reformulated-bm25` — E5 + OpenAI + AITeamVN + Jina; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-openai-aiteamvn-jina-anchors-original-dense` — E5 + OpenAI + AITeamVN + Jina; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-openai-aiteamvn-jina-anchors-original-bm25` — E5 + OpenAI + AITeamVN + Jina; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-openai-aiteamvn-jina-anchors-reformulated-dense` — E5 + OpenAI + AITeamVN + Jina; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-openai-aiteamvn-jina-anchors-reformulated-bm25` — E5 + OpenAI + AITeamVN + Jina; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-openai-aiteamvn-jina-raw-extraction-original-dense` — E5 + OpenAI + AITeamVN + Jina; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-openai-aiteamvn-jina-raw-extraction-original-bm25` — E5 + OpenAI + AITeamVN + Jina; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-openai-aiteamvn-jina-raw-extraction-reformulated-dense` — E5 + OpenAI + AITeamVN + Jina; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-openai-aiteamvn-jina-raw-extraction-reformulated-bm25` — E5 + OpenAI + AITeamVN + Jina; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-openai-aiteamvn-jina-raw-anchors-original-dense` — E5 + OpenAI + AITeamVN + Jina; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-openai-aiteamvn-jina-raw-anchors-original-bm25` — E5 + OpenAI + AITeamVN + Jina; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-openai-aiteamvn-jina-raw-anchors-reformulated-dense` — E5 + OpenAI + AITeamVN + Jina; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-openai-aiteamvn-jina-raw-anchors-reformulated-bm25` — E5 + OpenAI + AITeamVN + Jina; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-openai-aiteamvn-jina-extraction-anchors-original-dense` — E5 + OpenAI + AITeamVN + Jina; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-openai-aiteamvn-jina-extraction-anchors-original-bm25` — E5 + OpenAI + AITeamVN + Jina; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-openai-aiteamvn-jina-extraction-anchors-reformulated-dense` — E5 + OpenAI + AITeamVN + Jina; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-openai-aiteamvn-jina-extraction-anchors-reformulated-bm25` — E5 + OpenAI + AITeamVN + Jina; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-openai-aiteamvn-jina-raw-extraction-anchors-original-dense` — E5 + OpenAI + AITeamVN + Jina; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-openai-aiteamvn-jina-raw-extraction-anchors-original-bm25` — E5 + OpenAI + AITeamVN + Jina; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-openai-aiteamvn-jina-raw-extraction-anchors-reformulated-dense` — E5 + OpenAI + AITeamVN + Jina; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViNewsQA/p3-e5-openai-aiteamvn-jina-raw-extraction-anchors-reformulated-bm25` — E5 + OpenAI + AITeamVN + Jina; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.

#### ViMedAQA — 372 experiments

##### E5

- [ ] `ViMedAQA/p3-e5-raw-extraction-original-dense` — E5; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-raw-extraction-original-bm25` — E5; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-raw-extraction-reformulated-dense` — E5; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-raw-extraction-reformulated-bm25` — E5; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-raw-anchors-original-dense` — E5; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-raw-anchors-original-bm25` — E5; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-raw-anchors-reformulated-dense` — E5; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-raw-anchors-reformulated-bm25` — E5; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-extraction-anchors-original-dense` — E5; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-extraction-anchors-original-bm25` — E5; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-extraction-anchors-reformulated-dense` — E5; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-extraction-anchors-reformulated-bm25` — E5; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-raw-extraction-anchors-original-dense` — E5; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-raw-extraction-anchors-original-bm25` — E5; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-raw-extraction-anchors-reformulated-dense` — E5; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-raw-extraction-anchors-reformulated-bm25` — E5; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### OpenAI

- [ ] `ViMedAQA/p3-openai-raw-extraction-original-dense` — OpenAI; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-openai-raw-extraction-original-bm25` — OpenAI; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-openai-raw-extraction-reformulated-dense` — OpenAI; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-openai-raw-extraction-reformulated-bm25` — OpenAI; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-openai-raw-anchors-original-dense` — OpenAI; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-openai-raw-anchors-original-bm25` — OpenAI; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-openai-raw-anchors-reformulated-dense` — OpenAI; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-openai-raw-anchors-reformulated-bm25` — OpenAI; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-openai-extraction-anchors-original-dense` — OpenAI; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-openai-extraction-anchors-original-bm25` — OpenAI; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-openai-extraction-anchors-reformulated-dense` — OpenAI; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-openai-extraction-anchors-reformulated-bm25` — OpenAI; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-openai-raw-extraction-anchors-original-dense` — OpenAI; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-openai-raw-extraction-anchors-original-bm25` — OpenAI; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-openai-raw-extraction-anchors-reformulated-dense` — OpenAI; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-openai-raw-extraction-anchors-reformulated-bm25` — OpenAI; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### AITeamVN

- [ ] `ViMedAQA/p3-aiteamvn-raw-extraction-original-dense` — AITeamVN; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-aiteamvn-raw-extraction-original-bm25` — AITeamVN; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-aiteamvn-raw-extraction-reformulated-dense` — AITeamVN; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-aiteamvn-raw-extraction-reformulated-bm25` — AITeamVN; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-aiteamvn-raw-anchors-original-dense` — AITeamVN; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-aiteamvn-raw-anchors-original-bm25` — AITeamVN; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-aiteamvn-raw-anchors-reformulated-dense` — AITeamVN; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-aiteamvn-raw-anchors-reformulated-bm25` — AITeamVN; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-aiteamvn-extraction-anchors-original-dense` — AITeamVN; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-aiteamvn-extraction-anchors-original-bm25` — AITeamVN; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-aiteamvn-extraction-anchors-reformulated-dense` — AITeamVN; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-aiteamvn-extraction-anchors-reformulated-bm25` — AITeamVN; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-aiteamvn-raw-extraction-anchors-original-dense` — AITeamVN; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-aiteamvn-raw-extraction-anchors-original-bm25` — AITeamVN; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-aiteamvn-raw-extraction-anchors-reformulated-dense` — AITeamVN; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-aiteamvn-raw-extraction-anchors-reformulated-bm25` — AITeamVN; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### Jina

- [ ] `ViMedAQA/p3-jina-raw-extraction-original-dense` — Jina; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-jina-raw-extraction-original-bm25` — Jina; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-jina-raw-extraction-reformulated-dense` — Jina; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-jina-raw-extraction-reformulated-bm25` — Jina; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-jina-raw-anchors-original-dense` — Jina; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-jina-raw-anchors-original-bm25` — Jina; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-jina-raw-anchors-reformulated-dense` — Jina; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-jina-raw-anchors-reformulated-bm25` — Jina; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-jina-extraction-anchors-original-dense` — Jina; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-jina-extraction-anchors-original-bm25` — Jina; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-jina-extraction-anchors-reformulated-dense` — Jina; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-jina-extraction-anchors-reformulated-bm25` — Jina; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-jina-raw-extraction-anchors-original-dense` — Jina; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-jina-raw-extraction-anchors-original-bm25` — Jina; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-jina-raw-extraction-anchors-reformulated-dense` — Jina; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-jina-raw-extraction-anchors-reformulated-bm25` — Jina; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### E5 + OpenAI

- [ ] `ViMedAQA/p3-e5-openai-raw-original-dense` — E5 + OpenAI; raw; original query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-openai-raw-original-bm25` — E5 + OpenAI; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-openai-raw-reformulated-dense` — E5 + OpenAI; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-openai-raw-reformulated-bm25` — E5 + OpenAI; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-openai-extraction-original-dense` — E5 + OpenAI; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-openai-extraction-original-bm25` — E5 + OpenAI; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-openai-extraction-reformulated-dense` — E5 + OpenAI; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-openai-extraction-reformulated-bm25` — E5 + OpenAI; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-openai-anchors-original-dense` — E5 + OpenAI; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-openai-anchors-original-bm25` — E5 + OpenAI; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-openai-anchors-reformulated-dense` — E5 + OpenAI; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-openai-anchors-reformulated-bm25` — E5 + OpenAI; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-openai-raw-extraction-original-dense` — E5 + OpenAI; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-openai-raw-extraction-original-bm25` — E5 + OpenAI; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-openai-raw-extraction-reformulated-dense` — E5 + OpenAI; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-openai-raw-extraction-reformulated-bm25` — E5 + OpenAI; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-openai-raw-anchors-original-dense` — E5 + OpenAI; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-openai-raw-anchors-original-bm25` — E5 + OpenAI; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-openai-raw-anchors-reformulated-dense` — E5 + OpenAI; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-openai-raw-anchors-reformulated-bm25` — E5 + OpenAI; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-openai-extraction-anchors-original-dense` — E5 + OpenAI; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-openai-extraction-anchors-original-bm25` — E5 + OpenAI; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-openai-extraction-anchors-reformulated-dense` — E5 + OpenAI; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-openai-extraction-anchors-reformulated-bm25` — E5 + OpenAI; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-openai-raw-extraction-anchors-original-dense` — E5 + OpenAI; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-openai-raw-extraction-anchors-original-bm25` — E5 + OpenAI; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-openai-raw-extraction-anchors-reformulated-dense` — E5 + OpenAI; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-openai-raw-extraction-anchors-reformulated-bm25` — E5 + OpenAI; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### E5 + AITeamVN

- [ ] `ViMedAQA/p3-e5-aiteamvn-raw-original-dense` — E5 + AITeamVN; raw; original query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-aiteamvn-raw-original-bm25` — E5 + AITeamVN; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-aiteamvn-raw-reformulated-dense` — E5 + AITeamVN; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-aiteamvn-raw-reformulated-bm25` — E5 + AITeamVN; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-aiteamvn-extraction-original-dense` — E5 + AITeamVN; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-aiteamvn-extraction-original-bm25` — E5 + AITeamVN; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-aiteamvn-extraction-reformulated-dense` — E5 + AITeamVN; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-aiteamvn-extraction-reformulated-bm25` — E5 + AITeamVN; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-aiteamvn-anchors-original-dense` — E5 + AITeamVN; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-aiteamvn-anchors-original-bm25` — E5 + AITeamVN; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-aiteamvn-anchors-reformulated-dense` — E5 + AITeamVN; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-aiteamvn-anchors-reformulated-bm25` — E5 + AITeamVN; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-aiteamvn-raw-extraction-original-dense` — E5 + AITeamVN; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-aiteamvn-raw-extraction-original-bm25` — E5 + AITeamVN; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-aiteamvn-raw-extraction-reformulated-dense` — E5 + AITeamVN; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-aiteamvn-raw-extraction-reformulated-bm25` — E5 + AITeamVN; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-aiteamvn-raw-anchors-original-dense` — E5 + AITeamVN; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-aiteamvn-raw-anchors-original-bm25` — E5 + AITeamVN; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-aiteamvn-raw-anchors-reformulated-dense` — E5 + AITeamVN; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-aiteamvn-raw-anchors-reformulated-bm25` — E5 + AITeamVN; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-aiteamvn-extraction-anchors-original-dense` — E5 + AITeamVN; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-aiteamvn-extraction-anchors-original-bm25` — E5 + AITeamVN; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-aiteamvn-extraction-anchors-reformulated-dense` — E5 + AITeamVN; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-aiteamvn-extraction-anchors-reformulated-bm25` — E5 + AITeamVN; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-aiteamvn-raw-extraction-anchors-original-dense` — E5 + AITeamVN; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-aiteamvn-raw-extraction-anchors-original-bm25` — E5 + AITeamVN; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-aiteamvn-raw-extraction-anchors-reformulated-dense` — E5 + AITeamVN; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-aiteamvn-raw-extraction-anchors-reformulated-bm25` — E5 + AITeamVN; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### E5 + Jina

- [ ] `ViMedAQA/p3-e5-jina-raw-original-dense` — E5 + Jina; raw; original query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-jina-raw-original-bm25` — E5 + Jina; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-jina-raw-reformulated-dense` — E5 + Jina; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-jina-raw-reformulated-bm25` — E5 + Jina; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-jina-extraction-original-dense` — E5 + Jina; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-jina-extraction-original-bm25` — E5 + Jina; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-jina-extraction-reformulated-dense` — E5 + Jina; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-jina-extraction-reformulated-bm25` — E5 + Jina; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-jina-anchors-original-dense` — E5 + Jina; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-jina-anchors-original-bm25` — E5 + Jina; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-jina-anchors-reformulated-dense` — E5 + Jina; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-jina-anchors-reformulated-bm25` — E5 + Jina; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-jina-raw-extraction-original-dense` — E5 + Jina; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-jina-raw-extraction-original-bm25` — E5 + Jina; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-jina-raw-extraction-reformulated-dense` — E5 + Jina; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-jina-raw-extraction-reformulated-bm25` — E5 + Jina; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-jina-raw-anchors-original-dense` — E5 + Jina; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-jina-raw-anchors-original-bm25` — E5 + Jina; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-jina-raw-anchors-reformulated-dense` — E5 + Jina; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-jina-raw-anchors-reformulated-bm25` — E5 + Jina; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-jina-extraction-anchors-original-dense` — E5 + Jina; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-jina-extraction-anchors-original-bm25` — E5 + Jina; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-jina-extraction-anchors-reformulated-dense` — E5 + Jina; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-jina-extraction-anchors-reformulated-bm25` — E5 + Jina; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-jina-raw-extraction-anchors-original-dense` — E5 + Jina; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-jina-raw-extraction-anchors-original-bm25` — E5 + Jina; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-jina-raw-extraction-anchors-reformulated-dense` — E5 + Jina; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-jina-raw-extraction-anchors-reformulated-bm25` — E5 + Jina; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### OpenAI + AITeamVN

- [ ] `ViMedAQA/p3-openai-aiteamvn-raw-original-dense` — OpenAI + AITeamVN; raw; original query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-openai-aiteamvn-raw-original-bm25` — OpenAI + AITeamVN; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-openai-aiteamvn-raw-reformulated-dense` — OpenAI + AITeamVN; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-openai-aiteamvn-raw-reformulated-bm25` — OpenAI + AITeamVN; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-openai-aiteamvn-extraction-original-dense` — OpenAI + AITeamVN; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-openai-aiteamvn-extraction-original-bm25` — OpenAI + AITeamVN; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-openai-aiteamvn-extraction-reformulated-dense` — OpenAI + AITeamVN; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-openai-aiteamvn-extraction-reformulated-bm25` — OpenAI + AITeamVN; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-openai-aiteamvn-anchors-original-dense` — OpenAI + AITeamVN; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-openai-aiteamvn-anchors-original-bm25` — OpenAI + AITeamVN; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-openai-aiteamvn-anchors-reformulated-dense` — OpenAI + AITeamVN; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-openai-aiteamvn-anchors-reformulated-bm25` — OpenAI + AITeamVN; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-openai-aiteamvn-raw-extraction-original-dense` — OpenAI + AITeamVN; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-openai-aiteamvn-raw-extraction-original-bm25` — OpenAI + AITeamVN; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-openai-aiteamvn-raw-extraction-reformulated-dense` — OpenAI + AITeamVN; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-openai-aiteamvn-raw-extraction-reformulated-bm25` — OpenAI + AITeamVN; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-openai-aiteamvn-raw-anchors-original-dense` — OpenAI + AITeamVN; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-openai-aiteamvn-raw-anchors-original-bm25` — OpenAI + AITeamVN; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-openai-aiteamvn-raw-anchors-reformulated-dense` — OpenAI + AITeamVN; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-openai-aiteamvn-raw-anchors-reformulated-bm25` — OpenAI + AITeamVN; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-openai-aiteamvn-extraction-anchors-original-dense` — OpenAI + AITeamVN; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-openai-aiteamvn-extraction-anchors-original-bm25` — OpenAI + AITeamVN; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-openai-aiteamvn-extraction-anchors-reformulated-dense` — OpenAI + AITeamVN; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-openai-aiteamvn-extraction-anchors-reformulated-bm25` — OpenAI + AITeamVN; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-openai-aiteamvn-raw-extraction-anchors-original-dense` — OpenAI + AITeamVN; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-openai-aiteamvn-raw-extraction-anchors-original-bm25` — OpenAI + AITeamVN; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-openai-aiteamvn-raw-extraction-anchors-reformulated-dense` — OpenAI + AITeamVN; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-openai-aiteamvn-raw-extraction-anchors-reformulated-bm25` — OpenAI + AITeamVN; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### OpenAI + Jina

- [ ] `ViMedAQA/p3-openai-jina-raw-original-dense` — OpenAI + Jina; raw; original query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-openai-jina-raw-original-bm25` — OpenAI + Jina; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-openai-jina-raw-reformulated-dense` — OpenAI + Jina; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-openai-jina-raw-reformulated-bm25` — OpenAI + Jina; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-openai-jina-extraction-original-dense` — OpenAI + Jina; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-openai-jina-extraction-original-bm25` — OpenAI + Jina; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-openai-jina-extraction-reformulated-dense` — OpenAI + Jina; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-openai-jina-extraction-reformulated-bm25` — OpenAI + Jina; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-openai-jina-anchors-original-dense` — OpenAI + Jina; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-openai-jina-anchors-original-bm25` — OpenAI + Jina; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-openai-jina-anchors-reformulated-dense` — OpenAI + Jina; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-openai-jina-anchors-reformulated-bm25` — OpenAI + Jina; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-openai-jina-raw-extraction-original-dense` — OpenAI + Jina; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-openai-jina-raw-extraction-original-bm25` — OpenAI + Jina; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-openai-jina-raw-extraction-reformulated-dense` — OpenAI + Jina; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-openai-jina-raw-extraction-reformulated-bm25` — OpenAI + Jina; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-openai-jina-raw-anchors-original-dense` — OpenAI + Jina; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-openai-jina-raw-anchors-original-bm25` — OpenAI + Jina; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-openai-jina-raw-anchors-reformulated-dense` — OpenAI + Jina; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-openai-jina-raw-anchors-reformulated-bm25` — OpenAI + Jina; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-openai-jina-extraction-anchors-original-dense` — OpenAI + Jina; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-openai-jina-extraction-anchors-original-bm25` — OpenAI + Jina; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-openai-jina-extraction-anchors-reformulated-dense` — OpenAI + Jina; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-openai-jina-extraction-anchors-reformulated-bm25` — OpenAI + Jina; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-openai-jina-raw-extraction-anchors-original-dense` — OpenAI + Jina; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-openai-jina-raw-extraction-anchors-original-bm25` — OpenAI + Jina; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-openai-jina-raw-extraction-anchors-reformulated-dense` — OpenAI + Jina; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-openai-jina-raw-extraction-anchors-reformulated-bm25` — OpenAI + Jina; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### AITeamVN + Jina

- [ ] `ViMedAQA/p3-aiteamvn-jina-raw-original-dense` — AITeamVN + Jina; raw; original query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-aiteamvn-jina-raw-original-bm25` — AITeamVN + Jina; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-aiteamvn-jina-raw-reformulated-dense` — AITeamVN + Jina; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-aiteamvn-jina-raw-reformulated-bm25` — AITeamVN + Jina; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-aiteamvn-jina-extraction-original-dense` — AITeamVN + Jina; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-aiteamvn-jina-extraction-original-bm25` — AITeamVN + Jina; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-aiteamvn-jina-extraction-reformulated-dense` — AITeamVN + Jina; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-aiteamvn-jina-extraction-reformulated-bm25` — AITeamVN + Jina; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-aiteamvn-jina-anchors-original-dense` — AITeamVN + Jina; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-aiteamvn-jina-anchors-original-bm25` — AITeamVN + Jina; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-aiteamvn-jina-anchors-reformulated-dense` — AITeamVN + Jina; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-aiteamvn-jina-anchors-reformulated-bm25` — AITeamVN + Jina; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-aiteamvn-jina-raw-extraction-original-dense` — AITeamVN + Jina; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-aiteamvn-jina-raw-extraction-original-bm25` — AITeamVN + Jina; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-aiteamvn-jina-raw-extraction-reformulated-dense` — AITeamVN + Jina; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-aiteamvn-jina-raw-extraction-reformulated-bm25` — AITeamVN + Jina; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-aiteamvn-jina-raw-anchors-original-dense` — AITeamVN + Jina; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-aiteamvn-jina-raw-anchors-original-bm25` — AITeamVN + Jina; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-aiteamvn-jina-raw-anchors-reformulated-dense` — AITeamVN + Jina; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-aiteamvn-jina-raw-anchors-reformulated-bm25` — AITeamVN + Jina; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-aiteamvn-jina-extraction-anchors-original-dense` — AITeamVN + Jina; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-aiteamvn-jina-extraction-anchors-original-bm25` — AITeamVN + Jina; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-aiteamvn-jina-extraction-anchors-reformulated-dense` — AITeamVN + Jina; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-aiteamvn-jina-extraction-anchors-reformulated-bm25` — AITeamVN + Jina; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-aiteamvn-jina-raw-extraction-anchors-original-dense` — AITeamVN + Jina; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-aiteamvn-jina-raw-extraction-anchors-original-bm25` — AITeamVN + Jina; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-aiteamvn-jina-raw-extraction-anchors-reformulated-dense` — AITeamVN + Jina; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-aiteamvn-jina-raw-extraction-anchors-reformulated-bm25` — AITeamVN + Jina; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### E5 + OpenAI + AITeamVN

- [ ] `ViMedAQA/p3-e5-openai-aiteamvn-raw-original-dense` — E5 + OpenAI + AITeamVN; raw; original query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-openai-aiteamvn-raw-original-bm25` — E5 + OpenAI + AITeamVN; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-openai-aiteamvn-raw-reformulated-dense` — E5 + OpenAI + AITeamVN; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-openai-aiteamvn-raw-reformulated-bm25` — E5 + OpenAI + AITeamVN; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-openai-aiteamvn-extraction-original-dense` — E5 + OpenAI + AITeamVN; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-openai-aiteamvn-extraction-original-bm25` — E5 + OpenAI + AITeamVN; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-openai-aiteamvn-extraction-reformulated-dense` — E5 + OpenAI + AITeamVN; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-openai-aiteamvn-extraction-reformulated-bm25` — E5 + OpenAI + AITeamVN; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-openai-aiteamvn-anchors-original-dense` — E5 + OpenAI + AITeamVN; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-openai-aiteamvn-anchors-original-bm25` — E5 + OpenAI + AITeamVN; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-openai-aiteamvn-anchors-reformulated-dense` — E5 + OpenAI + AITeamVN; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-openai-aiteamvn-anchors-reformulated-bm25` — E5 + OpenAI + AITeamVN; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-openai-aiteamvn-raw-extraction-original-dense` — E5 + OpenAI + AITeamVN; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-openai-aiteamvn-raw-extraction-original-bm25` — E5 + OpenAI + AITeamVN; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-openai-aiteamvn-raw-extraction-reformulated-dense` — E5 + OpenAI + AITeamVN; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-openai-aiteamvn-raw-extraction-reformulated-bm25` — E5 + OpenAI + AITeamVN; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-openai-aiteamvn-raw-anchors-original-dense` — E5 + OpenAI + AITeamVN; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-openai-aiteamvn-raw-anchors-original-bm25` — E5 + OpenAI + AITeamVN; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-openai-aiteamvn-raw-anchors-reformulated-dense` — E5 + OpenAI + AITeamVN; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-openai-aiteamvn-raw-anchors-reformulated-bm25` — E5 + OpenAI + AITeamVN; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-openai-aiteamvn-extraction-anchors-original-dense` — E5 + OpenAI + AITeamVN; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-openai-aiteamvn-extraction-anchors-original-bm25` — E5 + OpenAI + AITeamVN; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-openai-aiteamvn-extraction-anchors-reformulated-dense` — E5 + OpenAI + AITeamVN; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-openai-aiteamvn-extraction-anchors-reformulated-bm25` — E5 + OpenAI + AITeamVN; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-openai-aiteamvn-raw-extraction-anchors-original-dense` — E5 + OpenAI + AITeamVN; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-openai-aiteamvn-raw-extraction-anchors-original-bm25` — E5 + OpenAI + AITeamVN; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-openai-aiteamvn-raw-extraction-anchors-reformulated-dense` — E5 + OpenAI + AITeamVN; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-openai-aiteamvn-raw-extraction-anchors-reformulated-bm25` — E5 + OpenAI + AITeamVN; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### E5 + OpenAI + Jina

- [ ] `ViMedAQA/p3-e5-openai-jina-raw-original-dense` — E5 + OpenAI + Jina; raw; original query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-openai-jina-raw-original-bm25` — E5 + OpenAI + Jina; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-openai-jina-raw-reformulated-dense` — E5 + OpenAI + Jina; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-openai-jina-raw-reformulated-bm25` — E5 + OpenAI + Jina; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-openai-jina-extraction-original-dense` — E5 + OpenAI + Jina; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-openai-jina-extraction-original-bm25` — E5 + OpenAI + Jina; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-openai-jina-extraction-reformulated-dense` — E5 + OpenAI + Jina; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-openai-jina-extraction-reformulated-bm25` — E5 + OpenAI + Jina; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-openai-jina-anchors-original-dense` — E5 + OpenAI + Jina; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-openai-jina-anchors-original-bm25` — E5 + OpenAI + Jina; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-openai-jina-anchors-reformulated-dense` — E5 + OpenAI + Jina; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-openai-jina-anchors-reformulated-bm25` — E5 + OpenAI + Jina; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-openai-jina-raw-extraction-original-dense` — E5 + OpenAI + Jina; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-openai-jina-raw-extraction-original-bm25` — E5 + OpenAI + Jina; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-openai-jina-raw-extraction-reformulated-dense` — E5 + OpenAI + Jina; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-openai-jina-raw-extraction-reformulated-bm25` — E5 + OpenAI + Jina; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-openai-jina-raw-anchors-original-dense` — E5 + OpenAI + Jina; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-openai-jina-raw-anchors-original-bm25` — E5 + OpenAI + Jina; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-openai-jina-raw-anchors-reformulated-dense` — E5 + OpenAI + Jina; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-openai-jina-raw-anchors-reformulated-bm25` — E5 + OpenAI + Jina; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-openai-jina-extraction-anchors-original-dense` — E5 + OpenAI + Jina; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-openai-jina-extraction-anchors-original-bm25` — E5 + OpenAI + Jina; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-openai-jina-extraction-anchors-reformulated-dense` — E5 + OpenAI + Jina; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-openai-jina-extraction-anchors-reformulated-bm25` — E5 + OpenAI + Jina; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-openai-jina-raw-extraction-anchors-original-dense` — E5 + OpenAI + Jina; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-openai-jina-raw-extraction-anchors-original-bm25` — E5 + OpenAI + Jina; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-openai-jina-raw-extraction-anchors-reformulated-dense` — E5 + OpenAI + Jina; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-openai-jina-raw-extraction-anchors-reformulated-bm25` — E5 + OpenAI + Jina; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### E5 + AITeamVN + Jina

- [ ] `ViMedAQA/p3-e5-aiteamvn-jina-raw-original-dense` — E5 + AITeamVN + Jina; raw; original query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-aiteamvn-jina-raw-original-bm25` — E5 + AITeamVN + Jina; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-aiteamvn-jina-raw-reformulated-dense` — E5 + AITeamVN + Jina; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-aiteamvn-jina-raw-reformulated-bm25` — E5 + AITeamVN + Jina; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-aiteamvn-jina-extraction-original-dense` — E5 + AITeamVN + Jina; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-aiteamvn-jina-extraction-original-bm25` — E5 + AITeamVN + Jina; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-aiteamvn-jina-extraction-reformulated-dense` — E5 + AITeamVN + Jina; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-aiteamvn-jina-extraction-reformulated-bm25` — E5 + AITeamVN + Jina; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-aiteamvn-jina-anchors-original-dense` — E5 + AITeamVN + Jina; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-aiteamvn-jina-anchors-original-bm25` — E5 + AITeamVN + Jina; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-aiteamvn-jina-anchors-reformulated-dense` — E5 + AITeamVN + Jina; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-aiteamvn-jina-anchors-reformulated-bm25` — E5 + AITeamVN + Jina; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-aiteamvn-jina-raw-extraction-original-dense` — E5 + AITeamVN + Jina; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-aiteamvn-jina-raw-extraction-original-bm25` — E5 + AITeamVN + Jina; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-aiteamvn-jina-raw-extraction-reformulated-dense` — E5 + AITeamVN + Jina; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-aiteamvn-jina-raw-extraction-reformulated-bm25` — E5 + AITeamVN + Jina; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-aiteamvn-jina-raw-anchors-original-dense` — E5 + AITeamVN + Jina; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-aiteamvn-jina-raw-anchors-original-bm25` — E5 + AITeamVN + Jina; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-aiteamvn-jina-raw-anchors-reformulated-dense` — E5 + AITeamVN + Jina; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-aiteamvn-jina-raw-anchors-reformulated-bm25` — E5 + AITeamVN + Jina; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-aiteamvn-jina-extraction-anchors-original-dense` — E5 + AITeamVN + Jina; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-aiteamvn-jina-extraction-anchors-original-bm25` — E5 + AITeamVN + Jina; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-aiteamvn-jina-extraction-anchors-reformulated-dense` — E5 + AITeamVN + Jina; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-aiteamvn-jina-extraction-anchors-reformulated-bm25` — E5 + AITeamVN + Jina; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-aiteamvn-jina-raw-extraction-anchors-original-dense` — E5 + AITeamVN + Jina; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-aiteamvn-jina-raw-extraction-anchors-original-bm25` — E5 + AITeamVN + Jina; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-aiteamvn-jina-raw-extraction-anchors-reformulated-dense` — E5 + AITeamVN + Jina; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-aiteamvn-jina-raw-extraction-anchors-reformulated-bm25` — E5 + AITeamVN + Jina; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### OpenAI + AITeamVN + Jina

- [ ] `ViMedAQA/p3-openai-aiteamvn-jina-raw-original-dense` — OpenAI + AITeamVN + Jina; raw; original query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-openai-aiteamvn-jina-raw-original-bm25` — OpenAI + AITeamVN + Jina; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-openai-aiteamvn-jina-raw-reformulated-dense` — OpenAI + AITeamVN + Jina; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-openai-aiteamvn-jina-raw-reformulated-bm25` — OpenAI + AITeamVN + Jina; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-openai-aiteamvn-jina-extraction-original-dense` — OpenAI + AITeamVN + Jina; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-openai-aiteamvn-jina-extraction-original-bm25` — OpenAI + AITeamVN + Jina; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-openai-aiteamvn-jina-extraction-reformulated-dense` — OpenAI + AITeamVN + Jina; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-openai-aiteamvn-jina-extraction-reformulated-bm25` — OpenAI + AITeamVN + Jina; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-openai-aiteamvn-jina-anchors-original-dense` — OpenAI + AITeamVN + Jina; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-openai-aiteamvn-jina-anchors-original-bm25` — OpenAI + AITeamVN + Jina; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-openai-aiteamvn-jina-anchors-reformulated-dense` — OpenAI + AITeamVN + Jina; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-openai-aiteamvn-jina-anchors-reformulated-bm25` — OpenAI + AITeamVN + Jina; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-openai-aiteamvn-jina-raw-extraction-original-dense` — OpenAI + AITeamVN + Jina; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-openai-aiteamvn-jina-raw-extraction-original-bm25` — OpenAI + AITeamVN + Jina; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-openai-aiteamvn-jina-raw-extraction-reformulated-dense` — OpenAI + AITeamVN + Jina; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-openai-aiteamvn-jina-raw-extraction-reformulated-bm25` — OpenAI + AITeamVN + Jina; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-openai-aiteamvn-jina-raw-anchors-original-dense` — OpenAI + AITeamVN + Jina; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-openai-aiteamvn-jina-raw-anchors-original-bm25` — OpenAI + AITeamVN + Jina; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-openai-aiteamvn-jina-raw-anchors-reformulated-dense` — OpenAI + AITeamVN + Jina; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-openai-aiteamvn-jina-raw-anchors-reformulated-bm25` — OpenAI + AITeamVN + Jina; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-openai-aiteamvn-jina-extraction-anchors-original-dense` — OpenAI + AITeamVN + Jina; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-openai-aiteamvn-jina-extraction-anchors-original-bm25` — OpenAI + AITeamVN + Jina; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-openai-aiteamvn-jina-extraction-anchors-reformulated-dense` — OpenAI + AITeamVN + Jina; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-openai-aiteamvn-jina-extraction-anchors-reformulated-bm25` — OpenAI + AITeamVN + Jina; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-openai-aiteamvn-jina-raw-extraction-anchors-original-dense` — OpenAI + AITeamVN + Jina; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-openai-aiteamvn-jina-raw-extraction-anchors-original-bm25` — OpenAI + AITeamVN + Jina; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-openai-aiteamvn-jina-raw-extraction-anchors-reformulated-dense` — OpenAI + AITeamVN + Jina; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-openai-aiteamvn-jina-raw-extraction-anchors-reformulated-bm25` — OpenAI + AITeamVN + Jina; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### E5 + OpenAI + AITeamVN + Jina

- [ ] `ViMedAQA/p3-e5-openai-aiteamvn-jina-raw-original-dense` — E5 + OpenAI + AITeamVN + Jina; raw; original query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-openai-aiteamvn-jina-raw-original-bm25` — E5 + OpenAI + AITeamVN + Jina; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-openai-aiteamvn-jina-raw-reformulated-dense` — E5 + OpenAI + AITeamVN + Jina; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-openai-aiteamvn-jina-raw-reformulated-bm25` — E5 + OpenAI + AITeamVN + Jina; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-openai-aiteamvn-jina-extraction-original-dense` — E5 + OpenAI + AITeamVN + Jina; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-openai-aiteamvn-jina-extraction-original-bm25` — E5 + OpenAI + AITeamVN + Jina; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-openai-aiteamvn-jina-extraction-reformulated-dense` — E5 + OpenAI + AITeamVN + Jina; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-openai-aiteamvn-jina-extraction-reformulated-bm25` — E5 + OpenAI + AITeamVN + Jina; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-openai-aiteamvn-jina-anchors-original-dense` — E5 + OpenAI + AITeamVN + Jina; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-openai-aiteamvn-jina-anchors-original-bm25` — E5 + OpenAI + AITeamVN + Jina; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-openai-aiteamvn-jina-anchors-reformulated-dense` — E5 + OpenAI + AITeamVN + Jina; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-openai-aiteamvn-jina-anchors-reformulated-bm25` — E5 + OpenAI + AITeamVN + Jina; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-openai-aiteamvn-jina-raw-extraction-original-dense` — E5 + OpenAI + AITeamVN + Jina; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-openai-aiteamvn-jina-raw-extraction-original-bm25` — E5 + OpenAI + AITeamVN + Jina; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-openai-aiteamvn-jina-raw-extraction-reformulated-dense` — E5 + OpenAI + AITeamVN + Jina; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-openai-aiteamvn-jina-raw-extraction-reformulated-bm25` — E5 + OpenAI + AITeamVN + Jina; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-openai-aiteamvn-jina-raw-anchors-original-dense` — E5 + OpenAI + AITeamVN + Jina; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-openai-aiteamvn-jina-raw-anchors-original-bm25` — E5 + OpenAI + AITeamVN + Jina; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-openai-aiteamvn-jina-raw-anchors-reformulated-dense` — E5 + OpenAI + AITeamVN + Jina; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-openai-aiteamvn-jina-raw-anchors-reformulated-bm25` — E5 + OpenAI + AITeamVN + Jina; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-openai-aiteamvn-jina-extraction-anchors-original-dense` — E5 + OpenAI + AITeamVN + Jina; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-openai-aiteamvn-jina-extraction-anchors-original-bm25` — E5 + OpenAI + AITeamVN + Jina; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-openai-aiteamvn-jina-extraction-anchors-reformulated-dense` — E5 + OpenAI + AITeamVN + Jina; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-openai-aiteamvn-jina-extraction-anchors-reformulated-bm25` — E5 + OpenAI + AITeamVN + Jina; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-openai-aiteamvn-jina-raw-extraction-anchors-original-dense` — E5 + OpenAI + AITeamVN + Jina; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-openai-aiteamvn-jina-raw-extraction-anchors-original-bm25` — E5 + OpenAI + AITeamVN + Jina; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-openai-aiteamvn-jina-raw-extraction-anchors-reformulated-dense` — E5 + OpenAI + AITeamVN + Jina; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `ViMedAQA/p3-e5-openai-aiteamvn-jina-raw-extraction-anchors-reformulated-bm25` — E5 + OpenAI + AITeamVN + Jina; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.

#### UIT-ViQuAD — 372 experiments

##### E5

- [ ] `UIT-ViQuAD/p3-e5-raw-extraction-original-dense` — E5; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-raw-extraction-original-bm25` — E5; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-raw-extraction-reformulated-dense` — E5; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-raw-extraction-reformulated-bm25` — E5; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-raw-anchors-original-dense` — E5; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-raw-anchors-original-bm25` — E5; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-raw-anchors-reformulated-dense` — E5; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-raw-anchors-reformulated-bm25` — E5; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-extraction-anchors-original-dense` — E5; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-extraction-anchors-original-bm25` — E5; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-extraction-anchors-reformulated-dense` — E5; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-extraction-anchors-reformulated-bm25` — E5; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-raw-extraction-anchors-original-dense` — E5; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-raw-extraction-anchors-original-bm25` — E5; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-raw-extraction-anchors-reformulated-dense` — E5; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-raw-extraction-anchors-reformulated-bm25` — E5; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### OpenAI

- [ ] `UIT-ViQuAD/p3-openai-raw-extraction-original-dense` — OpenAI; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-openai-raw-extraction-original-bm25` — OpenAI; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-openai-raw-extraction-reformulated-dense` — OpenAI; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-openai-raw-extraction-reformulated-bm25` — OpenAI; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-openai-raw-anchors-original-dense` — OpenAI; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-openai-raw-anchors-original-bm25` — OpenAI; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-openai-raw-anchors-reformulated-dense` — OpenAI; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-openai-raw-anchors-reformulated-bm25` — OpenAI; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-openai-extraction-anchors-original-dense` — OpenAI; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-openai-extraction-anchors-original-bm25` — OpenAI; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-openai-extraction-anchors-reformulated-dense` — OpenAI; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-openai-extraction-anchors-reformulated-bm25` — OpenAI; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-openai-raw-extraction-anchors-original-dense` — OpenAI; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-openai-raw-extraction-anchors-original-bm25` — OpenAI; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-openai-raw-extraction-anchors-reformulated-dense` — OpenAI; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-openai-raw-extraction-anchors-reformulated-bm25` — OpenAI; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### AITeamVN

- [ ] `UIT-ViQuAD/p3-aiteamvn-raw-extraction-original-dense` — AITeamVN; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-aiteamvn-raw-extraction-original-bm25` — AITeamVN; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-aiteamvn-raw-extraction-reformulated-dense` — AITeamVN; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-aiteamvn-raw-extraction-reformulated-bm25` — AITeamVN; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-aiteamvn-raw-anchors-original-dense` — AITeamVN; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-aiteamvn-raw-anchors-original-bm25` — AITeamVN; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-aiteamvn-raw-anchors-reformulated-dense` — AITeamVN; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-aiteamvn-raw-anchors-reformulated-bm25` — AITeamVN; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-aiteamvn-extraction-anchors-original-dense` — AITeamVN; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-aiteamvn-extraction-anchors-original-bm25` — AITeamVN; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-aiteamvn-extraction-anchors-reformulated-dense` — AITeamVN; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-aiteamvn-extraction-anchors-reformulated-bm25` — AITeamVN; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-aiteamvn-raw-extraction-anchors-original-dense` — AITeamVN; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-aiteamvn-raw-extraction-anchors-original-bm25` — AITeamVN; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-aiteamvn-raw-extraction-anchors-reformulated-dense` — AITeamVN; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-aiteamvn-raw-extraction-anchors-reformulated-bm25` — AITeamVN; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### Jina

- [ ] `UIT-ViQuAD/p3-jina-raw-extraction-original-dense` — Jina; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-jina-raw-extraction-original-bm25` — Jina; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-jina-raw-extraction-reformulated-dense` — Jina; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-jina-raw-extraction-reformulated-bm25` — Jina; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-jina-raw-anchors-original-dense` — Jina; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-jina-raw-anchors-original-bm25` — Jina; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-jina-raw-anchors-reformulated-dense` — Jina; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-jina-raw-anchors-reformulated-bm25` — Jina; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-jina-extraction-anchors-original-dense` — Jina; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-jina-extraction-anchors-original-bm25` — Jina; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-jina-extraction-anchors-reformulated-dense` — Jina; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-jina-extraction-anchors-reformulated-bm25` — Jina; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-jina-raw-extraction-anchors-original-dense` — Jina; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-jina-raw-extraction-anchors-original-bm25` — Jina; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-jina-raw-extraction-anchors-reformulated-dense` — Jina; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-jina-raw-extraction-anchors-reformulated-bm25` — Jina; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### E5 + OpenAI

- [ ] `UIT-ViQuAD/p3-e5-openai-raw-original-dense` — E5 + OpenAI; raw; original query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-openai-raw-original-bm25` — E5 + OpenAI; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-openai-raw-reformulated-dense` — E5 + OpenAI; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-openai-raw-reformulated-bm25` — E5 + OpenAI; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-openai-extraction-original-dense` — E5 + OpenAI; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-openai-extraction-original-bm25` — E5 + OpenAI; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-openai-extraction-reformulated-dense` — E5 + OpenAI; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-openai-extraction-reformulated-bm25` — E5 + OpenAI; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-openai-anchors-original-dense` — E5 + OpenAI; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-openai-anchors-original-bm25` — E5 + OpenAI; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-openai-anchors-reformulated-dense` — E5 + OpenAI; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-openai-anchors-reformulated-bm25` — E5 + OpenAI; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-openai-raw-extraction-original-dense` — E5 + OpenAI; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-openai-raw-extraction-original-bm25` — E5 + OpenAI; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-openai-raw-extraction-reformulated-dense` — E5 + OpenAI; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-openai-raw-extraction-reformulated-bm25` — E5 + OpenAI; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-openai-raw-anchors-original-dense` — E5 + OpenAI; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-openai-raw-anchors-original-bm25` — E5 + OpenAI; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-openai-raw-anchors-reformulated-dense` — E5 + OpenAI; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-openai-raw-anchors-reformulated-bm25` — E5 + OpenAI; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-openai-extraction-anchors-original-dense` — E5 + OpenAI; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-openai-extraction-anchors-original-bm25` — E5 + OpenAI; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-openai-extraction-anchors-reformulated-dense` — E5 + OpenAI; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-openai-extraction-anchors-reformulated-bm25` — E5 + OpenAI; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-openai-raw-extraction-anchors-original-dense` — E5 + OpenAI; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-openai-raw-extraction-anchors-original-bm25` — E5 + OpenAI; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-openai-raw-extraction-anchors-reformulated-dense` — E5 + OpenAI; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-openai-raw-extraction-anchors-reformulated-bm25` — E5 + OpenAI; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### E5 + AITeamVN

- [ ] `UIT-ViQuAD/p3-e5-aiteamvn-raw-original-dense` — E5 + AITeamVN; raw; original query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-aiteamvn-raw-original-bm25` — E5 + AITeamVN; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-aiteamvn-raw-reformulated-dense` — E5 + AITeamVN; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-aiteamvn-raw-reformulated-bm25` — E5 + AITeamVN; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-aiteamvn-extraction-original-dense` — E5 + AITeamVN; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-aiteamvn-extraction-original-bm25` — E5 + AITeamVN; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-aiteamvn-extraction-reformulated-dense` — E5 + AITeamVN; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-aiteamvn-extraction-reformulated-bm25` — E5 + AITeamVN; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-aiteamvn-anchors-original-dense` — E5 + AITeamVN; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-aiteamvn-anchors-original-bm25` — E5 + AITeamVN; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-aiteamvn-anchors-reformulated-dense` — E5 + AITeamVN; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-aiteamvn-anchors-reformulated-bm25` — E5 + AITeamVN; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-aiteamvn-raw-extraction-original-dense` — E5 + AITeamVN; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-aiteamvn-raw-extraction-original-bm25` — E5 + AITeamVN; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-aiteamvn-raw-extraction-reformulated-dense` — E5 + AITeamVN; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-aiteamvn-raw-extraction-reformulated-bm25` — E5 + AITeamVN; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-aiteamvn-raw-anchors-original-dense` — E5 + AITeamVN; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-aiteamvn-raw-anchors-original-bm25` — E5 + AITeamVN; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-aiteamvn-raw-anchors-reformulated-dense` — E5 + AITeamVN; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-aiteamvn-raw-anchors-reformulated-bm25` — E5 + AITeamVN; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-aiteamvn-extraction-anchors-original-dense` — E5 + AITeamVN; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-aiteamvn-extraction-anchors-original-bm25` — E5 + AITeamVN; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-aiteamvn-extraction-anchors-reformulated-dense` — E5 + AITeamVN; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-aiteamvn-extraction-anchors-reformulated-bm25` — E5 + AITeamVN; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-aiteamvn-raw-extraction-anchors-original-dense` — E5 + AITeamVN; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-aiteamvn-raw-extraction-anchors-original-bm25` — E5 + AITeamVN; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-aiteamvn-raw-extraction-anchors-reformulated-dense` — E5 + AITeamVN; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-aiteamvn-raw-extraction-anchors-reformulated-bm25` — E5 + AITeamVN; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### E5 + Jina

- [ ] `UIT-ViQuAD/p3-e5-jina-raw-original-dense` — E5 + Jina; raw; original query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-jina-raw-original-bm25` — E5 + Jina; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-jina-raw-reformulated-dense` — E5 + Jina; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-jina-raw-reformulated-bm25` — E5 + Jina; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-jina-extraction-original-dense` — E5 + Jina; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-jina-extraction-original-bm25` — E5 + Jina; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-jina-extraction-reformulated-dense` — E5 + Jina; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-jina-extraction-reformulated-bm25` — E5 + Jina; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-jina-anchors-original-dense` — E5 + Jina; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-jina-anchors-original-bm25` — E5 + Jina; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-jina-anchors-reformulated-dense` — E5 + Jina; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-jina-anchors-reformulated-bm25` — E5 + Jina; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-jina-raw-extraction-original-dense` — E5 + Jina; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-jina-raw-extraction-original-bm25` — E5 + Jina; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-jina-raw-extraction-reformulated-dense` — E5 + Jina; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-jina-raw-extraction-reformulated-bm25` — E5 + Jina; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-jina-raw-anchors-original-dense` — E5 + Jina; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-jina-raw-anchors-original-bm25` — E5 + Jina; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-jina-raw-anchors-reformulated-dense` — E5 + Jina; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-jina-raw-anchors-reformulated-bm25` — E5 + Jina; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-jina-extraction-anchors-original-dense` — E5 + Jina; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-jina-extraction-anchors-original-bm25` — E5 + Jina; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-jina-extraction-anchors-reformulated-dense` — E5 + Jina; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-jina-extraction-anchors-reformulated-bm25` — E5 + Jina; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-jina-raw-extraction-anchors-original-dense` — E5 + Jina; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-jina-raw-extraction-anchors-original-bm25` — E5 + Jina; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-jina-raw-extraction-anchors-reformulated-dense` — E5 + Jina; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-jina-raw-extraction-anchors-reformulated-bm25` — E5 + Jina; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### OpenAI + AITeamVN

- [ ] `UIT-ViQuAD/p3-openai-aiteamvn-raw-original-dense` — OpenAI + AITeamVN; raw; original query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-openai-aiteamvn-raw-original-bm25` — OpenAI + AITeamVN; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-openai-aiteamvn-raw-reformulated-dense` — OpenAI + AITeamVN; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-openai-aiteamvn-raw-reformulated-bm25` — OpenAI + AITeamVN; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-openai-aiteamvn-extraction-original-dense` — OpenAI + AITeamVN; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-openai-aiteamvn-extraction-original-bm25` — OpenAI + AITeamVN; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-openai-aiteamvn-extraction-reformulated-dense` — OpenAI + AITeamVN; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-openai-aiteamvn-extraction-reformulated-bm25` — OpenAI + AITeamVN; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-openai-aiteamvn-anchors-original-dense` — OpenAI + AITeamVN; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-openai-aiteamvn-anchors-original-bm25` — OpenAI + AITeamVN; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-openai-aiteamvn-anchors-reformulated-dense` — OpenAI + AITeamVN; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-openai-aiteamvn-anchors-reformulated-bm25` — OpenAI + AITeamVN; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-openai-aiteamvn-raw-extraction-original-dense` — OpenAI + AITeamVN; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-openai-aiteamvn-raw-extraction-original-bm25` — OpenAI + AITeamVN; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-openai-aiteamvn-raw-extraction-reformulated-dense` — OpenAI + AITeamVN; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-openai-aiteamvn-raw-extraction-reformulated-bm25` — OpenAI + AITeamVN; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-openai-aiteamvn-raw-anchors-original-dense` — OpenAI + AITeamVN; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-openai-aiteamvn-raw-anchors-original-bm25` — OpenAI + AITeamVN; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-openai-aiteamvn-raw-anchors-reformulated-dense` — OpenAI + AITeamVN; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-openai-aiteamvn-raw-anchors-reformulated-bm25` — OpenAI + AITeamVN; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-openai-aiteamvn-extraction-anchors-original-dense` — OpenAI + AITeamVN; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-openai-aiteamvn-extraction-anchors-original-bm25` — OpenAI + AITeamVN; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-openai-aiteamvn-extraction-anchors-reformulated-dense` — OpenAI + AITeamVN; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-openai-aiteamvn-extraction-anchors-reformulated-bm25` — OpenAI + AITeamVN; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-openai-aiteamvn-raw-extraction-anchors-original-dense` — OpenAI + AITeamVN; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-openai-aiteamvn-raw-extraction-anchors-original-bm25` — OpenAI + AITeamVN; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-openai-aiteamvn-raw-extraction-anchors-reformulated-dense` — OpenAI + AITeamVN; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-openai-aiteamvn-raw-extraction-anchors-reformulated-bm25` — OpenAI + AITeamVN; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### OpenAI + Jina

- [ ] `UIT-ViQuAD/p3-openai-jina-raw-original-dense` — OpenAI + Jina; raw; original query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-openai-jina-raw-original-bm25` — OpenAI + Jina; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-openai-jina-raw-reformulated-dense` — OpenAI + Jina; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-openai-jina-raw-reformulated-bm25` — OpenAI + Jina; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-openai-jina-extraction-original-dense` — OpenAI + Jina; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-openai-jina-extraction-original-bm25` — OpenAI + Jina; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-openai-jina-extraction-reformulated-dense` — OpenAI + Jina; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-openai-jina-extraction-reformulated-bm25` — OpenAI + Jina; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-openai-jina-anchors-original-dense` — OpenAI + Jina; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-openai-jina-anchors-original-bm25` — OpenAI + Jina; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-openai-jina-anchors-reformulated-dense` — OpenAI + Jina; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-openai-jina-anchors-reformulated-bm25` — OpenAI + Jina; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-openai-jina-raw-extraction-original-dense` — OpenAI + Jina; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-openai-jina-raw-extraction-original-bm25` — OpenAI + Jina; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-openai-jina-raw-extraction-reformulated-dense` — OpenAI + Jina; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-openai-jina-raw-extraction-reformulated-bm25` — OpenAI + Jina; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-openai-jina-raw-anchors-original-dense` — OpenAI + Jina; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-openai-jina-raw-anchors-original-bm25` — OpenAI + Jina; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-openai-jina-raw-anchors-reformulated-dense` — OpenAI + Jina; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-openai-jina-raw-anchors-reformulated-bm25` — OpenAI + Jina; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-openai-jina-extraction-anchors-original-dense` — OpenAI + Jina; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-openai-jina-extraction-anchors-original-bm25` — OpenAI + Jina; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-openai-jina-extraction-anchors-reformulated-dense` — OpenAI + Jina; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-openai-jina-extraction-anchors-reformulated-bm25` — OpenAI + Jina; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-openai-jina-raw-extraction-anchors-original-dense` — OpenAI + Jina; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-openai-jina-raw-extraction-anchors-original-bm25` — OpenAI + Jina; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-openai-jina-raw-extraction-anchors-reformulated-dense` — OpenAI + Jina; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-openai-jina-raw-extraction-anchors-reformulated-bm25` — OpenAI + Jina; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### AITeamVN + Jina

- [ ] `UIT-ViQuAD/p3-aiteamvn-jina-raw-original-dense` — AITeamVN + Jina; raw; original query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-aiteamvn-jina-raw-original-bm25` — AITeamVN + Jina; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-aiteamvn-jina-raw-reformulated-dense` — AITeamVN + Jina; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-aiteamvn-jina-raw-reformulated-bm25` — AITeamVN + Jina; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-aiteamvn-jina-extraction-original-dense` — AITeamVN + Jina; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-aiteamvn-jina-extraction-original-bm25` — AITeamVN + Jina; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-aiteamvn-jina-extraction-reformulated-dense` — AITeamVN + Jina; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-aiteamvn-jina-extraction-reformulated-bm25` — AITeamVN + Jina; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-aiteamvn-jina-anchors-original-dense` — AITeamVN + Jina; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-aiteamvn-jina-anchors-original-bm25` — AITeamVN + Jina; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-aiteamvn-jina-anchors-reformulated-dense` — AITeamVN + Jina; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-aiteamvn-jina-anchors-reformulated-bm25` — AITeamVN + Jina; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-aiteamvn-jina-raw-extraction-original-dense` — AITeamVN + Jina; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-aiteamvn-jina-raw-extraction-original-bm25` — AITeamVN + Jina; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-aiteamvn-jina-raw-extraction-reformulated-dense` — AITeamVN + Jina; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-aiteamvn-jina-raw-extraction-reformulated-bm25` — AITeamVN + Jina; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-aiteamvn-jina-raw-anchors-original-dense` — AITeamVN + Jina; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-aiteamvn-jina-raw-anchors-original-bm25` — AITeamVN + Jina; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-aiteamvn-jina-raw-anchors-reformulated-dense` — AITeamVN + Jina; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-aiteamvn-jina-raw-anchors-reformulated-bm25` — AITeamVN + Jina; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-aiteamvn-jina-extraction-anchors-original-dense` — AITeamVN + Jina; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-aiteamvn-jina-extraction-anchors-original-bm25` — AITeamVN + Jina; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-aiteamvn-jina-extraction-anchors-reformulated-dense` — AITeamVN + Jina; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-aiteamvn-jina-extraction-anchors-reformulated-bm25` — AITeamVN + Jina; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-aiteamvn-jina-raw-extraction-anchors-original-dense` — AITeamVN + Jina; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-aiteamvn-jina-raw-extraction-anchors-original-bm25` — AITeamVN + Jina; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-aiteamvn-jina-raw-extraction-anchors-reformulated-dense` — AITeamVN + Jina; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-aiteamvn-jina-raw-extraction-anchors-reformulated-bm25` — AITeamVN + Jina; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### E5 + OpenAI + AITeamVN

- [ ] `UIT-ViQuAD/p3-e5-openai-aiteamvn-raw-original-dense` — E5 + OpenAI + AITeamVN; raw; original query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-openai-aiteamvn-raw-original-bm25` — E5 + OpenAI + AITeamVN; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-openai-aiteamvn-raw-reformulated-dense` — E5 + OpenAI + AITeamVN; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-openai-aiteamvn-raw-reformulated-bm25` — E5 + OpenAI + AITeamVN; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-openai-aiteamvn-extraction-original-dense` — E5 + OpenAI + AITeamVN; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-openai-aiteamvn-extraction-original-bm25` — E5 + OpenAI + AITeamVN; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-openai-aiteamvn-extraction-reformulated-dense` — E5 + OpenAI + AITeamVN; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-openai-aiteamvn-extraction-reformulated-bm25` — E5 + OpenAI + AITeamVN; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-openai-aiteamvn-anchors-original-dense` — E5 + OpenAI + AITeamVN; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-openai-aiteamvn-anchors-original-bm25` — E5 + OpenAI + AITeamVN; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-openai-aiteamvn-anchors-reformulated-dense` — E5 + OpenAI + AITeamVN; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-openai-aiteamvn-anchors-reformulated-bm25` — E5 + OpenAI + AITeamVN; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-openai-aiteamvn-raw-extraction-original-dense` — E5 + OpenAI + AITeamVN; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-openai-aiteamvn-raw-extraction-original-bm25` — E5 + OpenAI + AITeamVN; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-openai-aiteamvn-raw-extraction-reformulated-dense` — E5 + OpenAI + AITeamVN; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-openai-aiteamvn-raw-extraction-reformulated-bm25` — E5 + OpenAI + AITeamVN; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-openai-aiteamvn-raw-anchors-original-dense` — E5 + OpenAI + AITeamVN; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-openai-aiteamvn-raw-anchors-original-bm25` — E5 + OpenAI + AITeamVN; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-openai-aiteamvn-raw-anchors-reformulated-dense` — E5 + OpenAI + AITeamVN; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-openai-aiteamvn-raw-anchors-reformulated-bm25` — E5 + OpenAI + AITeamVN; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-openai-aiteamvn-extraction-anchors-original-dense` — E5 + OpenAI + AITeamVN; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-openai-aiteamvn-extraction-anchors-original-bm25` — E5 + OpenAI + AITeamVN; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-openai-aiteamvn-extraction-anchors-reformulated-dense` — E5 + OpenAI + AITeamVN; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-openai-aiteamvn-extraction-anchors-reformulated-bm25` — E5 + OpenAI + AITeamVN; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-openai-aiteamvn-raw-extraction-anchors-original-dense` — E5 + OpenAI + AITeamVN; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-openai-aiteamvn-raw-extraction-anchors-original-bm25` — E5 + OpenAI + AITeamVN; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-openai-aiteamvn-raw-extraction-anchors-reformulated-dense` — E5 + OpenAI + AITeamVN; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-openai-aiteamvn-raw-extraction-anchors-reformulated-bm25` — E5 + OpenAI + AITeamVN; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### E5 + OpenAI + Jina

- [ ] `UIT-ViQuAD/p3-e5-openai-jina-raw-original-dense` — E5 + OpenAI + Jina; raw; original query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-openai-jina-raw-original-bm25` — E5 + OpenAI + Jina; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-openai-jina-raw-reformulated-dense` — E5 + OpenAI + Jina; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-openai-jina-raw-reformulated-bm25` — E5 + OpenAI + Jina; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-openai-jina-extraction-original-dense` — E5 + OpenAI + Jina; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-openai-jina-extraction-original-bm25` — E5 + OpenAI + Jina; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-openai-jina-extraction-reformulated-dense` — E5 + OpenAI + Jina; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-openai-jina-extraction-reformulated-bm25` — E5 + OpenAI + Jina; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-openai-jina-anchors-original-dense` — E5 + OpenAI + Jina; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-openai-jina-anchors-original-bm25` — E5 + OpenAI + Jina; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-openai-jina-anchors-reformulated-dense` — E5 + OpenAI + Jina; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-openai-jina-anchors-reformulated-bm25` — E5 + OpenAI + Jina; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-openai-jina-raw-extraction-original-dense` — E5 + OpenAI + Jina; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-openai-jina-raw-extraction-original-bm25` — E5 + OpenAI + Jina; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-openai-jina-raw-extraction-reformulated-dense` — E5 + OpenAI + Jina; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-openai-jina-raw-extraction-reformulated-bm25` — E5 + OpenAI + Jina; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-openai-jina-raw-anchors-original-dense` — E5 + OpenAI + Jina; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-openai-jina-raw-anchors-original-bm25` — E5 + OpenAI + Jina; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-openai-jina-raw-anchors-reformulated-dense` — E5 + OpenAI + Jina; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-openai-jina-raw-anchors-reformulated-bm25` — E5 + OpenAI + Jina; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-openai-jina-extraction-anchors-original-dense` — E5 + OpenAI + Jina; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-openai-jina-extraction-anchors-original-bm25` — E5 + OpenAI + Jina; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-openai-jina-extraction-anchors-reformulated-dense` — E5 + OpenAI + Jina; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-openai-jina-extraction-anchors-reformulated-bm25` — E5 + OpenAI + Jina; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-openai-jina-raw-extraction-anchors-original-dense` — E5 + OpenAI + Jina; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-openai-jina-raw-extraction-anchors-original-bm25` — E5 + OpenAI + Jina; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-openai-jina-raw-extraction-anchors-reformulated-dense` — E5 + OpenAI + Jina; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-openai-jina-raw-extraction-anchors-reformulated-bm25` — E5 + OpenAI + Jina; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### E5 + AITeamVN + Jina

- [ ] `UIT-ViQuAD/p3-e5-aiteamvn-jina-raw-original-dense` — E5 + AITeamVN + Jina; raw; original query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-aiteamvn-jina-raw-original-bm25` — E5 + AITeamVN + Jina; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-aiteamvn-jina-raw-reformulated-dense` — E5 + AITeamVN + Jina; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-aiteamvn-jina-raw-reformulated-bm25` — E5 + AITeamVN + Jina; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-aiteamvn-jina-extraction-original-dense` — E5 + AITeamVN + Jina; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-aiteamvn-jina-extraction-original-bm25` — E5 + AITeamVN + Jina; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-aiteamvn-jina-extraction-reformulated-dense` — E5 + AITeamVN + Jina; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-aiteamvn-jina-extraction-reformulated-bm25` — E5 + AITeamVN + Jina; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-aiteamvn-jina-anchors-original-dense` — E5 + AITeamVN + Jina; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-aiteamvn-jina-anchors-original-bm25` — E5 + AITeamVN + Jina; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-aiteamvn-jina-anchors-reformulated-dense` — E5 + AITeamVN + Jina; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-aiteamvn-jina-anchors-reformulated-bm25` — E5 + AITeamVN + Jina; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-aiteamvn-jina-raw-extraction-original-dense` — E5 + AITeamVN + Jina; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-aiteamvn-jina-raw-extraction-original-bm25` — E5 + AITeamVN + Jina; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-aiteamvn-jina-raw-extraction-reformulated-dense` — E5 + AITeamVN + Jina; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-aiteamvn-jina-raw-extraction-reformulated-bm25` — E5 + AITeamVN + Jina; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-aiteamvn-jina-raw-anchors-original-dense` — E5 + AITeamVN + Jina; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-aiteamvn-jina-raw-anchors-original-bm25` — E5 + AITeamVN + Jina; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-aiteamvn-jina-raw-anchors-reformulated-dense` — E5 + AITeamVN + Jina; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-aiteamvn-jina-raw-anchors-reformulated-bm25` — E5 + AITeamVN + Jina; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-aiteamvn-jina-extraction-anchors-original-dense` — E5 + AITeamVN + Jina; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-aiteamvn-jina-extraction-anchors-original-bm25` — E5 + AITeamVN + Jina; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-aiteamvn-jina-extraction-anchors-reformulated-dense` — E5 + AITeamVN + Jina; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-aiteamvn-jina-extraction-anchors-reformulated-bm25` — E5 + AITeamVN + Jina; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-aiteamvn-jina-raw-extraction-anchors-original-dense` — E5 + AITeamVN + Jina; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-aiteamvn-jina-raw-extraction-anchors-original-bm25` — E5 + AITeamVN + Jina; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-aiteamvn-jina-raw-extraction-anchors-reformulated-dense` — E5 + AITeamVN + Jina; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-aiteamvn-jina-raw-extraction-anchors-reformulated-bm25` — E5 + AITeamVN + Jina; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### OpenAI + AITeamVN + Jina

- [ ] `UIT-ViQuAD/p3-openai-aiteamvn-jina-raw-original-dense` — OpenAI + AITeamVN + Jina; raw; original query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-openai-aiteamvn-jina-raw-original-bm25` — OpenAI + AITeamVN + Jina; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-openai-aiteamvn-jina-raw-reformulated-dense` — OpenAI + AITeamVN + Jina; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-openai-aiteamvn-jina-raw-reformulated-bm25` — OpenAI + AITeamVN + Jina; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-openai-aiteamvn-jina-extraction-original-dense` — OpenAI + AITeamVN + Jina; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-openai-aiteamvn-jina-extraction-original-bm25` — OpenAI + AITeamVN + Jina; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-openai-aiteamvn-jina-extraction-reformulated-dense` — OpenAI + AITeamVN + Jina; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-openai-aiteamvn-jina-extraction-reformulated-bm25` — OpenAI + AITeamVN + Jina; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-openai-aiteamvn-jina-anchors-original-dense` — OpenAI + AITeamVN + Jina; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-openai-aiteamvn-jina-anchors-original-bm25` — OpenAI + AITeamVN + Jina; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-openai-aiteamvn-jina-anchors-reformulated-dense` — OpenAI + AITeamVN + Jina; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-openai-aiteamvn-jina-anchors-reformulated-bm25` — OpenAI + AITeamVN + Jina; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-openai-aiteamvn-jina-raw-extraction-original-dense` — OpenAI + AITeamVN + Jina; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-openai-aiteamvn-jina-raw-extraction-original-bm25` — OpenAI + AITeamVN + Jina; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-openai-aiteamvn-jina-raw-extraction-reformulated-dense` — OpenAI + AITeamVN + Jina; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-openai-aiteamvn-jina-raw-extraction-reformulated-bm25` — OpenAI + AITeamVN + Jina; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-openai-aiteamvn-jina-raw-anchors-original-dense` — OpenAI + AITeamVN + Jina; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-openai-aiteamvn-jina-raw-anchors-original-bm25` — OpenAI + AITeamVN + Jina; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-openai-aiteamvn-jina-raw-anchors-reformulated-dense` — OpenAI + AITeamVN + Jina; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-openai-aiteamvn-jina-raw-anchors-reformulated-bm25` — OpenAI + AITeamVN + Jina; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-openai-aiteamvn-jina-extraction-anchors-original-dense` — OpenAI + AITeamVN + Jina; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-openai-aiteamvn-jina-extraction-anchors-original-bm25` — OpenAI + AITeamVN + Jina; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-openai-aiteamvn-jina-extraction-anchors-reformulated-dense` — OpenAI + AITeamVN + Jina; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-openai-aiteamvn-jina-extraction-anchors-reformulated-bm25` — OpenAI + AITeamVN + Jina; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-openai-aiteamvn-jina-raw-extraction-anchors-original-dense` — OpenAI + AITeamVN + Jina; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-openai-aiteamvn-jina-raw-extraction-anchors-original-bm25` — OpenAI + AITeamVN + Jina; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-openai-aiteamvn-jina-raw-extraction-anchors-reformulated-dense` — OpenAI + AITeamVN + Jina; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-openai-aiteamvn-jina-raw-extraction-anchors-reformulated-bm25` — OpenAI + AITeamVN + Jina; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
##### E5 + OpenAI + AITeamVN + Jina

- [ ] `UIT-ViQuAD/p3-e5-openai-aiteamvn-jina-raw-original-dense` — E5 + OpenAI + AITeamVN + Jina; raw; original query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-openai-aiteamvn-jina-raw-original-bm25` — E5 + OpenAI + AITeamVN + Jina; raw; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-openai-aiteamvn-jina-raw-reformulated-dense` — E5 + OpenAI + AITeamVN + Jina; raw; reformulated query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-openai-aiteamvn-jina-raw-reformulated-bm25` — E5 + OpenAI + AITeamVN + Jina; raw; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-openai-aiteamvn-jina-extraction-original-dense` — E5 + OpenAI + AITeamVN + Jina; extraction; original query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-openai-aiteamvn-jina-extraction-original-bm25` — E5 + OpenAI + AITeamVN + Jina; extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-openai-aiteamvn-jina-extraction-reformulated-dense` — E5 + OpenAI + AITeamVN + Jina; extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-openai-aiteamvn-jina-extraction-reformulated-bm25` — E5 + OpenAI + AITeamVN + Jina; extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-openai-aiteamvn-jina-anchors-original-dense` — E5 + OpenAI + AITeamVN + Jina; anchors; original query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-openai-aiteamvn-jina-anchors-original-bm25` — E5 + OpenAI + AITeamVN + Jina; anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-openai-aiteamvn-jina-anchors-reformulated-dense` — E5 + OpenAI + AITeamVN + Jina; anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-openai-aiteamvn-jina-anchors-reformulated-bm25` — E5 + OpenAI + AITeamVN + Jina; anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-openai-aiteamvn-jina-raw-extraction-original-dense` — E5 + OpenAI + AITeamVN + Jina; raw + extraction; original query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-openai-aiteamvn-jina-raw-extraction-original-bm25` — E5 + OpenAI + AITeamVN + Jina; raw + extraction; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-openai-aiteamvn-jina-raw-extraction-reformulated-dense` — E5 + OpenAI + AITeamVN + Jina; raw + extraction; reformulated query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-openai-aiteamvn-jina-raw-extraction-reformulated-bm25` — E5 + OpenAI + AITeamVN + Jina; raw + extraction; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-openai-aiteamvn-jina-raw-anchors-original-dense` — E5 + OpenAI + AITeamVN + Jina; raw + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-openai-aiteamvn-jina-raw-anchors-original-bm25` — E5 + OpenAI + AITeamVN + Jina; raw + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-openai-aiteamvn-jina-raw-anchors-reformulated-dense` — E5 + OpenAI + AITeamVN + Jina; raw + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-openai-aiteamvn-jina-raw-anchors-reformulated-bm25` — E5 + OpenAI + AITeamVN + Jina; raw + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-openai-aiteamvn-jina-extraction-anchors-original-dense` — E5 + OpenAI + AITeamVN + Jina; extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-openai-aiteamvn-jina-extraction-anchors-original-bm25` — E5 + OpenAI + AITeamVN + Jina; extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-openai-aiteamvn-jina-extraction-anchors-reformulated-dense` — E5 + OpenAI + AITeamVN + Jina; extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-openai-aiteamvn-jina-extraction-anchors-reformulated-bm25` — E5 + OpenAI + AITeamVN + Jina; extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-openai-aiteamvn-jina-raw-extraction-anchors-original-dense` — E5 + OpenAI + AITeamVN + Jina; raw + extraction + anchors; original query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-openai-aiteamvn-jina-raw-extraction-anchors-original-bm25` — E5 + OpenAI + AITeamVN + Jina; raw + extraction + anchors; original query; BM25 / alpha. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-openai-aiteamvn-jina-raw-extraction-anchors-reformulated-dense` — E5 + OpenAI + AITeamVN + Jina; raw + extraction + anchors; reformulated query; Dense only. Evidence: _pending_.
- [ ] `UIT-ViQuAD/p3-e5-openai-aiteamvn-jina-raw-extraction-anchors-reformulated-bm25` — E5 + OpenAI + AITeamVN + Jina; raw + extraction + anchors; reformulated query; BM25 / alpha. Evidence: _pending_.

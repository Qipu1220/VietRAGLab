# Canonical system goal and evaluation pipeline

This is the single source of truth for what VietRAGLab is trying to build and
what an experiment must contain. `AGENTS.md` makes this protocol mandatory for
automated agents.

## 1. System objective

VietRAGLab evaluates a Vietnamese retrieval solution that improves both sides
of retrieval:

- transform long/raw corpus documents into grounded **information extractions**
  and grounded **anchor questions**;
- reformulate each input query once into a shared Vietnamese retrieval query;
- retrieve over multiple independent embedding spaces;
- fuse dense evidence with BM25 lexical evidence;
- rerank the saved candidate set;
- retain provenance from every returned parent document to raw evidence and
  produce reproducible metrics/statistical comparisons.

The primary objective is not “find the best embedding model”. It is to evaluate
complete **solutions** and controlled ablations of their components.

## 1.1 Active dataset scope

The default benchmark is limited to the **10 datasets** in
[dataset-scope.md](dataset-scope.md), effective 05 October 2026:

- **Table 10 — Low-performing:** CSConDa, EduCoQA, VlogQA, ViRe4MRC.
- **Table 11 — High-performing:** ViRHE4QA, ALQAC, ZaloLegalQA, ViNewsQA,
  ViMedAQA, UIT-ViQuAD (local file/profile: `UIT-ViQuAD2`).

“All datasets” means this list; a supported profile or existing artifact does not
expand it. [Archived datasets](archive-datasets.md) are excluded from new runs
and resumes unless explicitly requested. Full corpus/stage requirements below
apply within each selected active dataset. Table membership follows the requested
report grouping and does not assert new scores or completion.

## 2. Two protocols that must not be confused

### A. Full Solution Protocol — primary target

```text
freeze dataset/corpus/qrels
  → grounded corpus transform (extraction + anchors)
  → 4 model × 3 representation indexes (raw + extraction + anchors)
  → one shared query reformulation artifact
  → all-model dense fusion + BM25
  → retrieve top 100 candidates
  → Cohere Pro rerank top 50
  → verify provenance/config/status
  → metrics + paired bootstrap + report
```

Default contract:

| Component | Required default |
|---|---|
| Corpus scope | Complete frozen corpus; sampling only when explicitly requested |
| Corpus representations | `raw`, `extraction` and `anchors` (R+E+A; see primary-method decision below) |
| Dense models | `e5`, `openai`, `aiteamvn`, `jina` |
| Model weights | 0.25 each |
| Representation weights | raw / extraction / anchors 1/3 each per parent |
| Query mode | `reformulated`, one shared artifact |
| Lexical fusion | BM25, dense 0.7 / BM25 0.3 |
| BM25 parameters | `k1=1.5`, `b=0.75` |
| Candidate depth | 100 |
| Reranker | Cohere `rerank-v4.0-pro`, top 50 |
| Significance | paired bootstrap, 10,000 samples, seed 42 |
| Metrics | P@1, R@10/20/50/100, MRR@10, nDCG@10, plus configured cutoffs |

Raw vectors may be added only as an explicit representation or a declared
fallback. A fallback experiment is not strictly identical to an extraction +
anchor-only experiment and must be reported separately.

### B. Legacy Baseline Matrix — ablation/reference only

The historical `make pipeline` path uses the raw corpus with E5, OpenAI and
BM25 and emits seven retrieval baselines:

1. `bm25`
2. `e5-dense`
3. `e5-hybrid`
4. `openai-dense`
5. `openai-hybrid`
6. `multi-dense`
7. `multi-hybrid`

If one reranker backend is selected, only the three hybrid sources are reranked,
so the verified matrix has **10 outputs** (7 retrieval + 3 rerank). With all
three backends it has **16 outputs** (7 + 9). Old 14/28-output descriptions are
obsolete.

This protocol is valuable for raw-corpus baselines and ablations. It does not
perform corpus transformation, does not use all four dense models, and therefore
must never be presented as the Full Solution Protocol.

## 3. Full Solution stage contract

### Stage 0 — freeze and audit data

- Freeze query IDs, native parent document IDs, corpus, qrels, sampling seed,
  dataset/corpus hashes, and full-vs-sample scope.
- For paired QA/corpus datasets, retain the complete corpus even when queries
  are sampled and validate every gold parent ID.
- Transformation must use the prepared dataset so deduplication and IDs cannot
  drift. QA/answers/qrels are not sent to the transformation LLM.

### Stage 1 — transform the corpus

- Run `transform --arm extraction-anchors` with grounded, source-backed output.
- A parent is complete only when its required transformed records validate or
  its failure is explicitly recorded; silent dropping is forbidden.
- Persist source hash, offsets, evidence, prompt/schema/model version, cache and
  checkpoint metadata. See `Corpus_Transformations.md`.

Implementation correction,2026-10-13: punctuation is not a prerequisite for
VlogQA transcripts. The audited sampled producer uses `numeric-parent-coverage-v1`:
each extraction/anchor must support its numbers and units from its own cited
evidence; the complete extraction collection must retain the source's numbers,
units and substantive facts. A partial unit need not repeat unrelated numbers
from a shared paragraph. Complete coverage is checked on each source window
and again on the merged parent, with unchanged semantic entailment/qualifier/
relationship/coverage auditing. Only equivalent number-unit whitespace is
normalized; numeric values, scales, dates and uncertain ASR wording are retained.
Other dataset profiles keep their prior policy. Version the source/run/cache and
VlogQA transformed paths; preserve original corpus/qrels and previous evidence.

User decision, 2026-10-13, for the sampled three-plan campaign:
`model-output-observational-v1` evaluates model outputs as generated. Numeric,
qualifier and coverage issues are recorded as diagnostics; they do not trigger
quality correction, repeated semantic audit or manual editing. Reuse existing
responses with source/cache identities and origin hashes. New usable responses
are accepted immediately; malformed/unusable schema, wrong source IDs or invalid
evidence offsets receive at most two technical corrections after the initial
request. Empty anchor lists are retained as model omissions: declare the exact
missing representation parents, retain the full frozen corpus/qrels, and use
`-inf` for their missing dense evidence, with no raw substitution. This is an
explicit observational retrieval experiment, not certified grounded `FULL`.
Keep its artifacts and reports separate from strict audited transformations.
Offline generation remains GPT; online query rewriting remains Qwen with its
existing shared acceptance policy. Previously successful artifacts can be reused
with their historical provenance; this decision does not relabel past generation
or interventions as a new pristine run.

### Stage 2 — build dense indexes

Build extraction and anchor indexes for all four presets:

```text
e5-extraction       e5-anchors
openai-extraction   openai-anchors
aiteamvn-extraction aiteamvn-anchors
jina-extraction     jina-anchors
```

Each manifest must record the embedding contract, dimension, normalization,
prefix/task, revision, long-input policy, source fingerprint and serialization
version. Fusion occurs by stable parent `doc_id`; vectors are never concatenated.

### Stage 3 — reformulate queries once

`query_mode=reformulated` creates or validates one shared artifact keyed by
dataset/corpus hash, model and prompt hash. The same query text goes to dense,
BM25 and reranker. `FORCE=1` must not refresh it; only an explicit refresh may.

User decision,2026-10-12, for the sampled three-plan Qwen campaign: after a maximum
of three generation attempts (initial plus two corrections), accept the last
usable schema-valid query even if numeric/semantic quality checks still disagree.
Record `ACCEPTED_LAST_CANDIDATE`, warnings, raw attempts and complete time/token
usage. Numeric checks serve correction feedback; unresolved quality warnings do
not block retrieval. Interface/source/hash checks remain required. A candidate
with no usable query text remains a technical failure. Offline corpus grounding
and audit are unchanged. Keep strict and last-candidate policies identifiable in
reports. Acceptance under this policy does not certify semantic correctness.

Previously generated evidence may be derived into the new acceptance contract
only after verifying identical generation/model/prompt/decoding/runtime and
numeric formatting. Preserve the original source contract/hash in each reused
sample. For deferred acceptance, report historical request time plus separately
measured acceptance processing as a composed component estimate. Do not relabel
old strict artifacts or silently rerun valid model requests.

### Stage 4 — retrieve and fuse

The primary run uses all four dense branches with equal weights, combines
raw/extraction/anchor scores at parent level (1/3 each), and fuses with BM25 at
0.7/0.3. Its campaign method id is
`p3-e5-openai-aiteamvn-jina-raw-extraction-anchors-reformulated-bm25`.
Candidate depth is 100. Single-model, subset, dense-only, BM25-only, original
query and alternate representation runs (including E+A without raw) are
ablations, not substitutes.

**Primary-method decision (user, 2026-11-26).** The primary/fixed system changed
from all-model E+A + BM25 (`p3-e5-openai-aiteamvn-jina-extraction-anchors-reformulated-bm25`,
extraction/anchors 0.5/0.5) to all-model R+E+A + BM25. The decision was made
after the q1000 sampled results were known (R+E+A beat E+A on MRR@10 on 9 of 10
active datasets in both query sets; ViNewsQA was lower), so it is a post-hoc
selection and must be disclosed as such. Earlier `FULL`/primary labels and
primary reranks refer to the E+A definition; do not relabel them. Under the new
definition a strict `FULL` requires the R+E+A primary artifact to be reranked.

### Stage 5 — rerank saved candidates

Rerank the primary retrieval artifact with Cohere `rerank-v4.0-pro`, top 50.
Rerank must reference the exact source artifact hash and may not retrieve a new
candidate set. Preserve pre-rerank metrics and produce paired-bootstrap delta.

For an **all-experimental-methods benchmark**, first finish all 31 retrieval
methods: BM25-only, all 15 non-empty dense-model subsets, and the same 15
subsets fused with BM25. Select rerank inputs only after the matrix is complete.
A method is selected when it is best or tied-best on at least one of exactly:

```text
P@1, R@10, MRR@10, nDCG@10, R@20
```

Rerank the union of those winners with the same model and top-k. `R@50`,
`R@100`, and other recorded metrics remain reportable but do not participate in
selection. Persist the metric-wise winners, ties, selected source paths and
source-artifact hashes before paid reranking. The number of reranked variants is
therefore data-dependent. This benchmark policy does not waive the primary
Full Solution requirement above: if all-model dense+BM25 is not selected, it
must be reranked separately before claiming strict `FULL`.

### Stage 6 — verify and report

A strict full run needs:

- successful manifests/status for data, transform, all eight indexes, retrieval
  and rerank;
- retrieval `artifact.json.gz`, `metrics.json`, ranks/timing/usage;
- rerank artifact, metrics, `comparison.json`, timing and rank changes;
- matching dataset/corpus/query/source hashes and declared weights/settings;
- a report that labels strict, fallback, original-query, dense-only and legacy
  runs separately.

Directory names are hints, not evidence. Inspect metadata and files.

## 4. Completion vocabulary

| Label | Exact meaning |
|---|---|
| `FULL` | Every Full Solution stage above is verified |
| `RETRIEVAL_ONLY` | Full retrieval source exists but rerank is missing |
| `ORIGINAL_QUERY` | Query reformulation is missing/by design original |
| `DENSE_ONLY` | BM25 fusion is absent |
| `MODEL_SUBSET` | Fewer than four dense branches |
| `FALLBACK` | Some parents/representations use raw fallback |
| `LEGACY_BASELINE` | Historical raw-corpus seven-method protocol |
| `PARTIAL` | One or more required artifacts/stages are incomplete |
| `BLOCKED` | Safe progress stopped on a stated external/configuration condition |

Never change the requested definition after a failure. Report the actual label
and the next missing stage.

## 5. Experiment status snapshots

Current and historical dataset results are indexed in
`../eval/reports/README.md`.
Snapshots are dated navigation aids, not completion verifiers. Inspect the
underlying artifacts against this protocol before assigning completion labels.

## 6. Reporting rules

- Rank “best” within the same dataset and protocol; do not average incompatible
  qrels or call a cross-protocol score an improvement.
- Keep original and reformulated queries separate.
- Keep raw-corpus, transformed, fallback and strict transformed results separate.
- Report the complete solution name, not only its embedding model.
- Use ranking metrics, not raw reranker scores, to compare rerankers.
- For selected-winner reranking, report the fixed selection metric set, the
  best value and all tied winners for each metric, plus the union actually sent
  to the reranker. Never select from a partial retrieval matrix.
- Do not tune fusion weights on the held-out test set and report that score as an
  independent evaluation.
- A paid smoke or successful transformation contract is not retrieval evidence.

### Retrieval timing with shared reformulation

User clarification, 2026-10-11: reformulate each query once, persist its output
and reuse it across the three-plan matrix. Reuse a measured mean reformulation
duration for the same dataset/protocol when estimating the reformulated methods'
mean retrieval latency; do not repeat paid reformulation for every method.

For serial rewrite followed by retrieval, report separately:

```text
original-query measured mean = mean(query encoding + actual search/fusion/top-k)
reformulated estimated mean = measured post-rewrite mean + shared rewrite mean
```

The post-rewrite timer includes the selected query encoders and actual search,
parent pooling, fusion and top-k. Saved-query-vector search and cached-score
fusion alone do not satisfy that boundary. Models/indexes may be resident.
The composed value is an estimate from measured components, not directly measured
end-to-end latency. Do not infer end-to-end p95/p99 or serving QPS by adding means
or component percentiles. Original-query methods receive no rewrite surcharge.

Store rewrite timing evidence once with its source artifact hash, dataset/query
identity, model/prompt, sample count, request batch size/concurrency, cache state,
timer boundary and retries/failures. Keep API/network/retry time inside the client
request boundary and timing/checkpoint persistence outside it. Reuse the same
evidence reference for every applicable method; do not average across datasets.
Single-query request latency and batch wall time divided by batch query count
are different measurements: label the latter batch-amortized time per query,
never single-query online latency. Historical cached rewrites without timing
keep that component and the composed estimate unknown; do not fabricate timing
or refresh paid rewrites solely to fill it without user authorization.

## 7. Operational entry points

- Full-solution components: `transform`, `transform-index`, `reformulate-dataset`,
  `transform-eval`, and `rerank` CLI stages.
- Dataset adapters currently live in `eval/scripts/run_*` and specialized Make
  targets. Audit their stage coverage before running; several intentionally stop
  before a strict full solution.
- `make pipeline` and `make benchmark-multi` are legacy baseline entry points.

Use `RUNBOOK.md` for preflight, resume and evidence collection. No single generic
Make target currently guarantees the Full Solution Protocol for every dataset;
success of a wrapper is therefore insufficient without the stage checklist.

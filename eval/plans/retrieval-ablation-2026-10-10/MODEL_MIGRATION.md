# GPT role audit before an open-weight migration

Verified: 2026-10-11. Latest user decision: **replace online query reformulation
only with Qwen3-4B-Instruct-2507; keep GPT offline for extraction, anchors and
semantic audit**. Query-only integration is prepared under a new frozen identity;
public model download/synthetic smoke is a detached prerequisite. Corpus/judge
migration recommendations below are future proposals, not the authorized run.

## Authorized query-only execution

| Role | Model in the new branch |
|---|---|
| Corpus extraction + anchors, offline | Existing `gpt-6-luna` |
| Semantic source audit, offline | Existing `gpt-6-luna`, unchanged audit contract |
| Shared query reformulation, online component | `Qwen/Qwen3-4B-Instruct-2507`, revision `cdbee75f17c01a7cc42f958dc650907174af0554` |
| Embeddings | E5/OpenAI/AITeamVN/Jina and existing targeted paper controls |

Use [Qwen configuration](../../configs/query-rewriter.qwen3-4b.json) and
[Qwen launcher](../../scripts/runners/run_paper_campaign_qwen_v5_background.sh).
The 4,231-row matrix, ten prepared samples, qrels, raw/E/A index bindings and
original-query vector bindings remain unchanged. New reformulation/query-vector
paths and `v11-qwen-quality` campaign preserve old GPT-query and v7–v10 evidence. Actual online
retrieval timing remains pending; cached-score fusion is still the quality lane.

Readiness: `eval/outputs/jobs/qwen-query-model-v5-2026-10-12/{process.json,smoke.json}`;
identical-generation prior readiness reused with provenance, no new inference.
New producer: `eval/outputs/jobs/paper-q1000-qwen-query-v5-2026-10-12/` (`activation/process.json`
before launch, `process.json`/`STATUS.md` after launch, `pipeline.log` throughout).
CSConDa corpus and its eight transformed indexes are already complete. The new
launcher reuses the successful candidate-repair report, blocks on failed model setup and
never generates GPT queries as fallback. It runs a hash-validated source snapshot
under `eval/outputs/implementations/qwen-query-v5-2026-10-12/src` so no live frozen
dependency is edited mid-run. Maintained source modules/build tools are under
`src/vietraglab/query_formula/qwen.py`, `src/vietraglab/evaluation/qwen_campaign_job.py`
and `eval/scripts/recovery/`; use the launcher rather than invoking the subclass
against unpatched root sources.

Rewrite once per distinct query, persist outputs and single-query component
timings, then reuse for every method. Add the dataset query-weighted rewrite mean
to measured post-rewrite retrieval mean only as an **estimate**, not a directly
measured end-to-end value. CPU float32 is the current profile; speed and quality
claims await real measurements. An eight-case synthetic/dataset-query schema/number smoke is
not a Vietnamese retrieval benchmark or a complete semantic validation.

V7/v8 blocked on Qwen's equivalent `1` → `một` spelling. V9 adds conservative
source-aligned formatting for values 1–10 beside identical recognized units,
preserving raw model output and correction spans. Changed values/units, numeric
multiplicity, dates and signs still fail validation. The source/prompt/model
contract is frozen; new query caches and vectors are required. Formatting and
validation are included in component timing. These hard guards do not certify
semantic equivalence; rewritten-query quality still needs evaluation.

V9 later blocked on the equivalent ordinal `thứ 3` → `thứ ba`. V10 adds ordinal
alignment, compound-number safeguards and source-literal-bound unit expansion.
At most two Qwen corrections follow explicit rejection feedback; sample time
and tokens include all attempts. Unresolved candidates are recorded while the
remaining queries proceed; retrieval is gated on zero unresolved failures.
Successful caches are revalidated for numeric and raw-output provenance before
reuse. Changed query contracts use new cache/vector/results paths; existing
corpus/index/original-vector bindings remain identical.

User decision2026-10-12 supersedes v10 strict quality blocking: after three total
attempts, use the last usable query with `ACCEPTED_LAST_CANDIDATE` and recorded
warnings. CSConDa944 validated outputs and17 final candidates were derived into
v11 after identical generator/profile checks, retaining historical contracts,
source hashes, attempts, tokens and timings. Quality disagreements no longer
block retrieval; interface/source/hash integrity remains required. Deferred
acceptance time is a composed estimate from historical requests and measured
acceptance processing. Do not relabel old strict artifacts or describe accepted-
last queries as semantically certified. See current producer `policy-adoption/`.

## Actual roles and recommended order

The frozen `gpt-6-luna` / `OPENAI_LLM_MODEL` serves three separate roles:

| Role | Responsibility | Recommendation | Artifact consequences |
|---|---|---|---|
| Query reformulation | One Vietnamese query shared by dense/BM25 | First Qwen4B pilot: short input, direct online latency impact | New rewrites, reformulated-query vectors/score caches and retrieval runs; unchanged corpus indexes/original-query vectors reusable |
| Extraction + anchors | Complete grounded content, exact evidence, domain qualifiers, answerable anchors | Second pilot; Qwen4B must demonstrate coverage/grounding; larger open-weight generator is a candidate if it fails | New model-keyed transforms/eight E/A indexes and transformed runs; frozen raw parents/qrels/indexes reusable |
| Semantic audit | Entailment, actor/condition/modality, coverage and anchor support | Independent validation gate with human-calibrated open-weight judge; retain hard guards | Re-audit applicable parents; new audit identities/index metadata; unchanged texts can reuse validated vectors |

This ordering is engineering inference, not measured Vietnamese Qwen performance.
[Rewrite-Retrieve-Read](https://aclanthology.org/2023.emnlp-main.322/) trains a small
rewriter; stock prompted Qwen is not reproduction of that system. The
[Qwen4B card](https://huggingface.co/Qwen/Qwen3-4B-Instruct-2507) specifies non-thinking
only; its general benchmarks do not certify this project's extraction/audit accuracy.
Sources: `paper_campaign_job.py` initialization/transform/reformulations;
`transformations/profiles.py`, `validation.py`, `factuality.py`;
`query_formula/reformulation.py`.

## Distinguish the paper claims

- GPT-free **online retrieval** changes query rewriting but can still depend on
  GPT-generated corpus representations created offline.
- GPT-free **artifact production and retrieval** also changes corpus generation
  and audit. Rechecking GPT outputs with Qwen does not make their generation
  Qwen-based. Preserve historical caches; generate new model-provenanced E/A.
- Fully open-weight inference is another scope decision. OpenAI embedding
  `text-embedding-3-large` is a separate encoder, not GPT. Removing GPT does not
  authorize dropping it from the four-model matrix/Plan 1 paper controls.
  Qwen Instruct is not an embedding replacement.

BM25, fusion/pooling, metrics and bootstrap require no GPT replacement.
Reranking is excluded from the current authorized matrix.

## Required migration gates

1. Separate transformation/query/audit backend and model configuration. Changing
   OPENAI_LLM_MODEL alone affects all roles and still calls the OpenAI Responses
   adapter. The rewrite loader currently only accepts provider `openai`.
2. Pin revision, tokenizer/template, engine, dtype/quantization, decoding and
   retries. Keep source-only generation/audit, without QA/qrels; new frozen identity.
3. Query pilot: intent/entity/number/negation preservation, valid single-query
   output, retrieval metrics and actual rewrite time. Development-only selection;
   rewrite once/reuse and label composed mean timing estimated.
4. Corpus pilot: schema/offsets, supported claims, completeness, answerable
   anchors and each encoder's lossless token budget. Preserve legal/medical
   qualifiers; do not reduce required content just to lower rejection counts.
5. Judge pilot: false acceptance/rejection against human-reviewed source pairs.
   Different/larger judges are candidates, not guarantees. Do not use an
   unvalidated Qwen4B generator/judge pair as sole factuality evidence. See
   [ContextualJudgeBench](https://aclanthology.org/2025.acl-long.470/) and
   [self-preference research](https://arxiv.org/abs/2410.21819).

At the initial pre-migration inspection the ten target audited-transform manifests
and bound rewrite files were absent; the producer was building CSConDa's GPT
response caches. Historical assets remain preserved. Subsequent query-only setup
succeeded at 13:34 UTC+07 on Torch 2.7.1+cpu / Transformers 4.53.3. Three synthetic
queries took 30.605s, 31.710s and 40.023s and preserved the inspected entities,
numbers/dates and negation/condition. This establishes local execution, not broad
semantic/retrieval quality or representative benchmark latency. GPT corpus
preparation and its one grouped repair round still precede Qwen campaign launch.

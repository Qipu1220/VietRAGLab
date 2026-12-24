# Corpus transformation pipeline

This document only defines the **transformation stage**. Completing transform/index does not mean the Full Solution is
complete. Query reformulation, the four dense models, BM25, reranking and verification are required by the protocol in
[`evaluation-pipeline.md`](evaluation-pipeline.md).

It implements exactly two techniques:

1. grounded information extraction from the corpus;
2. grounded anchor question generation, which widens the retrieval path.

`src/vietraglab/transformations/` shares the runner, schema/provenance validator, tokenizer adapter, cache, SQLite checkpoint, bounded retry, failure registry, serializer and parent-aware retrieval. The current scope only covers the [10 datasets of Tables 10/11](dataset-scope.md): `CSConDa`, `EduCoQA`, `VlogQA`, `ViRe4MRC`, `ViRHE4QA`, `ALQAC`, `ZaloLegalQA`, `ViNewsQA`, `ViMedAQA`, `UIT-ViQuAD` (file/profile `UIT-ViQuAD2`). Profiles outside this scope are kept to read old artifacts; their notes are in the [archive](archive-datasets.md).

The production schema is canonical and provider-strict: `source_id`, `units`, `unit.text`, `unit.context`, `unit.evidence`, `unit.context_evidence`, `unit.anchors`; each anchor has its own question and evidence. There is no compatibility path for quotes, string anchors or old schemas. Offsets must match the immutable source exactly; there is no fuzzy/high-overlap recovery. The request includes a `source.spans` catalog computed deterministically from the raw text, so the model selects offsets instead of counting. Extractions may paraphrase: the validator forbids numbers/units that are absent from the evidence and requires the meaning groups of negation/prohibition, condition, exception, obligation and threshold to be preserved. A non-empty context must still be a copy of the source that differs only in whitespace.

## Flow and data contract

Sampled-campaign exception authorized by the user, 2026-10-13:
`model-output-observational-v1` retains generated text with quality warnings and
does not require paid semantic audit or manual repair. Canonical JSON, source
identity and evidence-offset validity remain technical requirements. Empty
anchors remain empty; publish exact representation gaps and preserve all source
parents/qrels for scoring. The standard strict contract below remains the default
for grounded Full Solution runs. Observational indexes use separate paths and
`model-output-validation.json`; their metadata must not certify semantic fidelity.

Implementation correction,2026-10-13: unpunctuated VlogQA transcripts are valid
source input. The audited sampled VlogQA profile uses `numeric-parent-coverage-v1`:
per-unit and per-anchor checks reject numbers/units absent from their own evidence,
while whole-window and whole-parent checks reject numbers/units omitted from
the entire extraction collection. An extraction citing a paragraph need not
repeat unrelated facts assigned to other units. Mandatory semantic auditing
still verifies entailment, entity/role relationships, qualifiers and complete
substantive coverage. Uncertain ASR number phrases must be retained as uncertain,
not silently corrected. Equivalent number-unit spacing is accepted; changes to
values, units or scale remain errors. This opt-in policy requires a semantic
auditor; other profiles and unaudited callers retain conservative per-unit checks.
Each unit and transformed index records the policy. v6/VlogQA output paths and
caches are distinct from v5; corpus content, parent IDs and qrels are unchanged.

Implementation update, 2026-10-11: the sampled background producer now uses
`EncoderBudget` for common lossless segmentation against all four actual encoder
tokenizers, document prefixes, Jina prompts and special tokens. Transformed
encoding rejects oversized inputs. It requires a cached separate-call semantic
audit of extraction entailment, qualifiers, source coverage and each anchor's
own evidence, in addition to numeric/context/offset checks. Automated LLM
judgments are not human factuality ground truth. Legacy callers without that
auditor retain conservative lexical guards and must not claim semantic-audit
certification. See fixes and evidence.

```text
raw source catalog
  -> LLM extraction (source + allowlisted metadata only)
  -> evidence/source-span validation
  -> serialize embedding text
  -> encoder tokenizer, including prefix/context/special tokens
       <= 512: keep the extraction unit
       >  512: split the extraction by groups of sentences/words, no truncation
  -> separate extraction records and anchor records
  -> embed/index
  -> max-pool into parent_doc_id
  -> return the evidence span from the raw source
```

`SourceReference` uses Unicode offsets `[start_char, end_char)`, `quote_hash` and `source_hash`. Every index record can be traced along this chain:

```text
index record -> extraction/anchor -> source span -> parent source document -> dataset
```

An anchor is an independent record; its question is never appended to the extraction record. Retrieval pools scores into `parent_doc_id` before top-k and fusion. Missing scores start at `-inf`, not zero. Rerankers/generation should receive `ParentResult.evidence` and never synthetic text as evidence.

Qrels and evaluation IDs do not go through the transformation. `parent_doc_id` must keep the evaluation parent ID of the prepared dataset and is never replaced by a source-family ID.

## Four verification arms

`transform --arm` supports:

- `raw`: raw baseline, no LLM call;
- `extraction`: indexes extractions only;
- `anchors`: indexes anchors only (the LLM still has to create grounded extractions as the source of the anchors);
- `extraction-anchors`: both branches.

Offline smoke test with a mock LLM and a whitespace tokenizer:

```bash
PYTHONPATH=src python -m vietraglab.cli transform \
  --dataset ALQAC --source /path/to/frozen-source.csv \
  --text-col context --id-col doc_id --arm extraction-anchors \
  --llm-backend mock --output-dir eval/outputs/corpus-transformations/ALQAC/smoke
```

Before a full paid run, do a limited paid smoke run with `--max-sources 5` and a separate output. The production cache can be shared because prompt/schema/model are part of the cache key; only responses that passed validation are reused:

```bash
docker compose run --rm --no-deps app \
  python -m vietraglab.cli transform \
  --dataset ZaloLegalQA \
  --source /app/eval/datasets/ZaloLegalQA/dataset.csv \
  --text-col context --id-col doc_id --title-col title \
  --arm extraction-anchors --llm-backend openai \
  --tokenizer-backend tiktoken --env-file .env \
  --max-sources 5 \
  --output-dir /app/eval/outputs/docker/ZaloLegalQA/smoke-v2 \
  --cache-dir /app/eval/outputs/docker/ZaloLegalQA/cache \
  --checkpoint /app/eval/outputs/docker/ZaloLegalQA/smoke-v2-checkpoint.sqlite
```

## Real runs with Docker

`compose.yaml` passes `.env` to the `app` service, so `OPENAI_API_KEY`, `OPENAI_LLM_MODEL` and `OPENAI_EMBEDDING_MODEL` are used automatically. Build the image once:

```bash
docker compose build app
```

Run extraction + anchors for Zalo:

```bash
docker compose run --rm --no-deps app \
  python -m vietraglab.cli transform \
  --dataset ZaloLegalQA \
  --source /app/eval/datasets/ZaloLegalQA/dataset.csv \
  --text-col context --id-col doc_id --title-col title \
  --arm extraction-anchors --llm-backend openai \
  --tokenizer-backend tiktoken --env-file .env \
  --output-dir /app/eval/outputs/docker/ZaloLegalQA/transform \
  --cache-dir /app/eval/outputs/docker/ZaloLegalQA/cache \
  --checkpoint /app/eval/outputs/docker/ZaloLegalQA/checkpoints/transform.sqlite
```

Embed both branches with `OPENAI_EMBEDDING_MODEL` from `.env`:

```bash
docker compose run --rm --no-deps app \
  python -m vietraglab.cli transform-index \
  --run-dir /app/eval/outputs/docker/ZaloLegalQA/transform \
  --arm extraction --dense-backend openai --env-file .env \
  --output-dir /app/eval/outputs/docker/ZaloLegalQA/index-extraction

docker compose run --rm --no-deps app \
  python -m vietraglab.cli transform-index \
  --run-dir /app/eval/outputs/docker/ZaloLegalQA/transform \
  --arm anchors --dense-backend openai --env-file .env \
  --output-dir /app/eval/outputs/docker/ZaloLegalQA/index-anchors
```

Evaluate with the original qrels:

```bash
docker compose run --rm --no-deps app \
  python -m vietraglab.cli transform-eval \
  --dataset ZaloLegalQA \
  --csv /app/eval/datasets/ZaloLegalQA/dataset.csv \
  --qrels /app/eval/datasets/ZaloLegalQA/all.jsonl \
  --qrels-qid-col query-id --qrels-docid-col corpus-id --qrels-rel-col score \
  --extraction-index /app/eval/outputs/docker/ZaloLegalQA/index-extraction \
  --anchor-index /app/eval/outputs/docker/ZaloLegalQA/index-anchors \
  --dense-backend openai --env-file .env --candidate-k 100 \
  --output /app/eval/outputs/docker/ZaloLegalQA/metrics-extraction-anchors.json
```

Or run the whole chain in one `tmux` session with one Make command:

```bash
make zalo-transform-eval-tmux
```

This command runs in the background, builds the image, runs transform → two indexes → eval and writes the log to `eval/outputs/docker/ZaloLegalQA/pipeline.log`. The session stays open after completion; view progress/results with:

```bash
make zalo-transform-eval-attach
```

The final metrics are in `eval/outputs/docker/ZaloLegalQA/metrics-extraction-anchors.json`. If a run stopped halfway or you want to overwrite old artifacts, use `FORCE=1 make zalo-transform-eval-tmux`.

Production must pass the tokenizer of the encoder with `--tokenizer-model`; the whitespace fallback is only for offline smoke tests and must not be used to claim the 512 limit of a real encoder.

For OpenAI embeddings use `--tokenizer-backend tiktoken`; it counts with the exact encoding of `--tokenizer-model`.

Embed each arm with a fixed encoder:

```bash
PYTHONPATH=src python -m vietraglab.cli transform-index \
  --run-dir eval/outputs/corpus-transformations/ALQAC/smoke \
  --arm extraction --model <fixed-embedding-model> \
  --output-dir eval/outputs/corpus-transformations/ALQAC/smoke/index-extraction
```

Create the `anchors` index the same way. Retrieve from both branches and return the raw evidence:

```bash
PYTHONPATH=src python -m vietraglab.cli transform-rag \
  --extraction-index .../index-extraction \
  --anchor-index .../index-anchors \
  --query-file queries.txt --candidate-k 10
```

Benchmark evaluation only reads questions/qrels in the evaluation step:

```bash
PYTHONPATH=src python -m vietraglab.cli transform-eval \
  --dataset ZaloLegalQA \
  --csv eval/datasets/ZaloLegalQA/dataset.csv \
  --qrels eval/datasets/ZaloLegalQA/all.jsonl \
  --qrels-qid-col query-id --qrels-docid-col corpus-id --qrels-rel-col score \
  --extraction-index .../index-extraction \
  --anchor-index .../index-anchors \
  --dense-backend openai --candidate-k 100 \
  --output eval/outputs/corpus-transformations/ZaloLegalQA/metrics.json
```

By default outputs are versioned by source fingerprint and transformation version under `eval/outputs/corpus-transformations/<dataset>/...`. The default checkpoint is in `.cache/vietraglab/transformations/checkpoints/...`, outside the output artifact. The writer still allows a transient checkpoint/cache next to the output during a run, but an artifact that already has `manifest.json` or another artifact file always needs `--force`. The cache only accepts responses after parsing and schema, source ID and provenance validation; a checkpoint is `succeeded` only after the canonical merge. A response that fails validation gets at most one correction request (`--max-validation-retries`); rejected responses are kept for audit only under `cache/rejected/` with `cacheable: false` and are never resumed as cache. By default the pipeline stops after 20 consecutive failed sources (`--max-consecutive-failures`) to protect API cost. Progress is also printed for failed sources.

## Realtime workers and the OpenAI Batch API

Realtime mode can process several independent sources at once. The number of workers only changes wall-clock time, not request content or the base token count:

```bash
python -m vietraglab.cli transform ... \
  --llm-mode realtime --workers 4
```

The runner keeps at most `workers` sources in flight, keeps the artifact order of the source catalog, writes the SQLite checkpoint on the main thread and uses separate usage counters per thread. The cache key does not contain `workers` or `llm-mode`, so validated responses are shared between realtime and Batch.

For offline workloads, use the Batch API:

```bash
python -m vietraglab.cli transform ... \
  --llm-mode batch --workers 4 \
  --batch-poll-seconds 60 \
  --batch-state /app/eval/outputs/docker/ZaloLegalQA/cache/batch-state.json
```

Each source window is one `/v1/responses` JSONL line with a unique `custom_id`. Outputs are joined by `custom_id`, not by line order. `batch-state.json` stores the batch ID before polling starts: if the terminal/tmux stops, rerunning the same command retrieves the old batch instead of submitting a duplicate. Responses only enter the cache after schema, offset, provenance and factual validation. Wrong responses are quarantined and collected into one bounded correction batch. Request-level Batch API failures also have bounded retries; terminal `failed`/`expired`/`cancelled` batches are stored in `failed_batches`. When resuming a terminal batch, the runner submits a replacement batch itself.

OpenAI Batch has a completion window of `24h`. In batch mode, `--workers 4` splits each round into at most four balanced JSONL shards and submits/polls them concurrently. Each request belongs to exactly one shard, so base tokens are not multiplied; the shared state file is locked during updates so that all four batches can resume safely. Sharding may reduce wall-clock time, but OpenAI still manages scheduling and only commits to the 24-hour window.

Two production tmux commands:

```bash
# Same day, 4 workers by default
make zalo-transform-eval-tmux

# Cheaper, 4 asynchronous Batch API shards (still a window of up to 24 hours)
make zalo-transform-eval-batch-tmux
make zalo-transform-eval-batch-attach
```

Set the number of realtime workers or Batch shards with `ZALO_WORKERS=2` or `ZALO_WORKERS=8`. Do not run realtime and Batch at the same time on one corpus/cache; choose one mode per full run.

The production target uses `ZALO_MAX_VALIDATION_RETRIES=2`: if an old run stopped after the first correction, rerunning the same target keeps the valid cached responses, rebuilds the correction requests from `cache/rejected/` and only submits the windows that still fail. Override this variable for a stricter audit; do not use `FORCE=1` to resume.

Once a corpus has gone through `prepare`, use `transform --prepared-dataset <dataset.json.gz>` instead of the raw CSV to reuse the deduplication and `doc_ids` of `RetrievalDataset`. This is mandatory for paired QA/corpus datasets; ZaloLegalQA keeps `doc_id`. The native ID rules of out-of-scope datasets are in the [archive](archive-datasets.md). Transformation requests only contain `source_id`, source text and allowlisted metadata, never QA/qrels fields.

The index manifest stores the source/transform fingerprint, embedding model/backend/dimension, embedding contract, embedding/LLM tokenizer + revision, LLM context limit, embedding limit/prefix, query prefix, normalization and serialization version. One serialization artifact can be indexed by several embedding models; each model still applies and stores its own contract/prefix/limits. Fusion rejects extractions and anchors that are not in the same vector space, and model branches that do not share the source/serialization contract. The default extraction/anchor fusion is 0.5/0.5. Each parent result only returns the argmax record/evidence that produced its score for the query, not all evidence of the parent.

For the E5 encoder, the CLI stores and applies `passage: ` for documents/extractions/anchors and `query: ` at query time (override explicitly with `--embedding-prefix`/`--query-prefix`). OpenAI embeddings do not receive the E5 prefixes.

## Offline verification

```bash
PYTHONPATH=/tmp/vietraglab-audit-deps:src python -m unittest discover -s tests/unit -q
```

The transformation tests check the 511/512/513-token boundaries with context/special tokens, preservation of facts when splitting, provenance/hash/offsets, independent anchor records, cache/resume, parent aggregation with negative scores, unchanged qrels/parent IDs and end-to-end retrieval with a mock index.

A paid smoke run only proves the transformation contract, not a retrieval gain. Classify each run by the [protocol](evaluation-pipeline.md) and its actual artifacts.

## Transformed multi-vector Zalo and Cohere

When `eval/outputs/docker/ZaloLegalQA/transform` and the two existing OpenAI indexes are complete, run everything that remains in `tmux`:

```bash
make zalo-transform-multi-cohere-tmux
make zalo-transform-multi-cohere-attach
```

This target does not call the LLM transformation again and does not rebuild the OpenAI indexes. It builds the extraction + anchor indexes for E5, `AITeamVN/Vietnamese_Embedding_v2` and `jinaai/jina-embeddings-v3`, then creates exactly two retrieval artifacts:

- `aiteamvn-jina-multi-dense`: AITeamVN + Jina, weights `0.5/0.5`.
- `all-models-multi-dense`: E5 + OpenAI + AITeamVN + Jina, `0.25` each.

Cohere only reranks these two artifacts. Outputs are under `eval/outputs/docker/ZaloLegalQA/transformed-multi/`; the full log is `transformed-multi/pipeline-cohere.log`. Local embedding runs on CPU with batch 8 by default; reduce it with `ZALO_LOCAL_EMBED_BATCH_SIZE=4`. If interrupted during indexing/retrieval, rerun the pipeline with `FORCE=1` to use the embedding cache. If it already reached Cohere, resume the checkpoint without rewriting the source artifacts with `make zalo-transform-multi-rerank-only FORCE=1`. Indexing the whole corpus with Jina on CPU can take many hours, so the `tmux` target is the default choice.

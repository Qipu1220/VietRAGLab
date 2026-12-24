# VietRAGLab technical architecture

## Goal

VietRAGLab mainly evaluates an end-to-end Vietnamese retrieval solution: transform the corpus into grounded
extractions and anchors, index both representations with four embedding models, reformulate each query once,
fuse dense scores with BM25, rerank the saved candidates and trace results back to the original evidence.

The design separates data preparation, transformation, indexing, query formulation, retrieval, reranking and
verification into stages with their own artifacts. One frozen corpus is reused for every ablation, so metric
differences reflect changes of method instead of changes of data sample. The seven-method raw-corpus matrix is a
legacy baseline, not the full solution; the standard definition is in
[`../evaluation-pipeline.md`](../evaluation-pipeline.md).

## Processing diagram

```mermaid
flowchart LR
    A[CSV and qrels] --> B[prepare]
    B --> C[dataset.json.gz]
    C --> T[grounded extraction + anchors]
    C --> Q[shared query reformulation]
    T --> D1[E5 extraction/anchor indexes]
    T --> D2[OpenAI extraction/anchor indexes]
    T --> D3[AITeamVN extraction/anchor indexes]
    T --> D4[Jina extraction/anchor indexes]
    C --> F[BM25 over frozen parent corpus]
    D1 --> G[4-model dense fusion by parent doc_id]
    D2 --> G
    D3 --> G
    D4 --> G
    Q --> G
    Q --> H
    F --> H[BM25]
    G --> I[hybrid fusion]
    H --> I
    I --> J[artifacts and metrics]
    J --> K[Cohere Pro rerank top 50]
    K --> L[comparison, bootstrap, status and report]
```

`prepare` is the freezing boundary for queries, corpus, qrels, document IDs, seed and sampling. `transform` never
receives answers/qrels and only creates content grounded in the source. Each `transform-index` encodes
extractions/anchors in an independent vector space. Query reformulation is one artifact shared by dense retrieval,
BM25 and reranking. Retrieval pools record scores into parents before fusion; reranking only reorders the head of
the saved ranking and does not retrieve again.

## Folder boundaries

```text
VietRAGLab/
├── src/vietraglab/          # package, CLI and all runtime logic
├── eval/
│   ├── datasets/            # benchmark data and license notes
│   ├── configs/             # multi-dataset/model benchmark configs
│   ├── scripts/             # runners, summaries and evaluation smoke tests
│   ├── outputs/             # generated artifacts, not committed
│   └── Makefile             # prepare/index/eval/rerank targets
├── tests/
│   ├── unit/                # unit/regression tests for the package and runners
│   └── integration/         # service-level integration tests
├── docs/                    # architecture and design decisions
├── docker/                  # container operating guide
├── make/                    # Docker and environment targets
├── Dockerfile
├── compose.yaml
├── pyproject.toml
└── uv.lock
```

Code in `src/` does not depend on specific dataset paths. `eval/` is the orchestration layer: it chooses the
dataset, model, cutoffs, seed and output location.

## Module roles

| Module | Responsibility |
|---|---|
| `data.py` | Reads CSV/JSONL qrels, deduplicates the corpus, multi-gold, sampling, saves the frozen dataset |
| `transformations/` | Grounded extraction/anchors, validation, serialization, transformed indexes and parent retrieval |
| `retrieval/e5.py` | Local E5/Sentence Transformers backend: loads the model and encodes L2-normalized batches |
| `retrieval/openai.py` | OpenAI embeddings backend: key, token limit, batching, retry, usage and L2 normalization |
| `retrieval/store.py` | Coordinates backends, embedding cache and saving/loading/checking vector stores |
| `retrieval/elasticsearch.py` | Creates the BM25 index and checks an old index before reuse |
| `retrieval/bm25.py`, `fusion.py`, `ranking.py` | Local BM25, ranking from scores and score normalization |
| `retrieval/pipeline.py` | Coordinates BM25, dense, hybrid and multi-vector runs on one dataset/index |
| `query_formula/reformulation.py` | One OpenAI call creates one standard Vietnamese query shared by dense/BM25/rerank |
| `rerank/cohere.py` | Cohere client, reads the key file and rotates keys by query |
| `rerank/nemotron.py` | Local adapter for NVIDIA Nemotron Rerank 1B |
| `rerank/qwen3.py` | Local adapter for Qwen3-Reranker-0.6B with the causal-LM recipe |
| `rerank/core.py` | Document windows, score pooling and reordering of the candidate head |
| `metrics.py` | Recall, MRR, MAP and nDCG, with input shape checks |
| `significance.py` | Paired bootstrap for the reliability of deltas |
| `artifacts.py` | Data contract between retrieval, rerank and summary |
| `cli.py`, `commands/` | Stable `viet-rag` entry point; parsers and handlers split by stage |
| `evaluation/` | Five-metric selection, stage checks and offline Full Solution |

## Shared Vietnamese query reformulation

The standard pipeline chooses `FORMULA_MODE=original|reformulated`. `original` calls no LLM; `reformulated` follows
the flow below. `bilingual` is only an old alias.

One prompt receives only the original query and returns JSON with exactly one field:

```json
{
  "vietnamese_query": "Học phí UIT năm 2025 là bao nhiêu?"
}
```

Fixed routing:

```text
original query ──OpenAI/cache── vietnamese_query ─┬─ dense
                                       ├─ BM25/Elasticsearch
                                       └─ Cohere/Nemotron/Qwen3 rerank
```

The prompt asks the model to remove teencode, normalize spelling, keep negation, numbers and proper names, and not to
answer or add facts. OpenAI never receives the corpus, answers or qrels. `query_reformulations.json` is written before
retrieval and holds the original query, qid, one rewritten Vietnamese version, model, prompt version/hash and
dataset/corpus hashes. When the file is reused, the loader checks the count, qids, order, original queries and all
hashes before any paid API is called. The content-addressed cache lets another experiment root reuse the same
results.

The schema only guarantees the structure of the response. Normalization quality and preservation of meaning still
need a sampled audit, followed by a comparison of the original-query baseline with the reformulated baseline.

## BM25, dense and hybrid

Dense documents/queries are L2-normalized, so the dot product equals the cosine. E5 uses `passage: ` for documents and
`query: ` for queries. OpenAI embeddings do not use these prefixes.

The hybrid normalizes scores per query and computes:

```text
hybrid_score = alpha * dense_score + (1 - alpha) * bm25_score
```

**Legacy two-model baseline:** uses two separate embeddings and only combines scores after remapping by `doc_id` and
per-query min-max over the whole corpus:

```text
multi_dense = beta * norm(E5) + (1 - beta) * norm(OpenAI)
multi_hybrid = alpha * multi_dense + (1 - alpha) * norm(BM25)
```

A branch with constant scores is normalized to all zeros. `multi_dense` is not normalized again. Ties keep the stable
E5 corpus order; each `doc_id` appears once. Defaults: `alpha=0.7`, `beta=0.5`, that is 35% E5 + 35% OpenAI + 30% BM25.

**Transformed Full Solution:** max-pools records into parents within each representation, normalizes and combines
extraction/anchors at 0.5/0.5, then combines four models at 0.25 each. The NumPy branch normalizes the fused dense
score before the hybrid; Qdrant fuses over prefetched candidates. The two backends must not be considered equivalent
without comparing rankings. Default hybrid weights are dense 0.7/BM25 0.3; vectors from different embedding spaces
are never concatenated.

`alpha=0.7` is the baseline setting, not an optimal constant for every domain. Tuning alpha must use a validation
split; the test split is only for the final report.

## Cohere round robin

`secrets/cohere.txt` holds one key per line. The loader skips empty lines and removes duplicate keys while keeping the
first occurrence order. Query `i` uses key `i mod n_keys`; all windows of the same document/query in one request share
that client. API errors are raised and stop the run without trying the next key, so that a quota failure cannot turn
into an incomplete evaluation that goes unnoticed.

## Guards for evaluation correctness

1. An old Elasticsearch index is only reused when the document count, analyzer, BM25 `k1/b`, document IDs, content and
   order all match. Content is checked in batches of 256; a corpus of the same size but different content is rejected.
2. `metrics.py` requires as many rankings as gold lists and rejects an empty query set. Mismatched shapes raise an error
   instead of producing wrong metrics.
3. Reranking checks the output directory before reading keys or creating API clients, so an existing output is found
   before any API call.
4. Candidate rankings store integer positions with `doc_ids`; the artifact is the only source for rerank and
   comparison, which avoids joining by text.
5. The summary only collects runs with complete `metrics.json` and artifacts. It never averages across
   datasets/domains by itself.
6. The two vector indexes must share the dataset/corpus hash and the same `doc_id` → content mapping, queries and qrels.
   Document order and dimensions may differ.
7. The embedding cache is keyed by backend, model, content, prefix, dimension and normalization settings; usage metadata
   separates current requests from cached data.

## Artifact contract

Each retrieval run has:

```text
artifact.json.gz              corpus, qrels, query, ranking, score, metadata
ranks.json                    qid -> ordered document IDs
metrics.json                  aggregate retrieval metrics
timing.json                   retrieval latency and milliseconds/query
usage.json                    current API usage and cache reuse
query_reformulations.json     only when reformulation is on
```

Rerank runs add `comparison.json`, `timing.json` and `rank_changes.csv`. For formulated queries, `questions` and
`dense_questions` both hold the normalized Vietnamese query, while `original_questions` keeps the input. Old artifacts
without the two new fields can still be read.

## Dependencies and runtime

`pyproject.toml` declares the dependencies; `uv.lock` locks the whole graph. `uv sync --extra all --dev` creates a
reproducible `.venv`. Docker installs the CPU Torch wheel with `uv pip`, then runs `uv sync --frozen` for the rest from
the same lockfile. The build stops if the manifest and the lock disagree. Torch comes from the separate CPU index in the
uv settings.

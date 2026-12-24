# Legacy raw-corpus evaluation configs

These legacy configs are not the active dataset run list. For new experiments,
use only the [10 active datasets — Table 10/11](../../docs/dataset-scope.md);
exclude [archived datasets](../../docs/archive-datasets.md) unless explicitly requested.

These JSON files configure the historical baseline matrix. They do not perform
corpus extraction/anchors or guarantee the four-model transformed Full Solution.
Read [`../../docs/evaluation-pipeline.md`](../../docs/evaluation-pipeline.md)
before using them.

Only use the standard multi-vector benchmark schema:

- `benchmark.multi-vector.example.json`: one dataset, all three rerankers.
- `benchmark.multi-vector.all.json`: several datasets, all three rerankers.
- `benchmark.multi-vector.extended.json`: a separate option with the 7 old runs and 8 new
  AITeamVN/Jina runs; retrieval-only by default.

A legacy config must have:

- `query_mode`: `original` or `reformulated`;
- exactly two indexes, `e5` and `openai`;
- exactly seven retrieval runs following the legacy matrix;
- `rerankers`: an empty array, or at most one configuration for each of the Cohere, Nemotron and
  Qwen3 backends.

With rerankers, the runner only rescores the three hybrid runs: `e5-hybrid`, `openai-hybrid` and
`multi-hybrid`. BM25 and the dense-only runs are always baselines, so no quota/API is spent on those
ablations.

The old `models` + `methods` schemas were removed because they allowed skipping the query formula
stage, running fewer than seven retrieval baselines, or attaching reranking to a single method.
For retrieval only, copy the standard config and set:

```json
{
  "query_mode": "original",
  "rerankers": []
}
```

The extended config declares four indexes, its multi runs use `indexes` + `weights`, and `rerank_runs`
selects the sources for reranking. Weights must match the indexes one to one; the runner turns them into
`--dense-index-dir`/`--dense-weight` flags and runs index/model pairs sequentially so that the four models
are never all held in RAM/VRAM.

"""Canonical retrieval matrix and its quota-conscious rerank subset."""

BASELINE_NAMES = (
    "bm25", "e5-dense", "e5-hybrid", "openai-dense", "openai-hybrid",
    "multi-dense", "multi-hybrid",
)
RERANK_BACKENDS = ("cohere", "nemotron", "qwen3")
# Keep lexical-only and dense-only runs as ablations, but only rerank fused
# hybrid results so routine benchmark runs do not spend unnecessary quota.
RERANKABLE_NAMES = ("e5-hybrid", "openai-hybrid", "multi-hybrid")
EXTENDED_RETRIEVAL_NAMES = (
    *BASELINE_NAMES,
    "aiteamvn-dense", "aiteamvn-hybrid", "jina-dense", "jina-hybrid",
    "aiteamvn-jina-multi-dense", "aiteamvn-jina-multi-hybrid",
    "all-models-multi-dense", "all-models-multi-hybrid",
)


def expected_matrix_runs(
    reranker_names: list[str], *, retrieval_names: tuple[str, ...] = BASELINE_NAMES,
    rerankable_names: tuple[str, ...] = RERANKABLE_NAMES,
) -> list[str]:
    if len(reranker_names) > 3 or len(set(reranker_names)) != len(reranker_names):
        raise ValueError("the matrix supports zero to three unique reranker names")
    if len(set(retrieval_names)) != len(retrieval_names):
        raise ValueError("retrieval run names must be unique")
    if not set(rerankable_names).issubset(retrieval_names):
        raise ValueError("rerank sources must be selected retrieval runs")
    return [*retrieval_names, *(f"{run}/rerank/{reranker}"
             for run in rerankable_names for reranker in reranker_names)]

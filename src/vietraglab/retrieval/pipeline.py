"""Query-time retrieval pipeline, independent from vector indexing."""

from __future__ import annotations

import gc
import math
import time
from typing import List, Optional, Tuple

import numpy as np

from .bm25 import bm25_scores
from .elasticsearch import bm25_scores as elasticsearch_bm25_scores
from .elasticsearch import validate_bm25_index
from .fusion import hybrid_scores, weighted_multi_dense_scores, weighted_multi_hybrid_scores
from .presets import contract_from_manifest
from .ranking import rankings_from_scores
from .store import VectorStore, compatible_doc_mapping, encode_texts


def _release_embedding_resources() -> None:
    """Release a branch model before loading the next independent space."""
    gc.collect()
    try:
        import torch

        if torch.cuda.is_available():
            torch.cuda.empty_cache()
    except ImportError:
        pass


def _query_scores(
    store: VectorStore, questions: List[str], *, batch_size: int,
    query_prefix: Optional[str], device: Optional[str], openai_api_key_env: Optional[str],
    env_file: Optional[str], embedding_cache_dir: Optional[str],
    openai_max_input_tokens: int, openai_max_batch_tokens: int,
    openai_max_retries: int, openai_long_input_strategy: str,
) -> tuple[np.ndarray, dict]:
    contract = contract_from_manifest(store.metadata)
    is_legacy = contract.preset == "legacy"
    telemetry: dict = {}
    vectors = encode_texts(
        questions, model_name=contract.model_id, batch_size=batch_size,
        prefix=query_prefix or "", device=device, backend=contract.backend,
        openai_api_key_env=(openai_api_key_env or
                            str(store.metadata.get("openai_api_key_env") or "OPENAI_API_KEY")),
        env_file=env_file, cache_dir=embedding_cache_dir,
        dimension=(store.embeddings.shape[1] if not is_legacy else
                   store.metadata.get("embedding_dimension")),
        max_input_tokens=openai_max_input_tokens,
        max_batch_tokens=openai_max_batch_tokens, max_retries=openai_max_retries,
        long_input_strategy=openai_long_input_strategy, telemetry=telemetry,
        contract=None if is_legacy else contract, role="query",
    )
    if vectors.ndim != 2 or vectors.shape[1] != store.embeddings.shape[1]:
        raise ValueError(
            f"query embeddings for {contract.model_id!r} do not match its vector index dimension"
        )
    return np.asarray(vectors @ store.embeddings.T, dtype=np.float64), telemetry


def retrieve(
    store: VectorStore, questions: List[str], *, method: str, candidate_k: int,
    batch_size: int, query_prefix: Optional[str] = None, bm25_k1: float = 1.5,
    bm25_b: float = 0.75, alpha: float = 0.7, device: Optional[str] = None,
    bm25_backend: str = "elasticsearch", elasticsearch_url: Optional[str] = None,
    elasticsearch_api_key_env: Optional[str] = "ELASTICSEARCH_API_KEY",
    env_file: Optional[str] = ".env", openai_api_key_env: Optional[str] = None,
    dense_questions: Optional[List[str]] = None,
    secondary_store: Optional[VectorStore] = None,
    secondary_query_prefix: Optional[str] = None, beta: float = 0.5,
    additional_stores: Optional[List[VectorStore]] = None,
    dense_weights: Optional[List[float]] = None,
    query_prefixes: Optional[List[Optional[str]]] = None,
    embedding_cache_dir: Optional[str] = None, openai_max_input_tokens: int = 8192,
    openai_max_batch_tokens: int = 300_000, openai_max_retries: int = 3,
    openai_long_input_strategy: str = "error", telemetry: Optional[dict] = None,
    verify_bm25: bool = True,
) -> Tuple[List[List[int]], List[List[float]]]:
    """Retrieve with one dense space or fuse any number of independent spaces."""
    if method not in {"dense", "bm25", "hybrid", "multi-dense", "multi-hybrid"}:
        raise ValueError("method must be dense, bm25, hybrid, multi-dense or multi-hybrid")
    if bm25_backend not in {"elasticsearch", "local"}:
        raise ValueError("bm25_backend must be elasticsearch or local")
    if candidate_k <= 0:
        raise ValueError("candidate_k must be positive")
    if dense_questions is not None and len(dense_questions) != len(questions):
        raise ValueError("dense and BM25 queries must have the same query count and order")
    if secondary_store is not None and additional_stores is not None:
        raise ValueError("legacy secondary_store conflicts with the new dense index list")
    if secondary_store is not None and dense_weights is not None:
        raise ValueError("legacy beta/secondary_store conflicts with explicit dense weights")

    stores = [store]
    if secondary_store is not None:
        stores.append(secondary_store)
    elif additional_stores:
        stores.extend(additional_stores)
    is_multi = method.startswith("multi-")
    if is_multi and len(stores) < 2:
        raise ValueError("multi-vector retrieval requires at least two vector indexes")
    if not is_multi and len(stores) != 1:
        raise ValueError("multiple vector indexes are only valid for multi-vector retrieval")
    weights = dense_weights if dense_weights is not None else (
        [beta, 1 - beta] if secondary_store is not None else [1 / len(stores)] * len(stores)
    )
    if is_multi and len(weights) != len(stores):
        raise ValueError("provide exactly one dense weight per vector index")
    if is_multi and (any(not math.isfinite(weight) or weight < 0 for weight in weights)
                     or sum(weights) <= 0):
        raise ValueError("dense weights must be finite, non-negative and have a positive sum")
    if method in {"hybrid", "multi-hybrid"} and (not math.isfinite(alpha) or not 0 <= alpha <= 1):
        raise ValueError("alpha must be finite and between 0 and 1")
    if query_prefixes is not None and len(query_prefixes) != len(stores):
        raise ValueError("provide exactly one query prefix per vector index")

    # Validate every corpus/query/qrels/content contract before lexical or model inference.
    mappings = [list(range(len(store.dataset.contexts)))]
    for other in stores[1:]:
        mappings.append(compatible_doc_mapping(store, other))

    lexical = None
    if method in {"bm25", "hybrid", "multi-hybrid"}:
        if bm25_backend == "local":
            lexical = bm25_scores(questions, store.dataset.contexts, k1=bm25_k1, b=bm25_b)
        else:
            configuration = dict(store.metadata.get("elasticsearch") or {})
            url = elasticsearch_url or configuration.get("url")
            index_name = configuration.get("index_name")
            if not url or not index_name:
                raise ValueError("this vector store has no Elasticsearch BM25 index; rebuild it with viet-rag index")
            if verify_bm25 and configuration.get("k1") is not None:
                validate_bm25_index(
                    store.dataset, url=str(url), index_name=str(index_name), k1=bm25_k1, b=bm25_b,
                    api_key_env=elasticsearch_api_key_env, env_file=env_file,
                )
            lexical = elasticsearch_bm25_scores(
                questions, store.dataset.contexts, url=str(url), index_name=str(index_name),
                api_key_env=elasticsearch_api_key_env, env_file=env_file,
            )

    dense_branches: list[np.ndarray] = []
    if method != "bm25":
        dense_input = dense_questions if dense_questions is not None else questions
        legacy_prefixes = [query_prefix, secondary_query_prefix]
        for index, (branch_store, mapping) in enumerate(zip(stores, mappings)):
            override = (query_prefixes[index] if query_prefixes is not None else
                        legacy_prefixes[index] if index < len(legacy_prefixes) else None)
            branch_started = time.perf_counter()
            branch, branch_telemetry = _query_scores(
                branch_store, dense_input, batch_size=batch_size, query_prefix=override,
                device=device, openai_api_key_env=openai_api_key_env, env_file=env_file,
                embedding_cache_dir=embedding_cache_dir,
                openai_max_input_tokens=openai_max_input_tokens,
                openai_max_batch_tokens=openai_max_batch_tokens,
                openai_max_retries=openai_max_retries,
                openai_long_input_strategy=openai_long_input_strategy,
            )
            _release_embedding_resources()
            branch_telemetry["duration_seconds"] = time.perf_counter() - branch_started
            dense_branches.append(branch[:, mapping])
            if telemetry is not None:
                branch_record = {
                    "position": index, "model": branch_store.metadata.get("model_name"),
                    **branch_telemetry,
                }
                telemetry.setdefault("dense_branches", []).append(branch_record)
                if index == 0:
                    telemetry["primary_embedding"] = branch_telemetry
                elif index == 1 and secondary_store is not None:
                    telemetry["secondary_embedding"] = branch_telemetry

    if method == "bm25":
        scores = lexical
    elif method == "dense":
        scores = dense_branches[0]
    elif method == "hybrid":
        scores = hybrid_scores(dense_branches[0], lexical, alpha=alpha)
    elif method == "multi-dense":
        scores = weighted_multi_dense_scores(dense_branches, weights=weights)
    else:
        scores = weighted_multi_hybrid_scores(dense_branches, lexical, weights=weights, alpha=alpha)
    if telemetry is not None and is_multi:
        total = sum(weights)
        telemetry["normalized_dense_weights"] = [weight / total for weight in weights]
    return rankings_from_scores(scores, candidate_k)

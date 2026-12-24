"""Persistent vector-store orchestration, caching and validation."""

from __future__ import annotations

import hashlib
import json
import os
import tempfile
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

import numpy as np

from ..data import RetrievalDataset, dataset_fingerprints, load_prepared_dataset, save_dataset
from .e5 import encode_e5
from .openai import encode_openai, token_count
from .presets import EmbeddingContract, contract_from_manifest, resolve_embedding_contract


@dataclass(frozen=True)
class VectorStore:
    """A portable cosine-similarity index plus the corpus it indexes.

    Embeddings are stored as a normal ``.npy`` array rather than hidden inside a
    database service.  That makes every benchmark run reproducible and lets a
    later stage inspect the exact corpus, document IDs, model and prefixes.
    """

    dataset: RetrievalDataset
    embeddings: np.ndarray
    metadata: Dict[str, Any]


def _cache_key(
    texts: List[str], *, backend: str, model_name: str, prefix: str, dimension: Optional[int],
    max_input_tokens: int = 8192, long_input_strategy: str = "error",
    revision: Optional[str] = None, code_revision: Optional[str] = None,
    code_repository: Optional[str] = None,
    role: str = "document", task: Optional[str] = None,
    prompt_name: Optional[str] = None, max_length: Optional[int] = None,
    trust_remote_code: bool = False,
    cpu_attention_backend: Optional[str] = None,
) -> tuple[str, Dict[str, object]]:
    configuration: Dict[str, object] = {
        "version": 3,
        "backend": backend,
        "model": model_name,
        "prefix": prefix,
        "dimension": dimension,
        "normalize_embeddings": True,
        "revision": revision,
        "code_revision": code_revision,
        "code_repository": code_repository,
        "role": role,
        "task": task,
        "prompt_name": prompt_name,
        "max_length": max_length,
        "trust_remote_code": trust_remote_code,
        "long_input_strategy": long_input_strategy,
        "text_sha256": [hashlib.sha256(text.encode("utf-8")).hexdigest() for text in texts],
    }
    if backend == "openai":
        configuration.update({
            "max_input_tokens": max_input_tokens,
        })
        if long_input_strategy == "right_truncate" and any(
            token_count(prefix + text, model_name) > max_input_tokens for text in texts
        ):
            # Only oversized inputs can change under the UTF-8 truncation fix.
            # Keep valid short-input/query caches reusable without paid refreshes.
            configuration["truncation_revision"] = "utf8-prefix-v2"
    if cpu_attention_backend is not None:
        configuration["cpu_attention_backend"] = cpu_attention_backend
    encoded = json.dumps(configuration, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest(), configuration


def _write_cache(array_path: Path, metadata_path: Path, vectors: np.ndarray, metadata: Dict[str, object]) -> None:
    array_path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=array_path.parent, suffix=".npy", delete=False) as stream:
        temporary_array = Path(stream.name)
        np.save(stream, vectors)
    temporary_metadata = metadata_path.with_suffix(".json.tmp")
    try:
        temporary_metadata.write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(temporary_array, array_path)
        os.replace(temporary_metadata, metadata_path)
    finally:
        temporary_array.unlink(missing_ok=True)
        temporary_metadata.unlink(missing_ok=True)


def encode_texts(
    texts: List[str],
    *,
    model_name: str,
    batch_size: int,
    prefix: str = "",
    device: Optional[str] = None,
    backend: str = "sentence-transformers",
    openai_api_key_env: str = "OPENAI_API_KEY",
    env_file: Optional[str] = ".env",
    cache_dir: Optional[str] = None,
    dimension: Optional[int] = None,
    max_input_tokens: int = 8192,
    max_batch_tokens: int = 300_000,
    max_retries: int = 3,
    retry_base_seconds: float = 1.0,
    long_input_strategy: str = "error",
    telemetry: Optional[Dict[str, object]] = None,
    contract: Optional[EmbeddingContract] = None,
    role: str = "document",
    revision: Optional[str] = None,
    code_revision: Optional[str] = None,
    code_repository: Optional[str] = None,
    trust_remote_code: bool = False,
    task: Optional[str] = None,
    prompt_name: Optional[str] = None,
    max_length: Optional[int] = None,
    cpu_attention_backend: Optional[str] = None,
) -> np.ndarray:
    """Encode text once, with normalized vectors for cosine retrieval."""
    if not texts or any(not isinstance(text, str) or not text.strip() for text in texts):
        raise ValueError("embedding input must contain non-empty strings")
    if batch_size <= 0:
        raise ValueError("batch_size must be positive")
    if dimension is not None and dimension <= 0:
        raise ValueError("embedding dimension must be positive")
    if max_input_tokens <= 0 or max_batch_tokens <= 0 or max_retries < 0 or retry_base_seconds < 0:
        raise ValueError("invalid OpenAI embedding limits or retry configuration")
    if role not in {"query", "document"}:
        raise ValueError("embedding role must be query or document")
    if cpu_attention_backend is not None and (
        cpu_attention_backend != "torch-sdpa-v1" or backend != "sentence-transformers"
        or model_name != "jinaai/jina-embeddings-v3" or device not in {None, "cpu"}
    ):
        raise ValueError("CPU attention backend requires pinned Jina v3 on CPU")
    if contract is not None:
        if model_name != contract.model_id or backend != contract.backend:
            raise ValueError("embedding call does not match its model/backend contract")
        role_settings = contract.for_role(role)
        expected_prefix = str(role_settings["prefix"] or "")
        if prefix and prefix != expected_prefix:
            raise ValueError(f"{role} prefix is incompatible with the vector index contract")
        prefix = expected_prefix
        dimension = contract.dimension
        revision, code_revision = contract.revision, contract.code_revision
        code_repository = contract.code_repository
        trust_remote_code = contract.trust_remote_code
        task, prompt_name = role_settings["task"], role_settings["prompt_name"]
        max_length = contract.max_length
        long_input_strategy = contract.long_input_strategy
        if backend == "openai" and max_length is not None:
            max_input_tokens = max_length
    if long_input_strategy not in {"error", "right_truncate"}:
        raise ValueError("long input strategy must be error or right_truncate")
    prepared = [prefix + text for text in texts]
    key, cache_configuration = _cache_key(
        texts, backend=backend, model_name=model_name, prefix=prefix, dimension=dimension,
        max_input_tokens=max_input_tokens, long_input_strategy=long_input_strategy,
        revision=revision, code_revision=code_revision, code_repository=code_repository,
        role=role, task=task,
        prompt_name=prompt_name, max_length=max_length,
        trust_remote_code=trust_remote_code,
        cpu_attention_backend=cpu_attention_backend,
    )
    array_path = Path(cache_dir) / f"{key}.npy" if cache_dir else None
    metadata_path = Path(cache_dir) / f"{key}.json" if cache_dir else None
    if array_path and metadata_path and array_path.exists() and metadata_path.exists():
        cached_metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
        if cached_metadata.get("configuration") != cache_configuration:
            raise RuntimeError("embedding cache metadata does not match its key")
        result = np.asarray(np.load(array_path), dtype=np.float32)
        if result.ndim != 2 or result.shape[0] != len(texts) or (dimension and result.shape[1] != dimension):
            raise RuntimeError("embedding cache array does not match its metadata")
        if not np.isfinite(result).all():
            raise RuntimeError("embedding cache contains non-finite values")
        if telemetry is not None:
            telemetry.update({
                "cache_hit": True,
                "cache_key": key,
                "api_requests_current": 0,
                "input_tokens_current": 0,
                "total_tokens_current": 0,
                "api_usage_reused": dict(cached_metadata.get("api_usage") or {}),
                "long_input": {
                    key: value for key, value in dict(cached_metadata.get("api_usage") or {}).items()
                    if key in {"long_input_strategy", "max_input_tokens", "truncated_inputs",
                               "max_tokens_before", "max_tokens_after"}
                },
            })
        return result

    api_usage = {"requests": 0, "input_tokens": 0, "total_tokens": 0}
    if backend == "sentence-transformers":
        result, api_usage = encode_e5(
            prepared,
            model_name=model_name,
            batch_size=batch_size,
            device=device,
            dimension=dimension,
            revision=revision, code_revision=code_revision,
            code_repository=code_repository,
            trust_remote_code=trust_remote_code, task=task,
            prompt_name=prompt_name, max_length=max_length,
            long_input_strategy=long_input_strategy,
            cpu_attention_backend=cpu_attention_backend,
        )
    elif backend == "openai":
        result, api_usage = encode_openai(
            prepared,
            model_name=model_name,
            batch_size=batch_size,
            api_key_env=openai_api_key_env,
            env_file=env_file,
            dimension=dimension,
            max_input_tokens=max_input_tokens,
            max_batch_tokens=max_batch_tokens,
            max_retries=max_retries,
            retry_base_seconds=retry_base_seconds,
            long_input_strategy=long_input_strategy,
        )
    else:
        raise ValueError("dense backend must be sentence-transformers or openai")

    if not np.isfinite(result).all():
        raise RuntimeError("embedding model returned non-finite values")
    if array_path and metadata_path:
        _write_cache(array_path, metadata_path, result, {
            "version": 1,
            "configuration": cache_configuration,
            "shape": list(result.shape),
            "created_at": datetime.now(timezone.utc).isoformat(),
            "api_usage": api_usage,
        })
    if telemetry is not None:
        telemetry.update({
            "cache_hit": False,
            "cache_key": key,
            "api_requests_current": api_usage["requests"],
            "input_tokens_current": api_usage["input_tokens"],
            "total_tokens_current": api_usage["total_tokens"],
            "api_usage_reused": {},
            "long_input": {
                key: value for key, value in api_usage.items()
                if key in {"long_input_strategy", "max_input_tokens", "truncated_inputs",
                           "max_tokens_before", "max_tokens_after"}
            },
        })
    return result


def create_vector_store(
    dataset: RetrievalDataset,
    *,
    model_name: str,
    batch_size: int,
    document_prefix: str = "",
    device: Optional[str] = None,
    backend: str = "sentence-transformers",
    openai_api_key_env: str = "OPENAI_API_KEY",
    env_file: Optional[str] = ".env",
    cache_dir: Optional[str] = None,
    dimension: Optional[int] = None,
    max_input_tokens: int = 8192,
    max_batch_tokens: int = 300_000,
    max_retries: int = 3,
    long_input_strategy: str = "error",
    preset: Optional[str] = None,
    revision: Optional[str] = None,
    code_revision: Optional[str] = None,
    max_length: Optional[int] = None,
    contract: Optional[EmbeddingContract] = None,
) -> VectorStore:
    contract = contract or resolve_embedding_contract(
        preset=preset, backend=backend, model_id=model_name,
        revision=revision, code_revision=code_revision, dimension=dimension,
        max_length=max_length,
        long_input_strategy=long_input_strategy,
        document_prefix=document_prefix,
    )
    telemetry: Dict[str, object] = {}
    embeddings = encode_texts(
        dataset.contexts,
        model_name=model_name,
        batch_size=batch_size,
        prefix=document_prefix,
        device=device,
        backend=backend,
        openai_api_key_env=openai_api_key_env,
        env_file=env_file,
        cache_dir=cache_dir,
        dimension=dimension,
        max_input_tokens=max_input_tokens,
        max_batch_tokens=max_batch_tokens,
        max_retries=max_retries,
        long_input_strategy=long_input_strategy,
        telemetry=telemetry,
        contract=contract, role="document",
    )
    fingerprints = dataset_fingerprints(dataset)
    return VectorStore(
        dataset=dataset,
        embeddings=embeddings,
        metadata={
            "backend": "numpy-cosine",
            "dense_backend": contract.backend,
            "model_name": contract.model_id,
            "document_prefix": contract.document_prefix,
            "embedding_contract": contract.to_dict(),
            "openai_api_key_env": openai_api_key_env if contract.backend == "openai" else None,
            "dimension": int(embeddings.shape[1]),
            "embedding_dimension": contract.dimension,
            "openai_max_input_tokens": max_input_tokens if contract.backend == "openai" else None,
            "openai_long_input_strategy": contract.long_input_strategy if contract.backend == "openai" else None,
            "num_documents": len(dataset.contexts),
            **fingerprints,
            "embedding_cache": telemetry,
            "created_at": datetime.now(timezone.utc).isoformat(),
        },
    )


def save_vector_store(
    store: VectorStore,
    output_dir: str,
    *,
    dataset_metadata: Optional[Dict[str, object]] = None,
) -> None:
    """Write a self-contained vector database directory.

    Layout:
      manifest.json       human-readable index contract
      dataset.json.gz     corpus, query set and qrels used by the benchmark
      embeddings.npy      L2-normalized document vectors
    """
    destination = Path(output_dir)
    destination.mkdir(parents=True, exist_ok=True)
    _validate_store(store)
    save_dataset(store.dataset, str(destination / "dataset.json.gz"), metadata=dataset_metadata)
    np.save(destination / "embeddings.npy", store.embeddings)
    version = 2 if store.metadata.get("embedding_contract") else 1
    manifest = {**store.metadata, "version": version, "dataset_metadata": dataset_metadata or {}}
    (destination / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")


def load_vector_store(index_dir: str) -> VectorStore:
    source = Path(index_dir)
    manifest = json.loads((source / "manifest.json").read_text(encoding="utf-8"))
    if manifest.get("version") not in {1, 2}:
        raise ValueError("unsupported vector store version")
    dataset, _ = load_prepared_dataset(str(source / "dataset.json.gz"))
    embeddings = np.load(source / "embeddings.npy")
    store = VectorStore(dataset=dataset, embeddings=np.asarray(embeddings, dtype=np.float32), metadata=dict(manifest))
    # Validate the contract while preserving the original v1 manifest in memory.
    contract_from_manifest(store.metadata)
    _validate_store(store)
    return store


def _validate_store(store: VectorStore) -> None:
    if store.embeddings.ndim != 2 or store.embeddings.shape[0] != len(store.dataset.contexts):
        raise ValueError("vector store embeddings do not match its corpus")
    if not np.isfinite(store.embeddings).all():
        raise ValueError("vector store contains non-finite embeddings")
    dimension = store.metadata.get("dimension")
    if dimension is not None and int(dimension) != store.embeddings.shape[1]:
        raise ValueError("vector store dimension does not match its manifest")
    expected = dataset_fingerprints(store.dataset)
    for name, value in expected.items():
        recorded = store.metadata.get(name)
        if recorded is not None and recorded != value:
            raise ValueError(f"vector store {name} does not match its dataset")


def compatible_doc_mapping(primary: VectorStore, secondary: VectorStore) -> List[int]:
    """Validate two independent spaces and map primary columns to secondary columns."""
    primary_identity = dataset_fingerprints(primary.dataset)
    secondary_identity = dataset_fingerprints(secondary.dataset)
    if primary_identity != secondary_identity:
        raise ValueError("vector indexes do not describe the same corpus, queries and qrels")
    secondary_positions = {doc_id: index for index, doc_id in enumerate(secondary.dataset.doc_ids)}
    if len(secondary_positions) != len(secondary.dataset.doc_ids):
        raise ValueError("secondary vector index contains duplicate doc_id values")
    try:
        mapping = [secondary_positions[doc_id] for doc_id in primary.dataset.doc_ids]
    except KeyError as exc:
        raise ValueError(f"secondary vector index is missing doc_id {exc.args[0]!r}") from None
    for primary_position, secondary_position in enumerate(mapping):
        if primary.dataset.contexts[primary_position] != secondary.dataset.contexts[secondary_position]:
            raise ValueError("vector indexes map the same doc_id to different content")
    return mapping

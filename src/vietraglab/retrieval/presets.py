"""Central embedding contracts for supported retrieval models."""

from __future__ import annotations

from dataclasses import asdict, dataclass, replace
from typing import Any, Mapping, Optional


@dataclass(frozen=True)
class EmbeddingContract:
    """Every setting that can change the resulting embedding space."""

    preset: str
    backend: str
    model_id: str
    revision: Optional[str] = None
    code_repository: Optional[str] = None
    code_revision: Optional[str] = None
    trust_remote_code: bool = False
    dimension: Optional[int] = None
    normalize: bool = True
    query_prefix: str = ""
    document_prefix: str = ""
    query_task: Optional[str] = None
    document_task: Optional[str] = None
    query_prompt_name: Optional[str] = None
    document_prompt_name: Optional[str] = None
    max_length: Optional[int] = None
    model_max_length: Optional[int] = None
    long_input_strategy: str = "error"

    def for_role(self, role: str) -> dict[str, Any]:
        if role not in {"query", "document"}:
            raise ValueError("embedding role must be query or document")
        return {
            "role": role,
            "prefix": getattr(self, f"{role}_prefix"),
            "task": getattr(self, f"{role}_task"),
            "prompt_name": getattr(self, f"{role}_prompt_name"),
        }

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


# Revisions are pinned so a benchmark never silently changes model or custom code.
PRESETS: dict[str, EmbeddingContract] = {
    "e5": EmbeddingContract(
        preset="e5", backend="sentence-transformers",
        model_id="intfloat/multilingual-e5-large",
        query_prefix="query: ", document_prefix="passage: ",
    ),
    "openai": EmbeddingContract(
        preset="openai", backend="openai", model_id="text-embedding-3-large",
        dimension=3072, max_length=8192,
    ),
    "aiteamvn": EmbeddingContract(
        preset="aiteamvn", backend="sentence-transformers",
        model_id="AITeamVN/Vietnamese_Embedding_v2",
        revision="18b44161e041bf1d3a333ab5144b5b7b93f914d2",
        dimension=1024, max_length=2048, model_max_length=8192,
    ),
    "jina": EmbeddingContract(
        preset="jina", backend="sentence-transformers",
        model_id="jinaai/jina-embeddings-v3",
        revision="ab036b023d30b4d1138c4c3bfa9f0c445ab455d6",
        code_repository="jinaai/xlm-roberta-flash-implementation",
        code_revision="bd55a5ec8e6c0fb1d6c26efb4b6a4a74ce8a88d3",
        trust_remote_code=True, dimension=1024, max_length=8192,
        model_max_length=8192,
        query_task="retrieval.query", document_task="retrieval.passage",
        query_prompt_name="retrieval.query", document_prompt_name="retrieval.passage",
    ),
}


def resolve_embedding_contract(
    *, preset: Optional[str] = None, backend: Optional[str] = None,
    model_id: Optional[str] = None, revision: Optional[str] = None,
    code_revision: Optional[str] = None, dimension: Optional[int] = None,
    max_length: Optional[int] = None, long_input_strategy: Optional[str] = None,
    query_prefix: Optional[str] = None, document_prefix: Optional[str] = None,
) -> EmbeddingContract:
    """Resolve a preset plus explicit, reproducible overrides."""
    if preset:
        if preset not in PRESETS:
            raise ValueError(f"unknown embedding preset {preset!r}; choose from {sorted(PRESETS)}")
        contract = PRESETS[preset]
        if backend is not None and backend != contract.backend:
            raise ValueError(f"preset {preset!r} requires backend {contract.backend!r}")
        if model_id is not None and model_id != contract.model_id:
            raise ValueError(f"preset {preset!r} requires model {contract.model_id!r}")
    else:
        if not model_id:
            raise ValueError("embedding model is required when no preset is selected")
        selected_backend = backend or "sentence-transformers"
        contract = EmbeddingContract(
            preset="custom", backend=selected_backend, model_id=model_id,
        )
    updates = {
        "revision": revision, "code_revision": code_revision,
        "dimension": dimension, "max_length": max_length,
        "long_input_strategy": long_input_strategy,
        "query_prefix": query_prefix, "document_prefix": document_prefix,
    }
    contract = replace(contract, **{key: value for key, value in updates.items() if value is not None})
    if contract.dimension is not None and contract.dimension <= 0:
        raise ValueError("embedding dimension must be positive")
    if contract.max_length is not None and contract.max_length <= 0:
        raise ValueError("embedding max length must be positive")
    if contract.model_max_length is not None and contract.max_length is not None \
            and contract.max_length > contract.model_max_length:
        raise ValueError(
            f"configured max length {contract.max_length} exceeds model limit {contract.model_max_length}"
        )
    if contract.long_input_strategy not in {"error", "right_truncate"}:
        raise ValueError("long input strategy must be error or right_truncate")
    return contract


def contract_from_manifest(metadata: Mapping[str, Any]) -> EmbeddingContract:
    """Read v2 contracts and give v1 indexes deterministic legacy defaults."""
    raw = metadata.get("embedding_contract")
    if isinstance(raw, Mapping):
        fields = EmbeddingContract.__dataclass_fields__
        return EmbeddingContract(**{key: raw.get(key) for key in fields})
    backend = str(metadata.get("dense_backend") or "sentence-transformers")
    model_id = str(metadata.get("model_name") or "")
    if not model_id:
        raise ValueError("vector store manifest has no model_name")
    return EmbeddingContract(
        preset="legacy", backend=backend, model_id=model_id,
        dimension=(int(metadata["embedding_dimension"])
                   if metadata.get("embedding_dimension") is not None else None),
        document_prefix=str(metadata.get("document_prefix") or ""),
        max_length=(int(metadata["openai_max_input_tokens"])
                    if metadata.get("openai_max_input_tokens") else None),
        long_input_strategy=str(metadata.get("openai_long_input_strategy") or "error"),
    )

"""Common interface and lifecycle helpers for reranking backends."""

from __future__ import annotations

import gc
from typing import Any, Protocol, Sequence, runtime_checkable


@runtime_checkable
class DocumentReranker(Protocol):
    backend: str
    model: str

    def score_documents(self, query: str, documents: Sequence[str]) -> list[float]: ...

    def metadata(self) -> dict[str, Any]: ...

    def close(self) -> None: ...


def release_model_resources(reranker: object | None) -> None:
    """Release one local scorer before the benchmark loads a different model."""
    if reranker is not None:
        close = getattr(reranker, "close", None)
        if callable(close):
            close()
    gc.collect()
    try:
        import torch
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
    except ImportError:
        pass

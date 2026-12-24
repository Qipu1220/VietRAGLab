"""Validated construction of reranker backends."""

from __future__ import annotations

from typing import Any, Callable

from .cohere import RoundRobinCohereReranker, load_api_key, load_api_keys
from .nemotron import DEFAULT_MODEL as NEMOTRON_MODEL
from .nemotron import NemotronReranker
from .qwen3 import DEFAULT_MODEL as QWEN3_MODEL
from .qwen3 import Qwen3Reranker

DEFAULT_MODELS = {"cohere": "rerank-v4.0-pro", "nemotron": NEMOTRON_MODEL, "qwen3": QWEN3_MODEL}
EXPERIMENT_LABELS = {"cohere": "cohere", "nemotron": "nemotron_rerank_1b",
                     "qwen3": "qwen3_reranker_0_6b"}


def create_reranker(*, backend: str, model: str | None = None, revision: str | None = None,
                    device: str | None = None, dtype: str = "auto", batch_size: int = 8,
                    max_length: int = 8192, instruction: str | None = None,
                    api_key_env: str | None = None, api_keys_file: str | None = None,
                    env_file: str | None = ".env", on_event: Callable | None = None,
                    **retry_options: Any) -> tuple[Any, dict[str, Any]]:
    if backend not in DEFAULT_MODELS:
        raise ValueError("backend must be cohere, nemotron or qwen3")
    selected = model or DEFAULT_MODELS[backend]
    if backend == "cohere":
        keys = ([load_api_key(env_name=api_key_env, env_file=env_file)] if api_key_env else
                load_api_keys(api_keys_file or "secrets/cohere.txt"))
        scorer = RoundRobinCohereReranker(
            api_keys=keys, model=selected, on_event=on_event, **retry_options,
        )
        metadata = {"backend": backend, "name": EXPERIMENT_LABELS[backend], "model": selected,
                    "key_count": len(keys), "key_strategy": "single_key" if len(keys) == 1 else "round_robin_per_query",
                    "max_length": None, "truncation": "Cohere API/window policy"}
        return scorer, metadata
    common = dict(model=selected, revision=revision, device=device, dtype=dtype,
                  batch_size=batch_size, max_length=max_length)
    if backend == "qwen3":
        scorer = Qwen3Reranker(**common, **({"instruction": instruction} if instruction is not None else {}))
    else:
        scorer = NemotronReranker(**common)
    return scorer, scorer.metadata()

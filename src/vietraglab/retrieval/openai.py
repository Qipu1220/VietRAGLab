"""OpenAI dense embedding backend with bounded batching and retries."""

from __future__ import annotations

import os
import time
from pathlib import Path
from typing import Dict, List, Optional, Sequence

import numpy as np

from ..observability import log_event


def load_api_key(*, env_name: str, env_file: Optional[str]) -> str:
    """Load a named OpenAI key without exposing it in logs or artifacts."""
    value = os.environ.get(env_name)
    if value:
        return value.strip()
    if env_file:
        source = Path(env_file)
        if source.exists():
            for raw_line in source.read_text(encoding="utf-8").splitlines():
                line = raw_line.strip()
                if not line or line.startswith("#"):
                    continue
                if line.startswith("export "):
                    line = line[7:].lstrip()
                if "=" not in line:
                    continue
                name, candidate = line.split("=", 1)
                if name.strip() == env_name:
                    return candidate.strip().strip('"').strip("'")
    raise RuntimeError(
        f"OpenAI API key {env_name!r} was not found in the environment or {env_file!r}"
    )


def token_count(text: str, model_name: str) -> int:
    """Count tokens when tiktoken is available, otherwise use a safe upper bound."""
    try:
        import tiktoken
    except ImportError:
        return len(text.encode("utf-8"))
    try:
        encoding = tiktoken.encoding_for_model(model_name)
    except KeyError:
        encoding = tiktoken.get_encoding("cl100k_base")
    return len(encoding.encode(text))


def truncate_right(text: str, *, model_name: str, max_tokens: int) -> tuple[str, int]:
    """Right-truncate one OpenAI embedding input using the model tokenizer."""
    if max_tokens <= 0:
        raise ValueError("right truncation requires a positive token limit")
    try:
        import tiktoken
    except ImportError as exc:
        raise RuntimeError(
            "right_truncate requires tiktoken so the OpenAI token limit is exact"
        ) from exc
    try:
        encoding = tiktoken.encoding_for_model(model_name)
    except KeyError:
        encoding = tiktoken.get_encoding("cl100k_base")
    token_ids = encoding.encode(text)
    if len(token_ids) <= max_tokens:
        return text, len(token_ids)
    end = max_tokens
    while end > 0:
        # A token boundary may split a UTF-8 character. Replacing its incomplete
        # bytes can invent a character and even exceed the original token cap.
        truncated = encoding.decode(token_ids[:end], errors="ignore")
        if not truncated:
            break
        count = len(encoding.encode(truncated))
        if count <= max_tokens:
            return truncated, count
        end -= max(1, count - max_tokens)
    raise ValueError("right truncation produced an empty embedding input")


def is_transient_error(exc: Exception) -> bool:
    status = getattr(exc, "status_code", None)
    if status == 429 or isinstance(status, int) and status >= 500:
        return True
    return exc.__class__.__name__ in {
        "APIConnectionError", "APITimeoutError", "InternalServerError", "RateLimitError",
    }


def batches(
    token_counts: List[int], *, batch_size: int, max_batch_tokens: int
) -> List[tuple[int, int]]:
    result: List[tuple[int, int]] = []
    start = 0
    while start < len(token_counts):
        end, tokens = start, 0
        while end < len(token_counts) and end - start < min(batch_size, 2048):
            candidate = token_counts[end]
            if tokens + candidate > max_batch_tokens:
                break
            tokens += candidate
            end += 1
        if end == start:
            raise ValueError("one embedding input exceeds the configured batch token limit")
        result.append((start, end))
        start = end
    return result


def _usage_value(usage: object, name: str) -> int:
    value = usage.get(name, 0) if isinstance(usage, dict) else getattr(usage, name, 0)
    return int(value or 0)


def encode_openai(
    texts: Sequence[str],
    *,
    model_name: str,
    batch_size: int,
    api_key_env: str,
    env_file: Optional[str],
    dimension: Optional[int],
    max_input_tokens: int,
    max_batch_tokens: int,
    max_retries: int,
    retry_base_seconds: float,
    long_input_strategy: str = "error",
) -> tuple[np.ndarray, dict[str, object]]:
    """Encode already-prefixed text and return normalized vectors plus API usage."""
    if long_input_strategy not in {"error", "right_truncate"}:
        raise ValueError("OpenAI long input strategy must be error or right_truncate")
    prepared = list(texts)
    token_counts_before = [token_count(text, model_name) for text in prepared]
    oversized = [
        index for index, count in enumerate(token_counts_before) if count > max_input_tokens
    ]
    if oversized:
        index = oversized[0]
        if long_input_strategy == "error":
            raise ValueError(
                f"embedding input at position {index} has {token_counts_before[index]} tokens, "
                f"exceeding configured limit {max_input_tokens}; input was not truncated"
            )
        token_counts = list(token_counts_before)
        for position in oversized:
            prepared[position], token_counts[position] = truncate_right(
                prepared[position], model_name=model_name, max_tokens=max_input_tokens
            )
            if token_counts[position] > max_input_tokens:
                raise RuntimeError("right-truncated embedding input still exceeds the token limit")
        log_event(
            "embedding.openai.inputs_truncated",
            strategy=long_input_strategy,
            truncated_inputs=len(oversized),
            max_input_tokens=max_input_tokens,
            max_tokens_before=max(token_counts_before),
            max_tokens_after=max(token_counts),
        )
    else:
        token_counts = token_counts_before
    request_batches = batches(
        token_counts, batch_size=batch_size, max_batch_tokens=max_batch_tokens
    )
    try:
        from openai import OpenAI
    except ImportError as exc:
        raise RuntimeError("OpenAI embeddings require: uv sync --extra openai") from exc
    client = OpenAI(api_key=load_api_key(env_name=api_key_env, env_file=env_file))
    collected: List[List[float]] = []
    usage: dict[str, object] = {
        "requests": 0,
        "input_tokens": 0,
        "total_tokens": 0,
        "long_input_strategy": long_input_strategy,
        "max_input_tokens": max_input_tokens,
        "truncated_inputs": len(oversized) if long_input_strategy == "right_truncate" else 0,
        "max_tokens_before": max(token_counts_before, default=0),
        "max_tokens_after": max(token_counts, default=0),
    }
    for start, end in request_batches:
        request: Dict[str, object] = {"model": model_name, "input": prepared[start:end]}
        if dimension is not None:
            request["dimensions"] = dimension
        for attempt in range(max_retries + 1):
            try:
                response = client.embeddings.create(**request)
                break
            except Exception as exc:
                if attempt >= max_retries or not is_transient_error(exc):
                    raise RuntimeError(
                        f"OpenAI embedding request failed after {attempt + 1} attempt(s)"
                    ) from exc
                log_event(
                    "embedding.openai.retry", level="WARNING", batch_start=start,
                    batch_size=end - start, attempt=attempt + 1,
                    error_type=exc.__class__.__name__,
                )
                time.sleep(retry_base_seconds * (2 ** attempt))
        batch_vectors: List[Optional[List[float]]] = [None] * (end - start)
        for item in response.data:
            position = int(item.index)
            if position < 0 or position >= len(batch_vectors) or batch_vectors[position] is not None:
                raise RuntimeError("OpenAI returned invalid embedding indexes")
            batch_vectors[position] = item.embedding
        if any(vector is None for vector in batch_vectors):
            raise RuntimeError("OpenAI did not return an embedding for every input")
        collected.extend(vector for vector in batch_vectors if vector is not None)
        usage["requests"] = int(usage["requests"]) + 1
        usage["input_tokens"] = int(usage["input_tokens"]) + _usage_value(
            getattr(response, "usage", {}), "prompt_tokens"
        )
        usage["total_tokens"] = int(usage["total_tokens"]) + _usage_value(
            getattr(response, "usage", {}), "total_tokens"
        )
        log_event(
            "embedding.openai.batch_succeeded", batch_start=start,
            batch_size=end - start, request_number=usage["requests"],
        )
    result = np.asarray(collected, dtype=np.float32)
    if result.ndim != 2 or result.shape[0] != len(texts):
        raise RuntimeError("OpenAI returned an invalid embedding matrix")
    if dimension is not None and result.shape[1] != dimension:
        raise RuntimeError(f"OpenAI returned dimension {result.shape[1]}, expected {dimension}")
    norms = np.linalg.norm(result, axis=1, keepdims=True)
    if np.any(norms <= 1e-12):
        raise RuntimeError("embedding model returned a zero vector")
    return result / norms, usage

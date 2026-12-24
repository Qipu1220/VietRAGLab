"""Cohere Rerank v4 client with quota-aware key rotation."""

from __future__ import annotations

import os
import time
from pathlib import Path
from typing import Callable, Sequence

import numpy as np

RerankEventFunction = Callable[[str, dict[str, object]], None]


def _is_rate_limit_error(error: BaseException) -> bool:
    return getattr(error, "status_code", None) == 429


def _is_transient_error(error: BaseException) -> bool:
    """Recognize retryable transport and server failures through wrapped causes."""
    current: BaseException | None = error
    seen: set[int] = set()
    retryable_names = {
        "APIConnectionError", "APITimeoutError", "ConnectError", "ConnectTimeout",
        "ConnectionNotAvailable", "InternalServerError", "NetworkError",
        "ProtocolError", "ReadError", "ReadTimeout", "RemoteProtocolError",
        "ServerError", "TimeoutException", "WriteError", "WriteTimeout",
    }
    while current is not None and id(current) not in seen:
        seen.add(id(current))
        status = getattr(current, "status_code", None)
        if status in {408, 409, 425} or isinstance(status, int) and status >= 500:
            return True
        if current.__class__.__name__ in retryable_names:
            return True
        current = current.__cause__ or current.__context__
    return False


def _retry_after_seconds(error: BaseException) -> float:
    headers = getattr(error, "headers", None)
    if not isinstance(headers, dict):
        return 0.0
    value = headers.get("retry-after") or headers.get("Retry-After")
    try:
        return max(0.0, float(value))
    except (TypeError, ValueError):
        return 0.0


def load_api_key(*, env_name: str, env_file: str | None) -> str:
    """Read one named API key without logging its value."""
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
        f"Cohere API key {env_name!r} was not found. "
        f"Set it in the environment or in {env_file!r}."
    )


def load_api_keys(path: str) -> list[str]:
    """Read one key per line; ignore blanks and deduplicate in file order."""
    source = Path(path)
    try:
        lines = source.read_text(encoding="utf-8-sig").splitlines()
    except OSError:
        raise RuntimeError(f"Cannot read Cohere key file {path!r}") from None
    keys = list(dict.fromkeys(line.strip() for line in lines if line.strip()))
    if not keys:
        raise ValueError(f"Cohere key file {path!r} contains no keys; add one key per line")
    return keys


class CohereReranker:
    """One-query-per-request adapter for Cohere's v2 Rerank endpoint."""

    backend = "cohere"
    experiment_label = "cohere"

    def __init__(self, *, api_key: str, model: str) -> None:
        try:
            import cohere
        except ImportError as exc:
            raise RuntimeError("Cohere reranking requires: uv sync --extra rerank") from exc
        self._client = cohere.ClientV2(api_key=api_key)
        self.model = model

    def score_documents(self, query: str, documents: Sequence[str]) -> list[float]:
        if not documents:
            return []
        response = self._client.rerank(
            model=self.model,
            query=query,
            documents=list(documents),
            top_n=len(documents),
        )
        scores = np.full(len(documents), np.nan, dtype=float)
        for result in response.results:
            scores[int(result.index)] = float(result.relevance_score)
        if not np.isfinite(scores).all():
            raise RuntimeError("Cohere did not return a score for every candidate document")
        return scores.tolist()

    def metadata(self) -> dict[str, object]:
        return {
            "backend": self.backend,
            "name": self.experiment_label,
            "model": self.model,
            "max_length": None,
            "truncation": "Cohere API/window policy",
            "score_method": "Cohere relevance_score",
        }

    def close(self) -> None:
        close = getattr(self._client, "close", None)
        if callable(close):
            close()


class RoundRobinCohereReranker:
    """Round-robin keys with per-key cooldown and bounded HTTP 429 retries."""

    backend = "cohere"
    experiment_label = "cohere"

    def __init__(
        self,
        *,
        api_keys: Sequence[str],
        model: str,
        max_rate_limit_retries: int = 60,
        max_transient_retries: int = 8,
        rate_limit_backoff_seconds: float = 30.0,
        rate_limit_max_backoff_seconds: float = 300.0,
        on_event: RerankEventFunction | None = None,
        clock: Callable[[], float] = time.monotonic,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        if not api_keys or any(not key.strip() for key in api_keys):
            raise ValueError("round-robin reranking requires non-empty API keys")
        if max_rate_limit_retries < 0 or max_transient_retries < 0:
            raise ValueError("retry limits must be non-negative")
        if rate_limit_backoff_seconds <= 0 or rate_limit_max_backoff_seconds <= 0:
            raise ValueError("rate-limit backoff values must be positive")
        self._rerankers = [CohereReranker(api_key=key, model=model) for key in api_keys]
        self._next = 0
        self._cooldown_until = [0.0] * len(self._rerankers)
        self._max_rate_limit_retries = max_rate_limit_retries
        self._max_transient_retries = max_transient_retries
        self._backoff_seconds = rate_limit_backoff_seconds
        self._max_backoff_seconds = rate_limit_max_backoff_seconds
        self._on_event = on_event
        self._clock = clock
        self._sleep = sleep
        self.model = model

    @property
    def key_count(self) -> int:
        return len(self._rerankers)

    @property
    def next_key_slot(self) -> int:
        """One-based slot assigned to the next non-empty query; never exposes a key."""
        now = self._clock()
        for offset in range(self.key_count):
            index = (self._next + offset) % self.key_count
            if self._cooldown_until[index] <= now:
                return index + 1
        return self._next + 1

    def _emit(self, event: str, **fields: object) -> None:
        if self._on_event is not None:
            self._on_event(event, fields)

    def _next_available(self, query: str) -> int:
        while True:
            now = self._clock()
            for offset in range(self.key_count):
                index = (self._next + offset) % self.key_count
                if self._cooldown_until[index] <= now:
                    self._next = (index + 1) % self.key_count
                    return index
            wait_seconds = max(0.0, min(self._cooldown_until) - now)
            self._emit(
                "cooldown_wait",
                query=query,
                wait_seconds=wait_seconds,
                cooling_key_count=self.key_count,
                key_count=self.key_count,
            )
            self._sleep(wait_seconds)

    def score_documents(self, query: str, documents: Sequence[str]) -> list[float]:
        if not documents:
            return []
        rate_limit_retries = 0
        transient_retries = 0
        while True:
            index = self._next_available(query)
            attempt = rate_limit_retries + transient_retries + 1
            self._emit(
                "attempt",
                query=query,
                key_slot=index + 1,
                key_count=self.key_count,
                attempt=attempt,
                document_count=len(documents),
            )
            try:
                result = self._rerankers[index].score_documents(query, documents)
            except Exception as error:
                rate_limited = _is_rate_limit_error(error)
                transient = _is_transient_error(error)
                if not rate_limited and not transient:
                    raise
                if rate_limited and rate_limit_retries >= self._max_rate_limit_retries:
                    self._emit(
                        "rate_limit_exhausted",
                        query=query,
                        key_slot=index + 1,
                        key_count=self.key_count,
                        attempt=attempt,
                        max_rate_limit_retries=self._max_rate_limit_retries,
                    )
                    raise
                if transient and transient_retries >= self._max_transient_retries:
                    self._emit(
                        "transient_exhausted", query=query, key_slot=index + 1,
                        key_count=self.key_count, attempt=attempt,
                        max_transient_retries=self._max_transient_retries,
                        error_type=error.__class__.__name__,
                    )
                    raise
                if transient and not rate_limited:
                    delay = min(2.0 * (2 ** transient_retries), 30.0)
                    self._cooldown_until[index] = self._clock() + delay
                    transient_retries += 1
                    self._emit(
                        "transient_error", query=query, key_slot=index + 1,
                        key_count=self.key_count, attempt=attempt,
                        cooldown_seconds=delay, next_retry=transient_retries + 1,
                        error_type=error.__class__.__name__,
                    )
                    continue
                delay = min(
                    self._backoff_seconds * (2 ** rate_limit_retries),
                    self._max_backoff_seconds,
                )
                delay = max(delay, _retry_after_seconds(error))
                self._cooldown_until[index] = self._clock() + delay
                rate_limit_retries += 1
                self._emit(
                    "rate_limited",
                    query=query,
                    key_slot=index + 1,
                    key_count=self.key_count,
                    attempt=attempt,
                    cooldown_seconds=delay,
                    next_retry=rate_limit_retries + 1,
                )
                continue
            self._emit(
                "succeeded",
                query=query,
                key_slot=index + 1,
                key_count=self.key_count,
                attempt=attempt,
                rate_limit_retries=rate_limit_retries,
                transient_retries=transient_retries,
            )
            return [float(score) for score in result]

    def metadata(self) -> dict[str, object]:
        return {
            "backend": self.backend,
            "name": self.experiment_label,
            "model": self.model,
            "key_count": self.key_count,
            "key_strategy": "single_key" if self.key_count == 1 else "round_robin_per_query",
            "max_length": None,
            "truncation": "Cohere API/window policy",
            "score_method": "Cohere relevance_score",
        }

    def close(self) -> None:
        for reranker in self._rerankers:
            reranker.close()


__all__ = ["CohereReranker", "RoundRobinCohereReranker", "load_api_key", "load_api_keys"]

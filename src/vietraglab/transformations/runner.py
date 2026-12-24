"""Shared extraction/anchor runner with cache, retry and resume support."""

from __future__ import annotations

import json
import os
import random
import re
import sqlite3
import threading
import time
from concurrent.futures import Future, ThreadPoolExecutor
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable, Protocol

from .models import ExtractionUnit, GroundedAnchor, SourceDocument, TransformationResult, stable_hash
from .profiles import DatasetProfile, render_system_prompt
from .tokenizer import TokenCounter
from .validation import canonicalize_payload, evidence_span_catalog


class LLMClient(Protocol):
    model: str

    def complete(self, *, system_prompt: str, user_input: str, schema: dict[str, Any]) -> Any:
        ...


class MockLLMClient:
    """Offline deterministic client used by tests and the local smoke command."""

    model = "mock-grounded-v1"
    last_usage: dict[str, int] = {}

    def complete(self, *, system_prompt: str, user_input: str, schema: dict[str, Any]) -> Any:
        request = json.loads(user_input)
        text = str(request["source"]["text"])
        if not text.strip():
            raise ValueError("mock client received empty source")
        return {
            "source_id": request["source"]["source_id"],
            "units": [{
                "text": text,
                "context": "",
                "context_evidence": [],
                "evidence": [{"field": "text", "start": 0, "end": len(text)}],
                "anchors": [{"text": "Nội dung chính trong nguồn này là gì?", "evidence": [{"field": "text", "start": 0, "end": len(text)}]}],
            }],
        }


class OpenAIJSONClient:
    """Small optional adapter; importing the OpenAI SDK is deferred until use."""

    def __init__(self, model: str, *, api_key: str | None = None, api_key_env: str = "OPENAI_API_KEY", env_file: str | None = ".env", **settings: Any) -> None:
        try:
            from openai import OpenAI  # type: ignore
        except ImportError as exc:
            raise RuntimeError("openai is required for --llm-backend openai") from exc
        self.model = model
        self.settings = settings
        resolved_key = api_key or os.environ.get(api_key_env)
        if not resolved_key and env_file:
            path = Path(env_file)
            if path.exists():
                for raw_line in path.read_text(encoding="utf-8").splitlines():
                    line = raw_line.strip()
                    if line.startswith("export "):
                        line = line[7:].lstrip()
                    if not line or line.startswith("#") or "=" not in line:
                        continue
                    name, value = line.split("=", 1)
                    if name.strip() == api_key_env:
                        resolved_key = value.strip().strip('"').strip("'")
                        break
        self.client = OpenAI(api_key=resolved_key) if resolved_key else OpenAI()
        # One adapter is shared by realtime workers.  Keep usage per thread so
        # a fast request cannot overwrite the counters of another request
        # before the runner records them.
        self._local = threading.local()

    @property
    def last_usage(self) -> dict[str, int]:
        return getattr(self._local, "last_usage", {})

    def complete(self, *, system_prompt: str, user_input: str, schema: dict[str, Any]) -> Any:
        response = self.client.responses.create(
            model=self.model,
            input=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_input},
            ],
            text={"format": {"type": "json_schema", "name": "grounded_transformation", "strict": True, "schema": schema}},
            **self.settings,
        )
        output = getattr(response, "output_text", None)
        if not output:
            raise ValueError("LLM returned no structured output")
        usage = getattr(response, "usage", None)
        if usage is not None:
            if hasattr(usage, "model_dump"):
                usage = usage.model_dump()
            elif hasattr(usage, "dict"):
                usage = usage.dict()
            self._local.last_usage = {
                "input_tokens": int(getattr(usage, "input_tokens", usage.get("input_tokens", 0) if isinstance(usage, dict) else 0) or 0),
                "output_tokens": int(getattr(usage, "output_tokens", usage.get("output_tokens", 0) if isinstance(usage, dict) else 0) or 0),
                "total_tokens": int(getattr(usage, "total_tokens", usage.get("total_tokens", 0) if isinstance(usage, dict) else 0) or 0),
            }
        return json.loads(output)


def _response_output_text(body: dict[str, Any]) -> str:
    """Extract Responses API output text from a serialized response body."""
    direct = body.get("output_text")
    if isinstance(direct, str) and direct:
        return direct
    for item in body.get("output", []):
        if not isinstance(item, dict) or item.get("type") != "message":
            continue
        for content in item.get("content", []):
            if isinstance(content, dict) and content.get("type") == "output_text":
                value = content.get("text")
                if isinstance(value, str) and value:
                    return value
    raise ValueError("batch response contained no structured output text")


def _usage_dict(value: Any) -> dict[str, int]:
    if not isinstance(value, dict):
        return {"input_tokens": 0, "output_tokens": 0, "total_tokens": 0}
    return {
        key: int(value.get(key, 0) or 0)
        for key in ("input_tokens", "output_tokens", "total_tokens")
    }


class OpenAIBatchJSONClient:
    """Resumable adapter for JSONL requests sent to ``/v1/responses``."""

    terminal_statuses = {"completed", "failed", "expired", "cancelled"}

    def __init__(self, model: str, *, api_key: str | None = None, api_key_env: str = "OPENAI_API_KEY", env_file: str | None = ".env", **settings: Any) -> None:
        realtime = OpenAIJSONClient(
            model, api_key=api_key, api_key_env=api_key_env, env_file=env_file, **settings,
        )
        self.model = model
        self.settings = settings
        self.client = realtime.client
        self._state_lock = threading.Lock()

    def _state_guard(self) -> threading.Lock:
        # Some lightweight tests construct the adapter with ``__new__``.
        # Lazily creating the lock keeps that usage safe as well.
        lock = getattr(self, "_state_lock", None)
        if lock is None:
            lock = threading.Lock()
            self._state_lock = lock
        return lock

    @staticmethod
    def _read_state(path: Path) -> dict[str, Any]:
        if not path.exists():
            return {"version": 1, "batches": {}}
        value = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(value, dict) or not isinstance(value.get("batches"), dict):
            raise ValueError(f"invalid Batch API state file: {path}")
        return value

    @staticmethod
    def _write_state(path: Path, value: dict[str, Any]) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_suffix(path.suffix + ".tmp")
        temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True), encoding="utf-8")
        temporary.replace(path)

    @staticmethod
    def _content_text(content: Any) -> str:
        value = getattr(content, "text", None)
        if isinstance(value, str):
            return value
        read = getattr(content, "read", None)
        if callable(read):
            raw = read()
            return raw.decode("utf-8") if isinstance(raw, bytes) else str(raw)
        return str(content)

    def has_saved_batch(self, requests: list[dict[str, Any]], *, state_path: str | Path) -> bool:
        """Return whether this exact request round already has a remote batch."""
        path = Path(state_path)
        fingerprint = stable_hash(requests)
        with self._state_guard():
            state = self._read_state(path)
            saved = state["batches"].get(fingerprint)
        return isinstance(saved, dict) and bool(saved.get("batch_id"))

    def _submit(self, requests: list[dict[str, Any]], state_path: Path, fingerprint: str) -> str:
        input_path = state_path.parent / f"{state_path.stem}-{fingerprint[:16]}.jsonl"
        temporary = input_path.with_suffix(input_path.suffix + ".tmp")
        with temporary.open("w", encoding="utf-8") as stream:
            for request in requests:
                stream.write(json.dumps(request, ensure_ascii=False, sort_keys=True) + "\n")
            stream.flush()
            os.fsync(stream.fileno())
        temporary.replace(input_path)
        with input_path.open("rb") as stream:
            uploaded = self.client.files.create(file=stream, purpose="batch")
        batch = self.client.batches.create(
            input_file_id=uploaded.id,
            endpoint="/v1/responses",
            completion_window="24h",
            metadata={"purpose": "vietraglab-transform", "fingerprint": fingerprint[:32]},
        )
        with self._state_guard():
            state = self._read_state(state_path)
            state["batches"][fingerprint] = {
                "batch_id": batch.id,
                "input_file_id": uploaded.id,
                "input_path": str(input_path),
                "status": str(batch.status),
                "created_at": datetime.now(timezone.utc).isoformat(),
            }
            self._write_state(state_path, state)
        print(f"transform batch: submitted {len(requests)} requests as {batch.id}", flush=True)
        return str(batch.id)

    def run_batch(self, requests: list[dict[str, Any]], *, state_path: str | Path, poll_seconds: float) -> dict[str, dict[str, Any]]:
        if not requests:
            return {}
        if poll_seconds < 0:
            raise ValueError("batch poll interval cannot be negative")
        path = Path(state_path)
        fingerprint = stable_hash(requests)
        with self._state_guard():
            state = self._read_state(path)
            saved = state["batches"].get(fingerprint)
        batch_id = str(saved["batch_id"]) if isinstance(saved, dict) and saved.get("batch_id") else ""
        resumed = bool(batch_id)
        if not batch_id:
            batch_id = self._submit(requests, path, fingerprint)
        else:
            print(f"transform batch: resuming {batch_id}", flush=True)

        last_snapshot: tuple[str, int, int, int] | None = None
        started_at = time.monotonic()
        last_report_at = 0.0
        while True:
            batch = self.client.batches.retrieve(batch_id)
            status = str(batch.status)
            counts = getattr(batch, "request_counts", None)
            completed = int(getattr(counts, "completed", 0) or 0)
            failed = int(getattr(counts, "failed", 0) or 0)
            total = int(getattr(counts, "total", len(requests)) or len(requests))
            snapshot = (status, completed, failed, total)
            now = time.monotonic()
            if snapshot != last_snapshot or now - last_report_at >= 300:
                elapsed = int(now - started_at)
                remaining = max(0, total - completed - failed)
                print(
                    f"transform batch: {batch_id} status={status} completed={completed}/{total} "
                    f"failed={failed} remaining={remaining} elapsed={elapsed}s",
                    flush=True,
                )
                last_snapshot = snapshot
                last_report_at = now
            with self._state_guard():
                state = self._read_state(path)
                state["batches"].setdefault(fingerprint, {})["status"] = status
                self._write_state(path, state)
            if status in self.terminal_statuses:
                break
            time.sleep(poll_seconds)
        if status != "completed":
            with self._state_guard():
                state = self._read_state(path)
                failed = state["batches"].pop(fingerprint, None)
                if failed is not None:
                    failed["terminal_status"] = status
                    state.setdefault("failed_batches", []).append(failed)
                    self._write_state(path, state)
            if resumed:
                print(f"transform batch: archived terminal batch {batch_id}; submitting a replacement", flush=True)
                return self.run_batch(requests, state_path=path, poll_seconds=poll_seconds)
            raise RuntimeError(f"OpenAI batch {batch_id} ended with status {status}")

        output_file_id = getattr(batch, "output_file_id", None)
        if not output_file_id:
            raise RuntimeError(f"OpenAI batch {batch_id} completed without an output file")
        content = self._content_text(self.client.files.content(output_file_id))
        results: dict[str, dict[str, Any]] = {}
        for line in content.splitlines():
            if not line.strip():
                continue
            item = json.loads(line)
            custom_id = str(item.get("custom_id", ""))
            if custom_id:
                results[custom_id] = item
        return results


@dataclass(frozen=True)
class TransformationConfig:
    dataset: str
    model: str
    transform_version: str = "corpus-transform-v1"
    embedding_limit: int = 512
    embedding_prefix: str = ""
    llm_context_limit: int = 32_000
    llm_prompt_overhead_tokens: int = 1_000
    max_retries: int = 3
    max_validation_retries: int = 1
    max_consecutive_failures: int = 20
    retry_base_seconds: float = 0.25
    checkpoint_path: str | None = None
    cache_dir: str | None = None
    allow_failures: bool = False
    model_settings: dict[str, Any] = field(default_factory=dict)
    tokenizer_revision: str = "unknown"
    workers: int = 1
    llm_mode: str = "realtime"
    batch_poll_seconds: float = 60.0
    batch_state_path: str | None = None


class CheckpointStore:
    def __init__(self, path: str | Path) -> None:
        self.path = str(path)
        Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        self.connection = sqlite3.connect(self.path)
        self.connection.execute(
            "CREATE TABLE IF NOT EXISTS tasks (task_key TEXT PRIMARY KEY, status TEXT NOT NULL, attempts INTEGER NOT NULL DEFAULT 0, error TEXT, updated_at TEXT NOT NULL)"
        )
        self.connection.commit()

    def status(self, task_key: str) -> str | None:
        row = self.connection.execute("SELECT status FROM tasks WHERE task_key = ?", (task_key,)).fetchone()
        return str(row[0]) if row else None

    def mark(self, task_key: str, status: str, *, attempts: int = 0, error: str | None = None) -> None:
        self.connection.execute(
            "INSERT INTO tasks(task_key,status,attempts,error,updated_at) VALUES(?,?,?,?,?) "
            "ON CONFLICT(task_key) DO UPDATE SET status=excluded.status, attempts=excluded.attempts, error=excluded.error, updated_at=excluded.updated_at",
            (task_key, status, attempts, error, datetime.now(timezone.utc).isoformat()),
        )
        self.connection.commit()

    def close(self) -> None:
        self.connection.close()


class ResponseCache:
    def __init__(self, directory: str | Path) -> None:
        self.directory = Path(directory)
        self.directory.mkdir(parents=True, exist_ok=True)

    def path(self, key: str) -> Path:
        return self.directory / f"{key}.json"

    def get(self, key: str) -> Any | None:
        path = self.path(key)
        if not path.exists():
            return None
        return json.loads(path.read_text(encoding="utf-8"))

    def put(self, key: str, value: Any) -> None:
        path = self.path(key)
        temporary = path.with_suffix(".tmp")
        temporary.write_text(json.dumps(value, ensure_ascii=False, sort_keys=True), encoding="utf-8")
        temporary.replace(path)

    def invalidate(self, key: str) -> None:
        path = self.path(key)
        if path.exists():
            path.unlink()

    def quarantine(self, key: str, attempt: int, response: Any, error: Exception) -> None:
        directory = self.directory / "rejected"
        directory.mkdir(parents=True, exist_ok=True)
        path = directory / f"{key}-attempt-{attempt}.json"
        serialized = json.dumps({
            "cacheable": False,
            "validation_error": str(error),
            "response": response,
        }, ensure_ascii=False, sort_keys=True)
        if path.exists() and path.read_text() != serialized:
            path = directory / f"{key}-attempt-{attempt}-{stable_hash(serialized)[:16]}.json"
        temporary = path.with_suffix(".tmp")
        temporary.write_text(serialized, encoding="utf-8")
        temporary.replace(path)

    def rejected(self, key: str, attempt: int) -> dict[str, Any] | None:
        path = self.directory / "rejected" / f"{key}-attempt-{attempt}.json"
        if not path.exists():
            return None
        value = json.loads(path.read_text(encoding="utf-8"))
        return value if isinstance(value, dict) else None


def _source_windows(source: SourceDocument, counter: TokenCounter, config: TransformationConfig) -> list[SourceDocument]:
    budget = config.llm_context_limit - config.llm_prompt_overhead_tokens
    if budget <= 0:
        raise ValueError("LLM context limit must exceed prompt overhead")
    if counter.count(source.text, add_special_tokens=True) <= budget:
        return [source]
    # This split is solely for the LLM input limit.  It is never used as an
    # embedding unit and uses a generous source window, not 512 tokens.
    word_spans = [(match.start(), match.end()) for match in re.finditer(r"\S+", source.text)]
    windows: list[SourceDocument] = []
    start_word = 0
    while start_word < len(word_spans):
        # Token count is monotonic as an end position grows.  Binary search
        # avoids repeatedly re-tokenizing every growing word prefix on 50k
        # word documents (the old O(n²) behaviour).
        low, high = start_word + 1, len(word_spans)
        best_end: int | None = None
        while low <= high:
            middle = (low + high) // 2
            candidate = source.text[word_spans[start_word][0] : word_spans[middle - 1][1]]
            if counter.count(candidate, add_special_tokens=True) <= budget:
                best_end = middle
                low = middle + 1
            else:
                high = middle - 1
        if best_end is None:
            raise ValueError(f"source {source.parent_doc_id!r} has a token that cannot fit LLM context")
        # Prefer a nearby sentence/list boundary so a legal condition and its
        # consequence are less likely to be separated.  The exact max remains
        # the fallback for a single overlong sentence.
        semantic_floor = start_word + max(1, int((best_end - start_word) * 0.80))
        for candidate_end in range(best_end, semantic_floor - 1, -1):
            tail = source.text[word_spans[candidate_end - 1][1] - 1 : word_spans[candidate_end - 1][1]]
            if tail in {".", ";", "!", "?", ":"}:
                best_end = candidate_end
                break
        window_start_char = word_spans[start_word][0]
        window_end_char = word_spans[best_end - 1][1]
        window_text = source.text[window_start_char:window_end_char]
        windows.append(SourceDocument(
            dataset=source.dataset,
            parent_doc_id=source.parent_doc_id,
            text=window_text,
            native_document_id=source.native_document_id,
            title=source.title,
            metadata={**source.metadata, "window_start_word": start_word, "window_end_word": best_end,
                      "window_start_char": window_start_char, "window_end_char": window_end_char},
            source_file=source.source_file,
            source_record=source.source_record,
            source_hash=source.source_hash,
        ))
        start_word = best_end
    return windows


def _adjust_window_offsets(payload: dict[str, Any], window: SourceDocument) -> dict[str, Any]:
    """Convert local window offsets to offsets in the immutable source text."""
    offset = int(window.metadata.get("window_start_char", 0))
    if not offset:
        return payload
    adjusted = json.loads(json.dumps(payload, ensure_ascii=False))
    for key in ("units",):
        values = adjusted.get(key)
        if not isinstance(values, list):
            continue
        for item in values:
            if not isinstance(item, dict):
                continue
            for evidence_key in ("evidence", "context_evidence"):
                evidence = item.get(evidence_key)
                if isinstance(evidence, dict):
                    evidence = [evidence]
                    item[evidence_key] = evidence
                if not isinstance(evidence, list):
                    continue
                for ref in evidence:
                    if isinstance(ref, dict):
                        if "start" in ref:
                            if type(ref["start"]) is not int:
                                raise ValueError("window evidence offsets must be JSON integers")
                            ref["start"] += offset
                        if "end" in ref:
                            if type(ref["end"]) is not int:
                                raise ValueError("window evidence offsets must be JSON integers")
                            ref["end"] += offset
                        if "start_char" in ref:
                            ref["start_char"] = int(ref["start_char"]) + offset
                        if "end_char" in ref:
                            ref["end_char"] = int(ref["end_char"]) + offset
            for anchor in item.get("anchors", []):
                if not isinstance(anchor, dict):
                    continue
                evidence = anchor.get("evidence")
                if not isinstance(evidence, list):
                    continue
                for ref in evidence:
                    if isinstance(ref, dict):
                        if type(ref.get("start")) is not int or type(ref.get("end")) is not int:
                            raise ValueError("window anchor offsets must be JSON integers")
                        ref["start"] += offset
                        ref["end"] += offset
        break
    return adjusted


def _dedupe_payloads(payloads: Iterable[dict[str, Any]]) -> dict[str, Any]:
    units: list[dict[str, Any]] = []
    seen: set[str] = set()
    source_id = ""
    for payload in payloads:
        source_id = source_id or str(payload.get("source_id", ""))
        for key in ("units",):
            values = payload.get(key)
            if isinstance(values, list):
                for unit in values:
                    fingerprint = stable_hash(unit)
                    if fingerprint not in seen:
                        seen.add(fingerprint)
                        units.append(unit)
                break
    return {"source_id": source_id, "units": units}


class TransformationRunner:
    def __init__(self, profile: DatasetProfile, config: TransformationConfig, client: LLMClient, counter: TokenCounter, *, auditor=None, progress=None) -> None:
        if config.dataset != profile.name:
            raise ValueError("profile and transformation config dataset do not match")
        self.profile = profile
        self.config = config
        self.client = client
        self.counter = counter
        self.system_prompt = render_system_prompt(profile)
        self.auditor = auditor
        self.progress = progress

    def _validate_payload(self, payload, source, scope=None):
        return canonicalize_payload(payload, source, self.profile, auditor=self.auditor,
                                    coverage_scope=scope.text if scope is not None else None)

    def _cache_key(self, source: SourceDocument, window_number: int) -> str:
        return stable_hash({
            "dataset": self.config.dataset,
            "parent_doc_id": source.parent_doc_id,
            "source_hash": source.source_hash,
            "input_hash": stable_hash(source.text),
            "window": window_number,
            "llm_context_limit": self.config.llm_context_limit,
            "llm_prompt_overhead_tokens": self.config.llm_prompt_overhead_tokens,
            "tokenizer_revision": self.config.tokenizer_revision,
            "prompt": self.system_prompt,
            "schema": self.profile.schema(),
            "model": self.config.model,
            "settings": self.config.model_settings,
            "transform_version": self.config.transform_version,
            "input_contract": "source-span-catalog-v1",
        })

    def _request_body(self, source: SourceDocument, *, validation_error: str | None = None) -> dict[str, Any]:
        body: dict[str, Any] = {
            "dataset": self.profile.name,
            "source": {
                "source_id": source.parent_doc_id,
                "metadata": {key: source.metadata[key] for key in self.profile.metadata_fields if key in source.metadata},
                "text": source.text,
                "spans": evidence_span_catalog(source.text),
            },
            "evidence_offsets": "absolute character offsets into source.text are required",
        }
        if validation_error is not None:
            body["correction"] = {
                "instruction": (
                    "Your previous response was rejected. Return a complete replacement JSON object. "
                    "Re-read source.text, satisfy the exact schema, and verify every source.text[start:end] offset. "
                    "Use only field/start/end in each evidence object, keep field equal to text, and ensure every "
                    "offset is within the supplied source.text."
                ),
                "validation_error": validation_error,
            }
        return body

    def _openai_response_body(self, request_body: dict[str, Any]) -> dict[str, Any]:
        return {
            "model": self.config.model,
            "input": [
                {"role": "system", "content": self.system_prompt},
                {"role": "user", "content": json.dumps(request_body, ensure_ascii=False)},
            ],
            "text": {"format": {
                "type": "json_schema", "name": "grounded_transformation", "strict": True,
                "schema": self.profile.schema(),
            }},
            **self.config.model_settings,
        }

    def _cached_payload(self, source: SourceDocument, canonical_source: SourceDocument, cache: ResponseCache | None, window_number: int) -> dict[str, Any] | None:
        if cache is None:
            return None
        key = self._cache_key(source, window_number)
        cached = cache.get(key)
        if cached is None:
            return None
        try:
            self._validate_payload(cached, canonical_source, source)
            return cached
        except (TypeError, ValueError) as exc:
            cache.quarantine(key, 0, cached, exc)
            cache.invalidate(key)
            return None

    def _request(self, source: SourceDocument, canonical_source: SourceDocument, cache: ResponseCache | None, window_number: int) -> tuple[dict[str, Any], bool, int, dict[str, int]]:
        key = self._cache_key(source, window_number)
        cached = self._cached_payload(source, canonical_source, cache, window_number)
        if cached is not None:
            return cached, True, 0, _usage_dict(None)
        latest_rejected: dict[str, Any] | None = None
        rejected_attempt = 1
        if cache is not None:
            while True:
                rejected = cache.rejected(key, rejected_attempt)
                if rejected is None:
                    break
                latest_rejected = rejected
                rejected_attempt += 1
        rejected_response = latest_rejected.get("response") if latest_rejected else None
        if isinstance(rejected_response, dict):
            try:
                self._validate_payload(rejected_response, canonical_source, source)
            except (TypeError, ValueError):
                pass
            else:
                cache.put(key, rejected_response)
                return rejected_response, True, 0, _usage_dict(None)
        previous_error = str(latest_rejected.get("validation_error")) if latest_rejected else None
        request_body = self._request_body(source, validation_error=previous_error)
        last_error: Exception | None = None
        network_retries = 0
        validation_retries = 0
        calls = 0
        request_usage = _usage_dict(None)
        while True:
            user_input = json.dumps(request_body, ensure_ascii=False)
            calls += 1
            response: Any | None = None
            started_at = time.monotonic()
            attempt_number = rejected_attempt + calls - 1
            print(
                f"transform realtime: source={canonical_source.parent_doc_id} window={window_number} "
                f"request_attempt={attempt_number} started",
                flush=True,
            )
            try:
                response = self.client.complete(system_prompt=self.system_prompt, user_input=user_input, schema=self.profile.schema())
                client_usage = getattr(self.client, "last_usage", {}) or {}
                for usage_key in ("input_tokens", "output_tokens", "total_tokens"):
                    request_usage[usage_key] += int(client_usage.get(usage_key, 0) or 0)
                if isinstance(response, str):
                    response = json.loads(response)
                if not isinstance(response, dict):
                    raise ValueError("LLM response is not a JSON object")
                response = _adjust_window_offsets(response, source)
                # Validation precedes the cache write.  A malformed/schema or
                # provenance-invalid response must be requested again later.
                self._validate_payload(response, canonical_source, source)
                if cache:
                    cache.put(key, response)
                print(
                    f"transform realtime: source={canonical_source.parent_doc_id} window={window_number} "
                    f"request_attempt={attempt_number} accepted elapsed={time.monotonic() - started_at:.1f}s",
                    flush=True,
                )
                return response, False, calls, request_usage
            except (TypeError, ValueError) as exc:
                last_error = exc
                if cache and response is not None:
                    cache.quarantine(key, attempt_number, response, exc)
                print(
                    f"transform realtime: source={canonical_source.parent_doc_id} window={window_number} "
                    f"request_attempt={attempt_number} rejected elapsed={time.monotonic() - started_at:.1f}s "
                    f"error={exc}",
                    flush=True,
                )
                if validation_retries >= self.config.max_validation_retries:
                    break
                validation_retries += 1
                request_body = self._request_body(source, validation_error=str(exc))
                continue
            except Exception as exc:  # bounded retry is intentional
                last_error = exc
                print(
                    f"transform realtime: source={canonical_source.parent_doc_id} window={window_number} "
                    f"request_attempt={attempt_number} api_error elapsed={time.monotonic() - started_at:.1f}s "
                    f"error={type(exc).__name__}: {exc}",
                    flush=True,
                )
                status_code = getattr(exc, "status_code", None)
                if isinstance(status_code, int) and 400 <= status_code < 500 and status_code != 429:
                    # Authentication, unsupported schema/settings and other
                    # permanent client errors must not masquerade as network retries.
                    break
                if network_retries >= self.config.max_retries:
                    break
                delay = self.config.retry_base_seconds * (2**network_retries) + random.random() * self.config.retry_base_seconds
                network_retries += 1
                if delay:
                    time.sleep(delay)
        raise RuntimeError(f"LLM transformation failed after bounded retries: {last_error}") from last_error

    def _process_realtime_source(self, source: SourceDocument, cache: ResponseCache | None) -> dict[str, Any]:
        task_key = stable_hash({"source": source.source_hash, "parent": source.parent_doc_id, "config": self.config.__dict__})
        local_usage = {key: 0 for key in ("requests", "cache_hits", "retries", "input_tokens", "output_tokens", "total_tokens")}
        logs: list[dict[str, Any]] = []
        try:
            payloads: list[dict[str, Any]] = []
            for index, window in enumerate(_source_windows(source, self.counter, self.config)):
                payload, cache_hit, attempt_count, request_usage = self._request(window, source, cache, index)
                payloads.append(payload)
                local_usage["cache_hits"] += int(cache_hit)
                local_usage["requests"] += attempt_count if not cache_hit else 0
                local_usage["retries"] += max(attempt_count - 1, 0)
                for usage_key in ("input_tokens", "output_tokens", "total_tokens"):
                    local_usage[usage_key] += request_usage[usage_key]
                logs.append({
                    "parent_doc_id": source.parent_doc_id, "window": index,
                    "cache_key": self._cache_key(window, index),
                    "status": "cache_hit" if cache_hit else "succeeded", "attempts": attempt_count,
                })
            units, anchors = self._validate_payload(_dedupe_payloads(payloads), source)
            return {"task_key": task_key, "units": units, "anchors": anchors, "usage": local_usage, "logs": logs}
        except Exception as exc:
            logs.append({"parent_doc_id": source.parent_doc_id, "task_key": task_key, "status": "failed", "error": str(exc)})
            return {"task_key": task_key, "error": str(exc), "usage": local_usage, "logs": logs}

    def _realtime_outcomes(self, source_list: list[SourceDocument], cache: ResponseCache | None) -> Iterable[dict[str, Any]]:
        workers = self.config.workers
        if workers <= 0:
            raise ValueError("--workers must be positive")
        if workers == 1:
            for source in source_list:
                yield self._process_realtime_source(source, cache)
            return

        # Keep only `workers` requests in flight.  This bounds rate-limit
        # pressure and ensures fail-fast cannot leave thousands of paid calls
        # queued locally after the main thread has decided to abort.
        executor = ThreadPoolExecutor(max_workers=workers, thread_name_prefix="transform")
        pending: dict[int, Future[dict[str, Any]]] = {}
        next_submit = 0
        try:
            while next_submit < min(workers, len(source_list)):
                pending[next_submit] = executor.submit(self._process_realtime_source, source_list[next_submit], cache)
                next_submit += 1
            next_result = 0
            while next_result < len(source_list):
                outcome = pending.pop(next_result).result()
                if next_submit < len(source_list):
                    pending[next_submit] = executor.submit(self._process_realtime_source, source_list[next_submit], cache)
                    next_submit += 1
                next_result += 1
                yield outcome
        finally:
            for future in pending.values():
                future.cancel()
            executor.shutdown(wait=True, cancel_futures=True)

    def _batch_outcomes(self, source_list: list[SourceDocument], cache: ResponseCache | None) -> list[dict[str, Any]]:
        run_batch = getattr(self.client, "run_batch", None)
        if not callable(run_batch):
            raise ValueError("batch mode requires an OpenAI batch-capable client")
        if cache is None:
            raise ValueError("batch mode requires --cache-dir for validated response resume")
        state_path = self.config.batch_state_path or str(cache.directory / "batch-state.json")
        infos: list[dict[str, Any]] = []
        pending: list[dict[str, Any]] = []
        usage = {key: 0 for key in ("requests", "cache_hits", "retries", "input_tokens", "output_tokens", "total_tokens")}
        logs: list[dict[str, Any]] = []
        recovered_rejections = 0
        terminal_rejections = 0

        def submit_shards(requests: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
            has_saved_batch = getattr(self.client, "has_saved_batch", None)
            if callable(has_saved_batch) and has_saved_batch(requests, state_path=state_path):
                print(
                    f"transform batch: resuming existing unsharded round with {len(requests)} requests",
                    flush=True,
                )
                return run_batch(
                    requests, state_path=state_path, poll_seconds=self.config.batch_poll_seconds,
                )
            shard_count = min(self.config.workers, len(requests))
            base_size, extra = divmod(len(requests), shard_count)
            shards: list[list[dict[str, Any]]] = []
            start = 0
            for shard_index in range(shard_count):
                size = base_size + (1 if shard_index < extra else 0)
                shards.append(requests[start:start + size])
                start += size
            print(
                f"transform batch: dispatching {len(requests)} requests across {shard_count} shard(s)",
                flush=True,
            )
            if shard_count == 1:
                parts = [run_batch(
                    shards[0], state_path=state_path, poll_seconds=self.config.batch_poll_seconds,
                )]
            else:
                with ThreadPoolExecutor(max_workers=shard_count, thread_name_prefix="transform-batch") as executor:
                    futures = [
                        executor.submit(
                            run_batch, shard, state_path=state_path,
                            poll_seconds=self.config.batch_poll_seconds,
                        )
                        for shard in shards
                    ]
                    parts = [future.result() for future in futures]
            combined: dict[str, dict[str, Any]] = {}
            for part in parts:
                overlap = combined.keys() & part.keys()
                if overlap:
                    raise ValueError(f"duplicate custom_id across batch shards: {next(iter(overlap))}")
                combined.update(part)
            return combined

        for source_index, source in enumerate(source_list):
            windows = _source_windows(source, self.counter, self.config)
            task_key = stable_hash({"source": source.source_hash, "parent": source.parent_doc_id, "config": self.config.__dict__})
            info = {"source": source, "task_key": task_key, "payloads": [None] * len(windows), "errors": []}
            infos.append(info)
            for window_index, window in enumerate(windows):
                cached = self._cached_payload(window, source, cache, window_index)
                key = self._cache_key(window, window_index)
                if cached is not None:
                    info["payloads"][window_index] = cached
                    usage["cache_hits"] += 1
                    logs.append({"parent_doc_id": source.parent_doc_id, "window": window_index, "cache_key": key, "status": "cache_hit"})
                    continue
                validation_attempt = 0
                validation_error: str | None = None
                latest_rejected: dict[str, Any] | None = None
                while True:
                    rejected = cache.rejected(key, validation_attempt + 1)
                    if rejected is None:
                        break
                    validation_attempt += 1
                    latest_rejected = rejected
                    validation_error = str(rejected.get("validation_error", "previous response failed validation"))
                # Validator improvements may make an old quarantined response
                # valid. Re-check it locally before paying for another API call.
                rejected_response = latest_rejected.get("response") if latest_rejected else None
                if isinstance(rejected_response, dict):
                    try:
                        self._validate_payload(rejected_response, source, window)
                    except (TypeError, ValueError):
                        pass
                    else:
                        cache.put(key, rejected_response)
                        info["payloads"][window_index] = rejected_response
                        usage["cache_hits"] += 1
                        recovered_rejections += 1
                        logs.append({
                            "parent_doc_id": source.parent_doc_id, "window": window_index,
                            "cache_key": key, "status": "recovered_after_validator_update",
                        })
                        continue
                if validation_attempt > self.config.max_validation_retries:
                    message = f"batch validation failed after bounded retries: {validation_error}"
                    info["errors"].append(message)
                    terminal_rejections += 1
                    logs.append({
                        "parent_doc_id": source.parent_doc_id, "window": window_index,
                        "status": "validation_failed_resume", "error": message,
                    })
                    continue
                pending.append({
                    "source_index": source_index, "source": source, "window": window,
                    "window_index": window_index, "cache_key": key,
                    "validation_attempt": validation_attempt, "network_attempt": 0,
                    "request_body": self._request_body(window, validation_error=validation_error),
                })

        print(
            f"transform batch: cache_hits={usage['cache_hits']} "
            f"revalidated_rejections={recovered_rejections} pending={len(pending)} "
            f"terminal_rejections={terminal_rejections}",
            flush=True,
        )

        while pending:
            request_lines: list[dict[str, Any]] = []
            jobs: dict[str, dict[str, Any]] = {}
            for ordinal, job in enumerate(pending):
                custom_id = (
                    f"tr-{job['cache_key'][:32]}-v{job['validation_attempt']}"
                    f"-n{job['network_attempt']}-{ordinal}"
                )
                jobs[custom_id] = job
                request_lines.append({
                    "custom_id": custom_id, "method": "POST", "url": "/v1/responses",
                    "body": self._openai_response_body(job["request_body"]),
                })
            results = submit_shards(request_lines)
            usage["requests"] += len(request_lines)
            next_pending: list[dict[str, Any]] = []
            round_valid = 0
            round_failed = 0
            for custom_id, job in jobs.items():
                source = job["source"]
                item = results.get(custom_id)
                response = item.get("response") if isinstance(item, dict) else None
                status_code = response.get("status_code") if isinstance(response, dict) else None
                if not isinstance(response, dict) or status_code != 200:
                    error = item.get("error") if isinstance(item, dict) else "missing batch output"
                    message = f"batch request failed: {error or status_code}"
                    if job["network_attempt"] < self.config.max_retries:
                        retry = dict(job)
                        retry["network_attempt"] += 1
                        next_pending.append(retry)
                        usage["retries"] += 1
                    else:
                        infos[job["source_index"]]["errors"].append(message)
                        round_failed += 1
                        logs.append({"parent_doc_id": source.parent_doc_id, "window": job["window_index"], "status": "failed", "error": message})
                    continue
                body = response.get("body")
                if not isinstance(body, dict):
                    body = {}
                response_usage = _usage_dict(body.get("usage"))
                for usage_key in ("input_tokens", "output_tokens", "total_tokens"):
                    usage[usage_key] += response_usage[usage_key]
                parsed: Any = None
                raw_output: str | None = None
                try:
                    raw_output = _response_output_text(body)
                    parsed = json.loads(raw_output)
                    if not isinstance(parsed, dict):
                        raise ValueError("LLM response is not a JSON object")
                    parsed = _adjust_window_offsets(parsed, job["window"])
                    self._validate_payload(parsed, source, job["window"])
                    cache.put(job["cache_key"], parsed)
                    infos[job["source_index"]]["payloads"][job["window_index"]] = parsed
                    round_valid += 1
                    logs.append({
                        "parent_doc_id": source.parent_doc_id, "window": job["window_index"],
                        "cache_key": job["cache_key"], "status": "succeeded_batch",
                        "attempts": job["validation_attempt"] + job["network_attempt"] + 1,
                    })
                except (TypeError, ValueError) as exc:
                    rejected = parsed if parsed is not None else {"raw_output": raw_output}
                    cache.quarantine(job["cache_key"], job["validation_attempt"] + 1, rejected, exc)
                    if job["validation_attempt"] < self.config.max_validation_retries:
                        retry = dict(job)
                        retry["validation_attempt"] += 1
                        retry["request_body"] = self._request_body(job["window"], validation_error=str(exc))
                        next_pending.append(retry)
                        usage["retries"] += 1
                    else:
                        message = f"batch validation failed after bounded retries: {exc}"
                        infos[job["source_index"]]["errors"].append(message)
                        round_failed += 1
                        logs.append({"parent_doc_id": source.parent_doc_id, "window": job["window_index"], "status": "validation_failed", "error": message})
            print(
                f"transform batch: round complete valid={round_valid} "
                f"retrying={len(next_pending)} failed={round_failed}",
                flush=True,
            )
            pending = next_pending

        outcomes: list[dict[str, Any]] = []
        for info in infos:
            source = info["source"]
            if info["errors"] or any(payload is None for payload in info["payloads"]):
                error = "; ".join(info["errors"]) or "batch returned no payload for one or more source windows"
                outcomes.append({"task_key": info["task_key"], "error": error, "usage": {}, "logs": []})
                continue
            try:
                units, anchors = self._validate_payload(_dedupe_payloads(info["payloads"]), source)
                outcomes.append({"task_key": info["task_key"], "units": units, "anchors": anchors, "usage": {}, "logs": []})
            except Exception as exc:
                outcomes.append({"task_key": info["task_key"], "error": str(exc), "usage": {}, "logs": []})
        if outcomes:
            outcomes[0]["usage"] = usage
            outcomes[0]["logs"] = logs
        return outcomes

    def transform(self, sources: Iterable[SourceDocument]) -> TransformationResult:
        source_list = list(sources)
        if not source_list:
            raise ValueError("transformation requires at least one source document")
        if self.config.llm_mode not in {"realtime", "batch"}:
            raise ValueError("llm_mode must be 'realtime' or 'batch'")
        if self.config.workers <= 0:
            raise ValueError("--workers must be positive")
        if self.config.batch_poll_seconds < 0:
            raise ValueError("--batch-poll-seconds cannot be negative")
        progress_step = max(1, len(source_list) // 100)
        print(
            f"transform: processing {len(source_list)} source documents "
            f"(mode={self.config.llm_mode}, workers={self.config.workers})",
            flush=True,
        )
        cache = ResponseCache(self.config.cache_dir) if self.config.cache_dir else None
        checkpoint = CheckpointStore(self.config.checkpoint_path) if self.config.checkpoint_path else None
        all_units: list[ExtractionUnit] = []
        all_anchors: list[GroundedAnchor] = []
        failures: list[dict[str, Any]] = []
        request_log: list[dict[str, Any]] = []
        usage = {"requests": 0, "cache_hits": 0, "retries": 0, "documents": len(source_list), "input_tokens": 0, "output_tokens": 0, "total_tokens": 0}
        consecutive_failures = 0

        def report_progress(position: int) -> None:
            if self.progress is not None:
                self.progress(position, len(source_list), len(all_units), len(all_anchors), len(failures))
            if position == 1 or position % progress_step == 0 or position == len(source_list):
                print(
                    f"transform: {position}/{len(source_list)} documents; "
                    f"extractions={len(all_units)} anchors={len(all_anchors)} failures={len(failures)}",
                    flush=True,
                )

        try:
            outcomes = (
                self._batch_outcomes(source_list, cache)
                if self.config.llm_mode == "batch"
                else self._realtime_outcomes(source_list, cache)
            )
            for position, (source, outcome) in enumerate(zip(source_list, outcomes), 1):
                for key in ("requests", "cache_hits", "retries", "input_tokens", "output_tokens", "total_tokens"):
                    usage[key] += int(outcome.get("usage", {}).get(key, 0) or 0)
                request_log.extend(outcome.get("logs", []))
                if "error" in outcome:
                    error = str(outcome["error"])
                    if checkpoint:
                        checkpoint.mark(outcome["task_key"], "failed", error=error)
                    failures.append({"parent_doc_id": source.parent_doc_id, "error": error, "task_key": outcome["task_key"]})
                    consecutive_failures += 1
                    report_progress(position)
                    limit = self.config.max_consecutive_failures
                    if limit > 0 and consecutive_failures >= limit and not self.config.allow_failures:
                        raise RuntimeError(
                            f"aborting paid transformation after {consecutive_failures} consecutive validation failures; latest: {error}"
                        )
                    continue
                all_units.extend(outcome["units"])
                all_anchors.extend(outcome["anchors"])
                consecutive_failures = 0
                if checkpoint:
                    checkpoint.mark(outcome["task_key"], "succeeded", attempts=1)
                report_progress(position)
        finally:
            if checkpoint:
                checkpoint.close()
        if failures and not self.config.allow_failures:
            if cache is not None:
                report_path = cache.directory / "last-failures.jsonl"
                temporary = report_path.with_suffix(report_path.suffix + ".tmp")
                temporary.write_text(
                    "".join(json.dumps(item, ensure_ascii=False, sort_keys=True) + "\n" for item in failures),
                    encoding="utf-8",
                )
                temporary.replace(report_path)
                print(
                    f"transform: wrote {len(failures)} failure details to {report_path}",
                    flush=True,
                )
            raise RuntimeError(f"transformation failed for {len(failures)} source document(s): {failures[0]['error']}")
        if cache is not None and not failures:
            # Do not leave a stale failure report after a successful resume;
            # operators otherwise cannot tell whether it describes this run.
            (cache.directory / "last-failures.jsonl").unlink(missing_ok=True)
        return TransformationResult(
            source_list, all_units, all_anchors, records={}, failures=failures, usage=usage,
            manifest={
                "dataset": self.config.dataset, "transform_version": self.config.transform_version,
                "prompt_version": self.profile.prompt_version, "schema_version": self.profile.schema_version,
                "model": self.config.model, "model_settings": self.config.model_settings,
                "tokenizer_revision": self.config.tokenizer_revision,
                "llm_mode": self.config.llm_mode, "workers": self.config.workers,
            }, request_log=request_log,
        )

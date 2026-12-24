"""Structured execution logs and machine-readable terminal status artifacts."""

from __future__ import annotations

import json
import re
import sys
import traceback
import uuid
from datetime import datetime, timezone
from pathlib import Path
from time import perf_counter
from typing import Any

_RAW_KEY = re.compile(r"\bsk-[A-Za-z0-9_-]{8,}\b")
_BEARER = re.compile(r"(?i)(bearer\s+)[A-Za-z0-9._-]+")
_NAMED_SECRET = re.compile(r"(?i)((?:api[_-]?key|token|secret)\s*[=:]\s*)[^\s,;]+")


def _clean_text(value: object) -> str:
    text = str(value)
    text = _RAW_KEY.sub("[REDACTED]", text)
    text = _BEARER.sub(r"\1[REDACTED]", text)
    return _NAMED_SECRET.sub(r"\1[REDACTED]", text)


def _clean(value: Any) -> Any:
    if isinstance(value, dict):
        return {
            str(key): "[REDACTED]" if str(key).lower() in {
                "api_key", "api_keys", "access_token", "refresh_token", "secret", "password",
            }
            else _clean(child)
            for key, child in value.items()
        }
    if isinstance(value, (list, tuple)):
        return [_clean(child) for child in value]
    if isinstance(value, (str, Path)):
        return _clean_text(value)
    return value


class ExecutionLogger:
    def __init__(self) -> None:
        self.reset("unknown")

    def reset(self, command: str) -> None:
        self.command = command
        self.run_id = str(uuid.uuid4())
        self.started_at = datetime.now(timezone.utc)
        self.started_clock = perf_counter()
        self.log_path: Path | None = None
        self.status_path: Path | None = None

    def attach(self, output_dir: Path) -> None:
        output_dir.mkdir(parents=True, exist_ok=True)
        self.log_path = output_dir / "execution.log.jsonl"
        self.status_path = output_dir / "execution.status.json"
        self.event("execution.log_attached", output_dir=str(output_dir))

    def event(self, event: str, *, level: str = "INFO", message: str = "", **fields: Any) -> None:
        record = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": level,
            "run_id": self.run_id,
            "command": self.command,
            "event": event,
            "message": _clean_text(message),
            **_clean(fields),
        }
        rendered = json.dumps(record, ensure_ascii=False, separators=(",", ":"))
        print(rendered, file=sys.stderr, flush=True)
        if self.log_path is not None:
            with self.log_path.open("a", encoding="utf-8") as stream:
                stream.write(rendered + "\n")

    def finish(self, status: str, error: BaseException | None = None) -> dict[str, Any]:
        completed = datetime.now(timezone.utc)
        payload: dict[str, Any] = {
            "version": 1,
            "run_id": self.run_id,
            "command": self.command,
            "status": status,
            "started_at": self.started_at.isoformat(),
            "completed_at": completed.isoformat(),
            "duration_seconds": perf_counter() - self.started_clock,
        }
        if error is not None:
            payload["error"] = {
                "type": error.__class__.__name__,
                "message": _clean_text(error),
                "traceback": _clean_text("".join(traceback.format_exception(error))),
            }
        self.event(
            f"execution.{status.lower()}",
            level="ERROR" if status == "FAILED" else "INFO",
            duration_seconds=payload["duration_seconds"],
            error=payload.get("error"),
        )
        if self.status_path is not None:
            self.status_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        return payload


LOGGER = ExecutionLogger()


def attach_execution_log(output_dir: Path) -> None:
    if LOGGER.command != "unknown":
        LOGGER.attach(output_dir)


def log_event(event: str, **fields: Any) -> None:
    if LOGGER.command != "unknown":
        LOGGER.event(event, **fields)

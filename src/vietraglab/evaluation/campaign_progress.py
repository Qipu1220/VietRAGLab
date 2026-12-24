"""Durable query checkpoints and OS-owned campaign writer locks."""

import hashlib
import json
import os
import socket
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path


def timestamp():
    return datetime.now(timezone.utc).isoformat()


def atomic_json(path, value):
    path = Path(path)
    temporary = path.with_name(path.name + f".{uuid.uuid4().hex}.tmp")
    try:
        with temporary.open("w", encoding="utf-8") as stream:
            json.dump(value, stream, ensure_ascii=False, indent=2)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


class WriterLock:
    """Keep the inode; kernel releases the lock even after SIGKILL."""

    def __init__(self, directory):
        self.path = Path(directory) / ".writer.lock"
        self.stream = None

    def __enter__(self):
        self.stream = self.path.open("a+", encoding="utf-8")
        try:
            if os.name == "nt":
                import msvcrt
                if self.path.stat().st_size == 0:
                    self.stream.write(" ")
                    self.stream.flush()
                self.stream.seek(0)
                msvcrt.locking(self.stream.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(self.stream.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            self.stream.close()
            raise RuntimeError("campaign already has an active writer") from exc
        return self

    def __exit__(self, *args):
        self.stream.close()


def process_status(directory):
    """Probe the kernel lock, rather than trusting a saved PID or RUNNING label."""
    directory = Path(directory)
    path = directory / "process.json"
    value = json.loads(path.read_text()) if path.exists() else {"status": "NOT_STARTED"}
    try:
        with WriterLock(directory):
            active = False
    except RuntimeError:
        active = True
    return {**value, "writer_active": active,
            "effective_status": "INTERRUPTED" if value.get("status") == "RUNNING" and not active else value["status"]}


class ProcessLog:
    """Readable progress snapshot plus append-only transition history."""

    def __init__(self, directory, **selection):
        self.directory = Path(directory)
        self.state = {"status": "RUNNING", "pid": os.getpid(), "hostname": socket.gethostname(),
                      "execution_id": uuid.uuid4().hex, "started_at": timestamp(), **selection}

    def update(self, **fields):
        self.state.update(fields, updated_at=timestamp())
        atomic_json(self.directory / "process.json", self.state)

    def event(self, event, **fields):
        with (self.directory / "execution.log.jsonl").open("a", encoding="utf-8") as stream:
            stream.write(json.dumps({"at": timestamp(), "execution_id": self.state["execution_id"],
                                     "event": event, **fields}, ensure_ascii=False) + "\n")
            stream.flush()
            os.fsync(stream.fileno())

    def __enter__(self):
        previous = self.directory / "process.json"
        if previous.exists() and json.loads(previous.read_text()).get("status") == "RUNNING":
            self.event("previous-process-interrupted", previous=json.loads(previous.read_text()))
        self.update(stage="campaign-preflight")
        self.event("process-started", pid=self.state["pid"])
        return self

    def __exit__(self, kind, exc, traceback):
        if exc is not None:
            self.update(status="INTERRUPTED" if isinstance(exc, KeyboardInterrupt) else "FAILED", error=str(exc))
        elif self.state["status"] == "RUNNING":
            self.update(status="SUCCEEDED", stage="selected-methods-finished")
        self.event("process-stopped", status=self.state["status"], error=self.state.get("error"))


class QueryCheckpoint:
    """One FULL-synchronous SQLite transaction per measured query/repeat.

    Identity is checked before loading samples. No API calls are made here.
    A killed uncommitted transaction can require replaying that one query.
    """

    def __init__(self, path, identity):
        self.connection = sqlite3.connect(path)
        try:
            self.connection.execute("PRAGMA synchronous=FULL")
            self.connection.execute("CREATE TABLE IF NOT EXISTS identity (payload TEXT NOT NULL)")
            self.connection.execute("CREATE TABLE IF NOT EXISTS samples (ordinal INTEGER PRIMARY KEY, payload TEXT NOT NULL, digest TEXT NOT NULL)")
            encoded = json.dumps(identity, sort_keys=True, separators=(",", ":"))
            stored = self.connection.execute("SELECT payload FROM identity").fetchall()
            if stored and stored != [(encoded,)]:
                raise ValueError("checkpoint identity changed; preserve evidence and choose a new campaign_id")
            if not stored:
                self.connection.execute("INSERT INTO identity VALUES (?)", (encoded,))
            self.connection.commit()
        except BaseException:
            self.connection.close()
            raise

    def load(self):
        rows = []
        for ordinal, payload, digest in self.connection.execute("SELECT ordinal, payload, digest FROM samples ORDER BY ordinal"):
            if ordinal != len(rows) or hashlib.sha256(payload.encode()).hexdigest() != digest:
                raise ValueError("checkpoint has corrupt or non-contiguous samples")
            rows.append(json.loads(payload))
        return rows

    def append(self, ordinal, sample):
        payload = json.dumps(sample, ensure_ascii=False, allow_nan=False)
        with self.connection:
            self.connection.execute("INSERT INTO samples VALUES (?, ?, ?)",
                                    (ordinal, payload, hashlib.sha256(payload.encode()).hexdigest()))

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.connection.close()

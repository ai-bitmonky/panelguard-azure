"""Append-only audit log with a SHA-256 hash chain. Any edit, deletion or reordering breaks verify().

In Azure: write the same events to an immutable (WORM) Blob container / PostgreSQL table and Azure Monitor.
"""
from __future__ import annotations

import hashlib
import json
import threading
from collections.abc import Iterable
from pathlib import Path

from .schemas import AuditEvent

GENESIS = "0" * 64


def _hash(prev_hash: str, event_json: str) -> str:
    return hashlib.sha256((prev_hash + "|" + event_json).encode("utf-8")).hexdigest()


def _canon(event: AuditEvent) -> str:
    return json.dumps(event.model_dump(mode="json"), sort_keys=True, separators=(",", ":"))


class InMemoryAuditLog:
    """Same API as AuditLog, kept in memory (tests, notebooks)."""

    def __init__(self) -> None:
        self._records: list[dict] = []
        self._lock = threading.Lock()

    def append(self, event: AuditEvent) -> dict:
        with self._lock:
            prev = self._records[-1]["hash"] if self._records else GENESIS
            ej = _canon(event)
            rec = {"event": json.loads(ej), "prev_hash": prev, "hash": _hash(prev, ej)}
            self._records.append(rec)
            self._write(rec)
            return rec

    def _write(self, rec: dict) -> None:  # overridden by the file variant
        pass

    def records(self) -> list[dict]:
        return [dict(r) for r in self._records]

    def events(self) -> list[AuditEvent]:
        return [AuditEvent.model_validate(r["event"]) for r in self.records()]

    def verify(self) -> tuple[bool, int | None]:
        """(True, None) when intact; otherwise (False, index of the first bad record)."""
        return verify_records(self.records())

    def __len__(self) -> int:
        return len(self._records)


class AuditLog(InMemoryAuditLog):
    """JSONL file, one record per line: {"event": {...}, "prev_hash": "...", "hash": "..."}."""

    def __init__(self, path: str | Path) -> None:
        super().__init__()
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if self.path.exists():
            with self.path.open(encoding="utf-8") as fh:
                self._records = [json.loads(line) for line in fh if line.strip()]

    def _write(self, rec: dict) -> None:
        with self.path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(rec, sort_keys=True) + "\n")

    def records(self) -> list[dict]:
        """Re-read the file, so tampering on disk is detected by verify()."""
        if not self.path.exists():
            return []
        with self.path.open(encoding="utf-8") as fh:
            return [json.loads(line) for line in fh if line.strip()]


def verify_records(records: Iterable[dict]) -> tuple[bool, int | None]:
    prev = GENESIS
    for i, rec in enumerate(records):
        try:
            ej = json.dumps(rec["event"], sort_keys=True, separators=(",", ":"))
            if rec["prev_hash"] != prev or rec["hash"] != _hash(prev, ej):
                return False, i
            prev = rec["hash"]
        except (KeyError, TypeError):
            return False, i
    return True, None


_default: InMemoryAuditLog | None = None
_lock = threading.Lock()


def get_audit_log() -> InMemoryAuditLog:
    """Process-wide audit log at $PG_AUDIT_PATH (default ./.audit/audit.jsonl). PG_AUDIT_PATH=":memory:" keeps it in memory."""
    global _default
    with _lock:
        if _default is None:
            from .config import get_settings

            p = str(get_settings().audit_path)
            _default = InMemoryAuditLog() if p == ":memory:" else AuditLog(p)
        return _default


def set_audit_log(log: InMemoryAuditLog | None) -> None:
    global _default
    with _lock:
        _default = log


def reset_audit_log() -> None:
    set_audit_log(None)


def record(event: AuditEvent) -> dict:
    """Append one event to the default log."""
    return get_audit_log().append(event)

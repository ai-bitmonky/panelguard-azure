"""Checkpoint store for the investigation workflow: the business state after every step.

File-based JSON under $PG_STATE_DIR/checkpoints/<case_id>.json (atomic replace) plus an in-memory variant for tests.
What is kept: the case, the report so far (facts, hypotheses, steps), counters (budget use), the next step, the pending
approval request and the SIDE-EFFECT LEDGER (idempotency key = proposal hash -> intent / done + result).
What is NOT kept: prompts, raw tool payloads, secrets.

`resume(case_id)` lives in `pg_agents.workflow.runner` (it needs the step functions); it never repeats a completed side
effect: the ledger says "done" -> skip; "intent" (crash between intent and done) -> call the idempotent executor again,
which returns the first result with duplicate=True instead of creating a second work order.
In Azure: Cosmos DB (MAF `CosmosCheckpointStorage`) or a PostgreSQL table; keyed by case id, written per step.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Optional, Protocol

from pg_common.config import get_settings


class CheckpointStore(Protocol):
    def save(self, case_id: str, state: dict) -> int: ...

    def load(self, case_id: str) -> Optional[dict]: ...

    def history(self, case_id: str) -> list[dict]: ...

    def delete(self, case_id: str) -> None: ...


class MemoryCheckpointStore:
    def __init__(self) -> None:
        self._latest: dict[str, dict] = {}
        self._hist: dict[str, list[dict]] = {}

    def save(self, case_id: str, state: dict) -> int:
        v = int(self._latest.get(case_id, {}).get("_version", 0)) + 1
        snap = json.loads(json.dumps({**state, "_version": v}, default=str))
        self._latest[case_id] = snap
        self._hist.setdefault(case_id, []).append({"version": v, "next_step": snap.get("next_step"),
                                                   "status": snap.get("report", {}).get("status")})
        return v

    def load(self, case_id: str) -> Optional[dict]:
        s = self._latest.get(case_id)
        return json.loads(json.dumps(s)) if s is not None else None

    def history(self, case_id: str) -> list[dict]:
        return list(self._hist.get(case_id, []))

    def delete(self, case_id: str) -> None:
        self._latest.pop(case_id, None)
        self._hist.pop(case_id, None)


class FileCheckpointStore:
    def __init__(self, root: Optional[str | Path] = None) -> None:
        self.root = Path(root) if root else Path(get_settings().state_dir) / "checkpoints"

    def _path(self, case_id: str) -> Path:
        safe = "".join(ch if ch.isalnum() or ch in "-_." else "_" for ch in case_id)
        return self.root / f"{safe}.json"

    def save(self, case_id: str, state: dict) -> int:
        self.root.mkdir(parents=True, exist_ok=True)
        prev = self.load(case_id)
        v = int(prev.get("_version", 0)) + 1 if prev else 1
        p = self._path(case_id)
        tmp = p.with_suffix(".json.tmp")
        tmp.write_text(json.dumps({**state, "_version": v}, indent=1, default=str), encoding="utf-8")
        tmp.replace(p)                        # atomic on POSIX and Windows: a crash never leaves half a checkpoint
        with p.with_suffix(".history.jsonl").open("a", encoding="utf-8") as fh:
            fh.write(json.dumps({"version": v, "next_step": state.get("next_step"),
                                 "status": state.get("report", {}).get("status")}) + "\n")
        return v

    def load(self, case_id: str) -> Optional[dict]:
        p = self._path(case_id)
        return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None

    def history(self, case_id: str) -> list[dict]:
        p = self._path(case_id).with_suffix(".history.jsonl")
        if not p.exists():
            return []
        return [json.loads(line) for line in p.read_text(encoding="utf-8").splitlines() if line.strip()]

    def delete(self, case_id: str) -> None:
        for p in (self._path(case_id), self._path(case_id).with_suffix(".history.jsonl")):
            if p.exists():
                p.unlink()


def default_store() -> CheckpointStore:
    """File store under $PG_STATE_DIR/checkpoints (default ./.state/checkpoints)."""
    return FileCheckpointStore()

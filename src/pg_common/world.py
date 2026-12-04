"""Loaders for the synthetic reference world in data/world (built by scripts/build_world.py)."""
from __future__ import annotations

import json
import os
import sqlite3
from datetime import datetime
from functools import lru_cache
from pathlib import Path

from .config import get_settings
from .schemas import InspectionResult, Principal, Role

SITE = "PUNE-01"
STATIONS = {"EL-01": {"site": SITE, "line": "L1"}, "EL-03": {"site": SITE, "line": "L2"}}


def data_dir() -> Path:
    return Path(get_settings().data_dir)


def corpus_dir() -> Path:
    return data_dir() / "corpus"


def corpus_index(primary_only: bool = False) -> list[dict]:
    """Entries of corpus/index.json. primary_only=True drops the PDF/HTML renditions of IC-EL-001 Rev C."""
    idx = json.loads((corpus_dir() / "index.json").read_text(encoding="utf-8"))
    return [e for e in idx if e.get("primary", True)] if primary_only else idx


def principals() -> dict[str, Principal]:
    """The reference people and identities (see data/world/README.md). Built fresh each call (callers may mutate them)."""
    R = Role
    base = ["all-employees"]
    ps = [
        Principal(id="op.asha", name="Asha (operator, EL-03)", roles=[R.OPERATOR], groups=base, site=SITE),
        Principal(id="qe.rahul", name="Rahul (quality engineer)", roles=[R.QUALITY_ENGINEER], groups=base + ["quality-engineering"],
                  site=SITE),
        Principal(id="ml.neha", name="Neha (ML engineer)", roles=[R.ML_ENGINEER], groups=base, site=SITE),
        Principal(id="mp.vikram", name="Vikram (maintenance planner)", roles=[R.MAINTENANCE_PLANNER], groups=base + ["maintenance"],
                  site=SITE),
        Principal(id="aud.meera", name="Meera (auditor)", roles=[R.AUDITOR],
                  groups=base + ["quality-engineering", "maintenance", "supplier-quality"], site=None),
        Principal(id="svc.inference", name="Inference service (managed identity)", roles=[R.SERVICE], groups=base, site=SITE,
                  kind="service"),
        Principal(id="agent.investigator", name="Investigation agent", roles=[R.AGENT], groups=base, site=SITE, kind="agent"),
    ]
    return {p.id: p for p in ps}


def principal(pid: str) -> Principal:
    try:
        return principals()[pid]
    except KeyError:
        raise KeyError(f"unknown principal '{pid}'") from None


def station_site(station_id: str) -> str | None:
    s = STATIONS.get(station_id)
    return s["site"] if s else None


def ops_db_path() -> Path:
    return data_dir() / "ops.sqlite"


def ops_db() -> sqlite3.Connection:
    """Read-only connection to ops.sqlite (rows as sqlite3.Row). The reference data can never be changed through it."""
    p = ops_db_path()
    if not p.exists():
        raise FileNotFoundError(f"{p} not found - run `make world`")
    con = sqlite3.connect(f"file:{p.as_posix()}?mode=ro", uri=True, check_same_thread=False)
    con.row_factory = sqlite3.Row
    return con


@lru_cache(maxsize=4)
def _meta(path: str) -> dict[str, str]:
    con = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    try:
        return dict(con.execute("SELECT key, value FROM meta").fetchall())
    finally:
        con.close()


def meta() -> dict[str, str]:
    return dict(_meta(ops_db_path().as_posix()))


def reference_now() -> datetime:
    """'Now' inside the world (2026-11-30 06:00 IST), so tool windows are deterministic. Override with PG_NOW (ISO 8601)."""
    env = os.environ.get("PG_NOW")
    return datetime.fromisoformat(env) if env else datetime.fromisoformat(meta()["reference_now"])


def recorded_results_path() -> Path:
    """The InspectionResult JSONL the Day 3-4 workflow reads: $PG_RECORDED_RESULTS if set (e.g. the file Day 5 M4 writes
    from the real inference service), otherwise the committed data/world/recorded_results.jsonl (never overwritten)."""
    env = os.environ.get("PG_RECORDED_RESULTS", "").strip()
    return Path(env) if env else data_dir() / "recorded_results.jsonl"


def recorded_results() -> list[InspectionResult]:
    p = recorded_results_path()
    with p.open(encoding="utf-8") as fh:
        return [InspectionResult.model_validate_json(line) for line in fh if line.strip()]


def questions(split: str = "dev") -> list[dict]:
    """RAG evaluation questions. split = "dev" | "heldout"."""
    if split not in ("dev", "heldout"):
        raise ValueError("split must be 'dev' or 'heldout'")
    p = data_dir() / f"questions_{split}.jsonl"
    with p.open(encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]

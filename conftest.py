"""Shared pytest fixtures for every test and lab: `world` (paths) and `principals` (the reference people)."""
from __future__ import annotations

import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

_ROOT = Path(__file__).resolve().parent
if str(_ROOT / "src") not in sys.path:
    sys.path.insert(0, str(_ROOT / "src"))


@pytest.fixture(scope="session")
def world():
    """Paths of the reference world (data/world). Read-only: never write into these files from a test."""
    from pg_common import world as w

    d = w.data_dir()
    return SimpleNamespace(
        root=d,
        corpus=w.corpus_dir(),
        index=w.corpus_dir() / "index.json",
        ops_db=d / "ops.sqlite",
        ops_json=d / "ops",
        recorded_results=d / "recorded_results.jsonl",
        questions_dev=d / "questions_dev.jsonl",
        questions_heldout=d / "questions_heldout.jsonl",
    )


@pytest.fixture(scope="session")
def principals():
    """dict id -> Principal: op.asha, qe.rahul, ml.neha, mp.vikram, aud.meera, svc.inference, agent.investigator.

    `aud.meera` is the only reference principal in the restricted group `supplier-quality`."""
    from pg_common.world import principals as _p

    return _p()


@pytest.fixture()
def isolated_state(tmp_path, monkeypatch):
    """Redirect audit log, traces and work-order state into a temp folder for this test."""
    monkeypatch.setenv("PG_STATE_DIR", str(tmp_path / ".state"))
    monkeypatch.setenv("PG_AUDIT_PATH", str(tmp_path / ".audit" / "audit.jsonl"))
    monkeypatch.setenv("PG_TRACE_DIR", str(tmp_path / ".traces"))
    from pg_common import audit

    audit.reset_audit_log()
    yield tmp_path
    audit.reset_audit_log()

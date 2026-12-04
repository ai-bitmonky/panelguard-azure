"""Day 2 labs: every test writes audit, traces and the RAG index into a temp folder; spans stay in memory."""
import pytest


@pytest.fixture(autouse=True)
def _day2_isolation(isolated_state, monkeypatch):
    from pg_common import tracing

    monkeypatch.setenv("PG_RAG_INDEX_DIR", str(isolated_state / ".index"))
    monkeypatch.delenv("PG_KNOWLEDGE", raising=False)
    monkeypatch.delenv("PG_LLM", raising=False)
    tracing.init_tracing("pg-day2-lab", exporter="memory")
    yield isolated_state

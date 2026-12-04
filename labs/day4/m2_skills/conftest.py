import pytest


@pytest.fixture(autouse=True)
def _d4_isolate(isolated_state, monkeypatch):
    """Day 4 lab tests: temp audit/state/traces, spans in memory, deterministic baseline knowledge source."""
    monkeypatch.setenv("PG_KNOWLEDGE", "baseline")
    from pg_common import tools, tracing

    tracing.init_tracing("pg-lab-d4", exporter="memory")
    tools.clear_faults()
    yield isolated_state
    tools.clear_faults()

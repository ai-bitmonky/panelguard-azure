import pytest


@pytest.fixture(autouse=True)
def _w4_isolate(isolated_state, monkeypatch):
    """Guardrail tests: own temp audit/state/traces, spans in memory, the deterministic baseline knowledge source, no faults left."""
    monkeypatch.setenv("PG_KNOWLEDGE", "baseline")
    from pg_common import tools, tracing

    tracing.init_tracing("pg-test-w4", exporter="memory")
    tools.clear_faults()
    yield isolated_state
    tools.clear_faults()

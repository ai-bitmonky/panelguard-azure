import pytest


@pytest.fixture(autouse=True)
def _isolate(isolated_state):
    """Every test in tests/common writes audit/state/traces into its own temp folder; spans go to memory."""
    from pg_common import tools, tracing

    tracing.init_tracing("pg-test", exporter="memory")
    tools.clear_faults()
    yield isolated_state
    tools.clear_faults()

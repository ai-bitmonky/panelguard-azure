import pytest


@pytest.fixture(autouse=True)
def _rag_isolation(isolated_state, monkeypatch):
    """Audit log, traces, state and the RAG index folder go to a temp dir; spans are kept in memory."""
    from pg_common import tracing

    monkeypatch.setenv("PG_RAG_INDEX_DIR", str(isolated_state / ".index"))
    monkeypatch.delenv("PG_KNOWLEDGE", raising=False)
    monkeypatch.delenv("PG_LLM", raising=False)
    tracing.init_tracing("pg-rag-test", exporter="memory")
    yield isolated_state


@pytest.fixture(scope="session")
def selected():
    from pg_rag.assistant import DEFAULT_CONFIG, RagKnowledgeAssistant

    return RagKnowledgeAssistant(DEFAULT_CONFIG, write_index=False)


@pytest.fixture(scope="session")
def dev_questions():
    from pg_common.world import questions

    return questions("dev")


@pytest.fixture(scope="session")
def all_questions():
    from pg_common.world import questions

    return questions("dev") + questions("heldout")

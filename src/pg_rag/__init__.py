"""pg_rag: industrial RAG for PanelGuard (Day 2). Offline by default (BM25 + local dense + StubLLM); Azure adapters optional.

Main entry points:
    pg_rag.assistant.RagKnowledgeAssistant(config: RagConfig | None = None, *, llm=None, searcher=None)
    pg_rag.assistant.default_assistant()      # the configuration selected on the dev questions
    pg_rag.get_knowledge_assistant()          # hook used by pg_common.knowledge.get_knowledge_assistant()
"""
from __future__ import annotations

__version__ = "0.1.0"


def get_knowledge_assistant():
    """Hook for pg_common.knowledge: returns the default RagKnowledgeAssistant (lazy import keeps `import pg_rag` cheap)."""
    from .assistant import default_assistant

    return default_assistant()

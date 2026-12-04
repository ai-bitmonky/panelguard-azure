"""The KnowledgeAssistant seam used by tools, agents and skills.

get_knowledge_assistant() returns pg_rag's assistant when pg_rag provides one and PG_KNOWLEDGE != "baseline";
otherwise the TF-IDF baseline. pg_rag plugs in by exposing EITHER
    pg_rag.get_knowledge_assistant() -> KnowledgeAssistant
OR  pg_rag.assistant.get_assistant() -> KnowledgeAssistant
"""
from __future__ import annotations

import importlib
from typing import Protocol, runtime_checkable

from .config import get_settings
from .schemas import Answer, Principal


@runtime_checkable
class KnowledgeAssistant(Protocol):
    def ask(self, question: str, principal: Principal, *, product_family: str | None = None,
            revision: str | None = None) -> Answer: ...


class BaselineKnowledgeAssistant:
    name = "baseline-tfidf"

    def ask(self, question: str, principal: Principal, *, product_family: str | None = None,
            revision: str | None = None) -> Answer:
        from .retriever_baseline import baseline_answer

        return baseline_answer(question, principal, product_family=product_family, revision=revision)


def _from_pg_rag() -> KnowledgeAssistant | None:
    for mod, attr in (("pg_rag", "get_knowledge_assistant"), ("pg_rag.assistant", "get_assistant")):
        try:
            m = importlib.import_module(mod)
        except ImportError:
            continue
        fn = getattr(m, attr, None)
        if callable(fn):
            return fn()
    return None


def get_knowledge_assistant() -> KnowledgeAssistant:
    if get_settings().knowledge != "baseline":
        ka = _from_pg_rag()
        if ka is not None:
            return ka
    return BaselineKnowledgeAssistant()

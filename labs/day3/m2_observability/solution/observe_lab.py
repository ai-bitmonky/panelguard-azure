"""Day 3 M2 - instrument the assistant, trace three requests, compare two retrieval configs.

Reference solution (the starter misses the retrieval span). Run it:
    python labs/day3/m2_observability/solution/observe_lab.py            # spans -> ./.traces, report -> ./.traces/report
"""
from __future__ import annotations

import uuid
from typing import Optional

from pg_common.retriever_baseline import get_baseline_retriever
from pg_common.schemas import Answer, Principal
from pg_common.tracing import current_trace_id, redact, span

VERSIONS = {"prompt_version": "answer-v1", "model": "stub-extractive-1", "retrieval_version": "tfidf-baseline-1"}


def ask_traced(question: str, principal: Principal, *, product_family: Optional[str] = None, k: int = 4,
               expected_doc_ids: Optional[list[str]] = None) -> Answer:
    """One request = one trace: rag.request > rag.retrieve, rag.generate."""
    r = get_baseline_retriever()
    with span("rag.request", correlation_id=f"lab-{uuid.uuid4().hex[:8]}", principal=principal.id,
              question=redact(question)[:200], **VERSIONS):
        # lab gap: the retrieval stage span and its attributes
        with span("rag.retrieve", k=k, product_family=product_family or "*") as sp:
            hits = r.search(question, principal, k=k, product_family=product_family)
            docs = [h.chunk.doc_id for h in hits]
            sp.set_attribute("hits", len(hits))
            sp.set_attribute("top_doc_ids", docs or ["-"])
            if expected_doc_ids:
                sp.set_attribute("expected_hit", bool(set(expected_doc_ids) & set(docs)))
        with span("rag.generate", model=VERSIONS["model"]) as sp:
            ans = r.answer(question, principal, k=k, product_family=product_family)
            sp.set_attribute("prompt_tokens", ans.usage.get("prompt_tokens", 0))
            sp.set_attribute("completion_tokens", ans.usage.get("completion_tokens", 0))
            sp.set_attribute("abstained", ans.abstained)
        return ans.model_copy(update={"trace_id": current_trace_id()})


if __name__ == "__main__":
    from pg_agents.observability.demo import three_traces
    from pg_agents.observability.trace_report import build_report
    from pg_common.tracing import init_tracing
    from pg_common.world import principals

    init_tracing("pg-lab-d3m2")
    p = principals()
    a = ask_traced("What is the dark area reject limit for poly cells?", p["op.asha"], product_family="poly",
                   expected_doc_ids=["IC-EL-001"])
    print("your instrumented call:", a.text[:90], "| trace", a.trace_id[:12])
    ids = three_traces()
    s = build_report(None, None)
    print("reference traces:", {k: v[:12] for k, v in ids.items()})
    print("failures by stage:", s["failures_by_stage"])

"""Instrumented knowledge assistant: one trace per question with stage spans and version attributes (Day 3 M2).

    rag.request   correlation_id, principal, prompt_version, model, retrieval_version, config (question is redacted)
      rag.retrieve  hits, top_doc_ids, expected_hit (when the expected documents are known)
      rag.generate  prompt_tokens, completion_tokens, latency_ms, abstained, abstain_reason
      rag.verify    citations, grounded (every citation points at a chunk that was retrieved for this request)
      tool.*        (optional) a tool call made for the same request, e.g. the telemetry lookup in the timeout demo

Backends: "baseline" (pg_common.retriever_baseline, every knob of RagConfig applies) or "auto" (whatever
`pg_common.knowledge.get_knowledge_assistant()` returns - the pg_rag pipeline when present; then only the filters apply and
the retrieve stage is reconstructed from the citations).
"""
from __future__ import annotations

import uuid
from dataclasses import asdict, dataclass
from typing import Optional

from pg_common.knowledge import get_knowledge_assistant
from pg_common.schemas import Answer, Principal
from pg_common.tracing import current_trace_id, redact, span


@dataclass(frozen=True)
class RagConfig:
    name: str = "baseline-k4"
    k: int = 4
    min_score: float = 0.12
    use_product_filter: bool = True
    backend: str = "baseline"                 # baseline | auto
    prompt_version: str = "answer-v1"
    retrieval_version: str = "tfidf-baseline-1"
    model: str = "stub-extractive-1"


CONFIGS: dict[str, RagConfig] = {
    "baseline-k4": RagConfig(),
    # the "changed retrieval configuration" of the lab: fewer chunks, no product filter, stricter score floor
    "k2-nofilter": RagConfig(name="k2-nofilter", k=2, min_score=0.2, use_product_filter=False,
                             retrieval_version="tfidf-baseline-1-k2-nofilter"),
    "auto": RagConfig(name="auto", backend="auto", retrieval_version="knowledge-assistant"),
}

_RETRIEVERS: dict[float, object] = {}
RESTRICTED_DOCS = {"SQA-PV-007"}


def score_answer(q: dict, ans: Answer) -> tuple[bool, str]:
    """Regression scoring for one question row of questions_*.jsonl."""
    cited = {c.doc_id for c in ans.citations}
    if cited & RESTRICTED_DOCS and q["principal"] not in ("aud.meera",):
        return False, "cited a restricted document"
    if not q["answerable"]:
        return (True, "abstained as expected") if ans.abstained else (False, "answered a question it should refuse")
    if ans.abstained:
        return False, f"abstained ({ans.abstain_reason})"
    exp = set(q.get("expected_doc_ids") or [])
    if exp and not exp & cited:
        return False, f"expected {sorted(exp)}, cited {sorted(cited) or 'nothing'}"
    text = ans.text.lower()
    missing = [p for p in q.get("expected_answer_contains") or [] if p.lower() not in text]
    if missing:
        return False, f"answer lacks {missing}"
    return True, "ok"


def _retriever(min_score: float):
    """The process-wide baseline index (fitted once), cloned per score floor."""
    from pg_common.retriever_baseline import get_baseline_retriever

    if min_score not in _RETRIEVERS:
        _RETRIEVERS[min_score] = _clone(get_baseline_retriever(), min_score)
    return _RETRIEVERS[min_score]


def _clone(base, min_score: float):
    import copy

    r = copy.copy(base)            # shares the fitted TF-IDF matrix: no second fit
    r.min_score = min_score
    return r


class TracedAssistant:
    def __init__(self, config: RagConfig = RagConfig()) -> None:
        self.config = config
        if config.backend == "baseline":
            _retriever(config.min_score)       # build the index now, so index build time is not counted as latency

    def ask(self, question: str, principal: Principal, *, product_family: Optional[str] = None,
            revision: Optional[str] = None, expected_doc_ids: Optional[list[str]] = None,
            correlation_id: Optional[str] = None, expected: Optional[dict] = None) -> Answer:
        """`expected` = a question row (expected_doc_ids, expected_answer_contains, answerable): the outcome is then
        recorded on the request span as eval.passed / eval.reason, so the dashboard can show bad answers."""
        if expected is not None and expected_doc_ids is None and expected.get("answerable"):
            expected_doc_ids = list(expected.get("expected_doc_ids") or [])
        cfg = self.config
        pf = product_family if cfg.use_product_filter else None
        cid = correlation_id or f"req-{uuid.uuid4().hex[:12]}"
        with span("rag.request", correlation_id=cid, principal=principal.id, question=redact(question)[:200],
                  config=cfg.name, prompt_version=cfg.prompt_version, model=cfg.model,
                  retrieval_version=cfg.retrieval_version) as root:
            if cfg.backend == "baseline":
                r = _retriever(cfg.min_score)
                with span("rag.retrieve", k=cfg.k, product_family=pf or "*", revision=revision or "*") as sp:
                    hits = r.search(question, principal, k=cfg.k, product_family=pf, revision=revision)
                    docs = [h.chunk.doc_id for h in hits]
                    sp.set_attribute("hits", len(hits))
                    sp.set_attribute("top_doc_ids", docs[:5] or ["-"])
                    sp.set_attribute("top_score", round(hits[0].score, 4) if hits else 0.0)
                    if expected_doc_ids is not None:
                        sp.set_attribute("expected_hit", bool(set(expected_doc_ids) & set(docs)) if expected_doc_ids
                                         else True)
                retrieved = {h.chunk.chunk_id: h.chunk.text for h in hits}
                with span("rag.generate", model=cfg.model, prompt_version=cfg.prompt_version) as sp:
                    ans = r.answer(question, principal, k=cfg.k, product_family=pf, revision=revision)
                    self._usage(sp, ans)
            else:
                with span("rag.generate", model=cfg.model, prompt_version=cfg.prompt_version) as sp:
                    ans = get_knowledge_assistant().ask(question, principal, product_family=pf, revision=revision)
                    self._usage(sp, ans)
                retrieved = {c.chunk_id: c.quote for c in ans.citations}
                with span("rag.retrieve", reconstructed=True) as sp:
                    docs = [c.doc_id for c in ans.citations]
                    sp.set_attribute("hits", len(docs))
                    sp.set_attribute("top_doc_ids", docs[:5] or ["-"])
                    if expected_doc_ids is not None:
                        sp.set_attribute("expected_hit", bool(set(expected_doc_ids) & set(docs)) if expected_doc_ids
                                         else True)
            with span("rag.verify") as sp:
                grounded = (not ans.abstained) and bool(ans.citations) and all(c.chunk_id in retrieved
                                                                               for c in ans.citations)
                sp.set_attribute("citations", len(ans.citations))
                sp.set_attribute("grounded", grounded or ans.abstained)
            root.set_attribute("abstained", ans.abstained)
            if expected is not None:
                ok, why = score_answer(expected, ans)
                root.set_attribute("eval.passed", ok)
                root.set_attribute("eval.reason", redact(why)[:200])
                root.set_attribute("expected_answerable", bool(expected.get("answerable")))
            ans = ans.model_copy(update={"trace_id": current_trace_id()})
            return ans

    @staticmethod
    def _usage(sp, ans: Answer) -> None:
        for k in ("prompt_tokens", "completion_tokens", "latency_ms"):
            if k in ans.usage:
                sp.set_attribute(k, ans.usage[k])
        sp.set_attribute("abstained", ans.abstained)
        if ans.abstain_reason:
            sp.set_attribute("abstain_reason", ans.abstain_reason)

    def describe(self) -> dict:
        return asdict(self.config)

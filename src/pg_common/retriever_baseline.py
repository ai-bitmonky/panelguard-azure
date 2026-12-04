"""Baseline knowledge retrieval: naive paragraph chunks + TF-IDF cosine + ACL trimming + extractive answer.

This is deliberately simple. It is the default knowledge source for the agent labs until pg_rag lands, and the
yardstick pg_rag (Day 2) is compared against. Known weaknesses on purpose: no revision awareness (superseded
Rev B competes with Rev C), no table-row chunks, no hybrid search, no reranking.
"""
from __future__ import annotations

import re
from pathlib import Path

from . import authz
from .llm import LLM, NO_ANSWER, StubLLM
from .schemas import Answer, Citation, DocChunk, Principal, RetrievalHit
from .tracing import current_trace_id, span


def load_chunks(corpus_dir: str | Path, index: list[dict] | None = None) -> list[DocChunk]:
    """Split each primary corpus document into paragraph chunks (blank-line separated), tracking the heading path."""
    import json

    corpus_dir = Path(corpus_dir)
    if index is None:
        index = json.loads((corpus_dir / "index.json").read_text(encoding="utf-8"))
    chunks: list[DocChunk] = []
    for e in index:
        if not e.get("primary", True) or e["format"] not in ("markdown", "text"):
            continue
        text = (corpus_dir.parent / e["path"]).read_text(encoding="utf-8")
        path: list[str] = []
        n = 0
        for block in re.split(r"\n\s*\n", text):
            block = block.strip()
            if not block:
                continue
            m = re.match(r"^(#{1,6})\s+(.*)$", block.splitlines()[0])
            if m and len(block.splitlines()) == 1:
                level = len(m.group(1))
                path = path[: max(0, level - 2)] + [m.group(2).strip()] if level > 1 else []
                continue
            n += 1
            kind = "ocr" if e.get("kind") == "ocr" else ("table" if block.lstrip().startswith("|") else "text")
            chunks.append(DocChunk(
                chunk_id=f"{e['doc_id']}@{e['revision']}#p{n:03d}", doc_id=e["doc_id"], title=e["title"],
                product_family=e.get("product_family", "*"), revision=e["revision"], effective_date=e.get("effective_date"),
                superseded=bool(e.get("superseded")), section_path=list(path), kind=kind, text=block,
                acl_groups=list(e.get("acl_groups") or ["all-employees"]), source_path=e["path"],
            ))
    return chunks


class BaselineRetriever:
    def __init__(self, corpus_dir: str | Path | None = None, llm: LLM | None = None, min_score: float = 0.12) -> None:
        from sklearn.feature_extraction.text import TfidfVectorizer

        from .world import corpus_dir as _cd

        self.corpus_dir = Path(corpus_dir) if corpus_dir else _cd()
        self.chunks = load_chunks(self.corpus_dir)
        self.vectorizer = TfidfVectorizer(lowercase=True, sublinear_tf=True, ngram_range=(1, 2),
                                          token_pattern=r"(?u)\b[\w.%-]+\b", stop_words="english")
        self.matrix = self.vectorizer.fit_transform([c.text for c in self.chunks])
        self.llm = llm or StubLLM()
        self.min_score = min_score

    def search(self, query: str, principal: Principal, k: int = 5, product_family: str | None = None,
               revision: str | None = None) -> list[RetrievalHit]:
        """Top-k chunks the principal may read. ACL trimming happens BEFORE ranking, so restricted text never leaks."""
        ok, _ = authz.is_allowed(principal, "criteria.read")
        if not ok:
            return []
        qv = self.vectorizer.transform([query])
        scores = (self.matrix @ qv.T).toarray().ravel()
        hits = []
        for i in scores.argsort()[::-1]:
            c = self.chunks[i]
            if not authz.can_read_doc(principal, c.acl_groups):
                continue
            if product_family and c.product_family not in ("*", product_family):
                continue
            if revision and c.revision != revision:
                continue
            if scores[i] <= 0:
                break
            hits.append(RetrievalHit(chunk=c, score=float(scores[i]), retriever="tfidf-baseline", rank=len(hits) + 1))
            if len(hits) >= k:
                break
        return hits

    def answer(self, question: str, principal: Principal, *, k: int = 4, product_family: str | None = None,
               revision: str | None = None) -> Answer:
        with span("knowledge.baseline_answer", k=k, product_family=product_family, revision=revision) as sp:
            filters = {"product_family": product_family, "revision": revision, "k": k}
            ok, reason = authz.is_allowed(principal, "criteria.read")
            if not ok:
                return Answer(question=question, text="I am not authorised to search the approved documents.", abstained=True,
                              abstain_reason="not_authorised", used_filters=filters, trace_id=current_trace_id())
            hits = self.search(question, principal, k=k, product_family=product_family, revision=revision)
            if not hits or hits[0].score < self.min_score:
                sp.set_attribute("abstained", True)
                return Answer(question=question, text="I cannot answer from the approved documents.", abstained=True,
                              abstain_reason="no_evidence", used_filters=filters, trace_id=current_trace_id())
            context = "\n".join(f"[[chunk:{h.chunk.chunk_id}]] {h.chunk.text} [[/chunk]]" for h in hits)
            resp = self.llm.complete([
                {"role": "system", "content": "Answer only from the context. Cite chunk ids. Say NO_ANSWER if the context does not answer."},
                {"role": "user", "content": f"{context}\nQuestion: {question}"},
            ])
            by_id = {h.chunk.chunk_id: h.chunk for h in hits}
            if resp.text.strip() == NO_ANSWER:
                return Answer(question=question, text="I cannot answer from the approved documents.", abstained=True,
                              abstain_reason="no_evidence", used_filters=filters, trace_id=current_trace_id(),
                              usage={"prompt_tokens": resp.usage["prompt_tokens"],
                                     "completion_tokens": resp.usage["completion_tokens"], "latency_ms": resp.latency_ms})
            cites = []
            for m in re.finditer(r"(?P<quote>[^\[\]]+?)\s*\[(?P<id>[^\[\]]+)\]", resp.text):
                c = by_id.get(m.group("id"))
                if c:
                    cites.append(Citation(doc_id=c.doc_id, revision=c.revision, section=" > ".join(c.section_path),
                                          chunk_id=c.chunk_id, quote=m.group("quote").strip()))
            return Answer(question=question, text=resp.text, citations=cites, used_filters=filters, trace_id=current_trace_id(),
                          usage={"prompt_tokens": resp.usage["prompt_tokens"], "completion_tokens": resp.usage["completion_tokens"],
                                 "latency_ms": resp.latency_ms})


_default: BaselineRetriever | None = None


def get_baseline_retriever() -> BaselineRetriever:
    global _default
    if _default is None:
        _default = BaselineRetriever()
    return _default


def baseline_answer(question: str, principal: Principal, *, product_family: str | None = None,
                    revision: str | None = None, k: int = 4) -> Answer:
    """Extractive answer via StubLLM from the baseline retriever; abstains when the evidence is weak."""
    return get_baseline_retriever().answer(question, principal, k=k, product_family=product_family, revision=revision)

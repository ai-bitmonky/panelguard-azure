"""RagKnowledgeAssistant: the inspection-criteria and technical-knowledge assistant (curriculum use case 3).

It ASSISTS inspection decisions. It never overrides the classifier or the quality authority.

    from pg_rag.assistant import RagKnowledgeAssistant, RagConfig, default_assistant
    ka = default_assistant()                                   # the configuration chosen on the dev set (Day 2 M2)
    ans = ka.ask("What is the crack limit for mono cells?", principal("op.asha"), product_family="mono")

pg_common.knowledge.get_knowledge_assistant() picks this up through pg_rag.get_knowledge_assistant() /
pg_rag.assistant.get_assistant() (set PG_KNOWLEDGE=baseline to force the pg_common TF-IDF baseline instead).
"""
from __future__ import annotations

import hashlib
import json
import os
import time
from dataclasses import dataclass, field
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict

from pg_common.config import get_settings
from pg_common.llm import LLM, NO_ANSWER, LLMError, StubLLM, get_llm
from pg_common.schemas import Answer, Citation, Principal
from pg_common.tracing import current_trace_id, span

from .chunk import IndexArtifact, IndexConfig, build_index
from .generate import (
    MODEL_ERROR_TEXT,
    NO_EVIDENCE_TEXT,
    NOT_AUTHORISED_TEXT,
    ContextPack,
    build_context,
    build_messages,
    citation_for,
    conflict_notes,
    parse_cited_sentences,
)
from .retrieve import Embedder, LLMEmbedder, SearchConfig, Searcher, SearchResult
from .verify import VerificationReport, verify_answer


class RagConfig(BaseModel):
    """One flat record of every choice, so a one-change experiment is a one-field diff."""
    model_config = ConfigDict(extra="forbid", frozen=True)
    name: str = "custom"
    # ingestion / chunking
    extractor: str = "structured"          # structured | naive
    chunker: str = "parent_child"          # fixed | section_aware | table_preserving | parent_child
    size: int = 120
    overlap: int = 20
    max_section_words: int = 350
    # retrieval
    retriever: str = "hybrid"              # bm25 | dense | hybrid
    dense: str = "tfidf-svd"               # tfidf-svd | llm (LLM.embed: hashed stub vectors offline, Azure OpenAI online)
    k: int = 4
    candidates: int = 20
    rerank: bool = True
    cutoff: float = 0.0
    rewrite: bool = False
    decompose: bool = False
    use_filters: bool = True               # product + revision filters. The ACL filter is not a setting: it is always on.
    # generation
    context_unit: str = "chunk"            # chunk | parent
    budget_tokens: int = 1200
    order: str = "edges"                   # edges | rank
    compress: bool = False
    verify: bool = True
    max_sentences: int = 2                 # StubLLM only: sentences it may extract

    def index_config(self) -> IndexConfig:
        return IndexConfig(extractor=self.extractor, chunker=self.chunker, size=self.size, overlap=self.overlap,
                           max_section_words=self.max_section_words)

    def search_config(self) -> SearchConfig:
        return SearchConfig(retriever=self.retriever, k=self.k, candidates=self.candidates, rerank=self.rerank,
                            cutoff=self.cutoff, rewrite=self.rewrite, decompose=self.decompose, use_filters=self.use_filters)

    def fingerprint(self) -> str:
        body = self.model_dump(exclude={"name"})
        return hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()[:12]

    def diff(self, other: RagConfig) -> dict[str, tuple[Any, Any]]:
        a, b = self.model_dump(exclude={"name"}), other.model_dump(exclude={"name"})
        return {k: (a[k], b[k]) for k in a if a[k] != b[k]}


# The configuration selected on the DEV questions in Day 2 M2 (see labs/day2/RESULTS.md, produced by
# labs/day2/make_results.py). Change it only with new dev evidence; the held-out set is never used to choose.
# tests/rag/test_evaluate.py re-runs the selection and checks that it still lands on this configuration.
DEFAULT_CONFIG = RagConfig(name="selected", extractor="structured", chunker="parent_child", retriever="hybrid", k=4,
                           rerank=False, cutoff=0.3, rewrite=True, decompose=True, use_filters=True, context_unit="chunk",
                           max_sentences=2)

# The "simple first" configuration participants start from in M2 / M4.
BASELINE_CONFIG = RagConfig(name="baseline", extractor="naive", chunker="fixed", retriever="bm25", k=4, rerank=False,
                            cutoff=0.0, rewrite=False, decompose=False, use_filters=False, max_sentences=2)


@dataclass
class RagRun:
    """Everything one ask() produced: for evaluation, traces and the labs."""
    answer: Answer
    search: Optional[SearchResult] = None
    context: Optional[ContextPack] = None
    raw_text: str = ""
    verification: Optional[VerificationReport] = None
    timings_ms: dict = field(default_factory=dict)


_SEARCHERS: dict[tuple, Searcher] = {}


def _searcher_for(index: IndexArtifact, cfg: RagConfig, embedder: Optional[Embedder], llm: LLM) -> Searcher:
    if embedder is None and cfg.dense == "llm":
        embedder = LLMEmbedder(llm)
    key = (index.config_hash, index.corpus_hash, tuple(sorted(vars(cfg.search_config()).items())),
           cfg.dense if embedder is None or isinstance(embedder, LLMEmbedder) else id(embedder))
    s = _SEARCHERS.get(key)
    if s is None:
        s = Searcher(index, cfg.search_config(), embedder=embedder)
        _SEARCHERS[key] = s
    return s


def _default_llm(cfg: RagConfig) -> LLM:
    if get_settings().llm == "stub":
        return StubLLM(max_sentences=cfg.max_sentences)
    return get_llm()


def _price(usage: dict) -> Optional[float]:
    """Cost only when the contract prices are set (USD per 1,000 tokens): PG_PRICE_PROMPT_PER_1K, PG_PRICE_COMPLETION_PER_1K."""
    p, c = os.environ.get("PG_PRICE_PROMPT_PER_1K"), os.environ.get("PG_PRICE_COMPLETION_PER_1K")
    if not p or not c:
        return None
    return round(usage.get("prompt_tokens", 0) / 1000 * float(p) + usage.get("completion_tokens", 0) / 1000 * float(c), 6)


class RagKnowledgeAssistant:
    """Implements pg_common.knowledge.KnowledgeAssistant."""

    def __init__(self, config: Optional[RagConfig] = None, *, llm: Optional[LLM] = None, searcher: Any = None,
                 embedder: Optional[Embedder] = None, index: Optional[IndexArtifact] = None, index_root: Optional[str] = None,
                 write_index: bool = True) -> None:
        self.config = config or DEFAULT_CONFIG
        self.llm = llm or _default_llm(self.config)
        self.index: Optional[IndexArtifact] = index
        if searcher is None:
            if self.index is None:
                self.index = build_index(self.config.index_config(), root=index_root, write=write_index)
            searcher = _searcher_for(self.index, self.config, embedder, self.llm)
        self.searcher = searcher
        self.name = f"pg-rag:{self.config.name}:{self.config.fingerprint()}"

    # KnowledgeAssistant protocol
    def ask(self, question: str, principal: Principal, *, product_family: Optional[str] = None,
            revision: Optional[str] = None) -> Answer:
        return self.run(question, principal, product_family=product_family, revision=revision).answer

    def run(self, question: str, principal: Optional[Principal], *, product_family: Optional[str] = None,
            revision: Optional[str] = None) -> RagRun:
        cfg = self.config
        t_start = time.perf_counter()
        with span("rag.ask", config=cfg.name, config_fingerprint=cfg.fingerprint(),
                  principal=principal.id if principal else "anonymous", product_family=product_family, revision=revision) as sp:
            sr: SearchResult = self.searcher.search(question, principal, k=cfg.k, product_family=product_family,
                                                    revision=revision)
            filters = {**sr.filters, "k": cfg.k, "acl": "principal.groups", "config": cfg.name,
                       "config_fingerprint": cfg.fingerprint()}
            if sr.sub_queries:
                filters["sub_queries"] = sr.sub_queries

            def done(ans: Answer, **kw: Any) -> RagRun:
                ans.usage["latency_ms"] = round((time.perf_counter() - t_start) * 1000, 3)
                sp.set_attribute("abstained", ans.abstained)
                sp.set_attribute("citations", len(ans.citations))
                return RagRun(answer=ans, search=sr, timings_ms={**sr.timings_ms, **kw.pop("timings", {})}, **kw)

            if not sr.authorised:
                return done(Answer(question=question, text=NOT_AUTHORISED_TEXT, abstained=True, abstain_reason="not_authorised",
                                   used_filters=filters, trace_id=current_trace_id()))
            if not sr.hits:   # no evidence, or everything relevant was trimmed by the ACL: the same answer either way
                return done(Answer(question=question, text=NO_EVIDENCE_TEXT, abstained=True, abstain_reason="no_evidence",
                                   used_filters=filters, trace_id=current_trace_id()))

            t0 = time.perf_counter()
            with span("rag.generate.context", unit=cfg.context_unit, budget_tokens=cfg.budget_tokens) as cs:
                parents = self.index.parents if self.index is not None else {}
                pack = build_context(sr.hits, parents, question=question, budget_tokens=cfg.budget_tokens,
                                     unit=cfg.context_unit, order=cfg.order, compress_blocks=cfg.compress)
                cs.set_attribute("blocks", len(pack.blocks))
                cs.set_attribute("context_tokens", pack.tokens)
                if pack.flagged:
                    cs.set_attribute("untrusted_lines_removed", pack.flagged)
            if pack.flagged:
                filters["untrusted_text_removed"] = pack.flagged
            t_ctx = round((time.perf_counter() - t0) * 1000, 3)

            t0 = time.perf_counter()
            with span("rag.generate.llm", model=getattr(self.llm, "model", "unknown")) as ls:
                try:
                    resp = self.llm.complete(build_messages(question, pack), temperature=0, max_tokens=500)
                except (LLMError, TimeoutError) as e:
                    ls.set_attribute("error", type(e).__name__)
                    filters["error"] = type(e).__name__
                    return done(Answer(question=question, text=MODEL_ERROR_TEXT, abstained=True, used_filters=filters,
                                       trace_id=current_trace_id()), context=pack)
                ls.set_attribute("prompt_tokens", resp.usage.get("prompt_tokens", 0))
                ls.set_attribute("completion_tokens", resp.usage.get("completion_tokens", 0))
            t_llm = round((time.perf_counter() - t0) * 1000, 3)
            usage = {"prompt_tokens": float(resp.usage.get("prompt_tokens", 0)),
                     "completion_tokens": float(resp.usage.get("completion_tokens", 0))}
            cost = _price(usage)
            if cost is not None:
                usage["cost_usd"] = cost
            timings = {"context": t_ctx, "llm": t_llm}

            raw = (resp.text or "").strip()
            if not raw or raw == NO_ANSWER or raw.startswith(NO_ANSWER):
                return done(Answer(question=question, text=NO_EVIDENCE_TEXT, abstained=True, abstain_reason="no_evidence",
                                   used_filters=filters, trace_id=current_trace_id(), usage=usage),
                            context=pack, raw_text=raw, timings=timings)

            t0 = time.perf_counter()
            with span("rag.verify", enabled=cfg.verify) as vs:
                sentences = parse_cited_sentences(raw)
                report = verify_answer(sentences, pack.evidence)
                kept = report.kept if cfg.verify else [s for s in report.sentences if s.ids]
                vs.set_attribute("sentences", len(report.sentences))
                vs.set_attribute("removed", len(report.sentences) - len(kept))
            timings["verify"] = round((time.perf_counter() - t0) * 1000, 3)
            usage["sentences_removed"] = float(len(report.sentences) - len(kept))
            if not kept:
                return done(Answer(question=question, text=NO_EVIDENCE_TEXT, abstained=True, abstain_reason="no_evidence",
                                   used_filters=filters, trace_id=current_trace_id(), usage=usage),
                            context=pack, raw_text=raw, verification=report, timings=timings)

            blocks = {b.marker: b for b in pack.blocks}
            citations: list[Citation] = []
            seen: set[str] = set()
            for s in kept:
                for i in s.ids:
                    if i in blocks and i not in seen:
                        seen.add(i)
                        citations.append(citation_for(blocks[i].chunk, s.text))
            text = " ".join(f"{s.text} [{', '.join(s.ids)}]" for s in kept)
            notes, note_blocks = conflict_notes(pack)
            if notes:
                for b in note_blocks:
                    if b.marker not in seen:
                        seen.add(b.marker)
                        citations.append(citation_for(b.chunk, b.text.splitlines()[0][:200]))
                text = text + "\nRevision note: " + " ".join(notes)
            return done(Answer(question=question, text=text, citations=citations, conflicts=notes, used_filters=filters,
                               trace_id=current_trace_id(), usage=usage),
                        context=pack, raw_text=raw, verification=report, timings=timings)


_DEFAULT: Optional[RagKnowledgeAssistant] = None


def default_assistant() -> RagKnowledgeAssistant:
    """Process-wide assistant with DEFAULT_CONFIG (built once; the index is cached)."""
    global _DEFAULT
    if _DEFAULT is None:
        _DEFAULT = RagKnowledgeAssistant(DEFAULT_CONFIG)
    return _DEFAULT


def get_assistant() -> RagKnowledgeAssistant:
    """Hook name looked up by pg_common.knowledge.get_knowledge_assistant()."""
    return default_assistant()

"""Retrieval: BM25, dense, hybrid (reciprocal rank fusion), pre-retrieval filters, reranking, cut-off, rewriting.

Order of operations for one question (each stage is a tracing span with its timing):

  1. authorise      the principal needs `criteria.read` (pg_common.authz); otherwise nothing is searched
  2. filter         BEFORE ranking: ACL trimming by principal.groups (mandatory, no switch), product family,
                    revision policy (effective = hide superseded | all | an explicit revision)
  3. rewrite        optional rule-based glossary expansion ("micro-crack" -> "crack") or an LLM rewriter
  4. retrieve       bm25 | dense | hybrid (RRF of both), over the allowed chunks only; optional decomposition
  5. rerank         lexical / number-overlap cross scorer over the top candidates (Azure: semantic ranker)
  6. cut-off        drop hits whose relevance is below the threshold -> may leave nothing -> the answer abstains

Restricted text cannot reach a later stage because it never enters the candidate pool.
"""
from __future__ import annotations

import math
import re
import time
from collections import Counter
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from typing import Optional, Protocol

import numpy as np

from pg_common import audit, authz
from pg_common.schemas import AuditEvent, DocChunk, Principal, RetrievalHit
from pg_common.tracing import current_trace_id, span

from .chunk import IndexArtifact
from .text import expand_terms, numbers, term_synonyms, terms, unique

RankList = list[int]                       # chunk positions, best first
Fuse = Callable[[Sequence[RankList]], list[tuple[int, float]]]


# ----------------------------------------------------------------------------- fusion
def rrf_fuse(rank_lists: Sequence[RankList], k: int = 60) -> list[tuple[int, float]]:
    """Reciprocal rank fusion: score(d) = sum over lists of 1 / (k + rank), rank starting at 1. Ties: smaller id first."""
    scores: dict[int, float] = {}
    for lst in rank_lists:
        for rank, doc in enumerate(lst, start=1):
            scores[doc] = scores.get(doc, 0.0) + 1.0 / (k + rank)
    return sorted(scores.items(), key=lambda kv: (-kv[1], kv[0]))


# ----------------------------------------------------------------------------- filters
REVISION_RE = re.compile(r"\b(?:rev(?:ision)?\.?)\s+([A-Z])\b", re.I)


def mentioned_revision(question: str) -> Optional[str]:
    """'What was the limit in Revision B?' -> 'B'."""
    m = REVISION_RE.search(question or "")
    return m.group(1).upper() if m else None


@dataclass(frozen=True)
class Filters:
    product_family: Optional[str] = None
    revision_policy: str = "effective"      # effective | all | <explicit revision letter>

    def as_dict(self) -> dict:
        return {"product_family": self.product_family, "revision_policy": self.revision_policy}


def acl_allowed(principal: Optional[Principal], chunk: DocChunk) -> bool:
    """Security trimming. Delegates to the one policy point (pg_common.authz). Empty ACL -> nobody."""
    return authz.can_read_doc(principal, chunk.acl_groups)


def _revision_ok(c: DocChunk, policy: str, revs_by_doc: dict[str, set[str]]) -> bool:
    if policy == "all":
        return True
    if policy == "effective":
        return not c.superseded
    # explicit revision: that revision of documents that have it, plus the effective revision of every document
    # (so the answer can say which one is in force); other documents keep their effective revision only
    if c.revision == policy and policy in revs_by_doc.get(c.doc_id, set()):
        return True
    return not c.superseded


def allowed_positions(index: IndexArtifact, principal: Optional[Principal], filters: Filters) -> tuple[list[int], int]:
    """Positions of chunks the principal may read AND that pass the metadata filters. Returns (positions, trimmed_by_acl)."""
    revs: dict[str, set[str]] = {}
    for c in index.chunks:
        revs.setdefault(c.doc_id, set()).add(c.revision)
    out, trimmed = [], 0
    for i, c in enumerate(index.chunks):
        if not acl_allowed(principal, c):           # mandatory: there is no argument that turns this off
            trimmed += 1
            continue
        if filters.product_family and c.product_family not in ("*", filters.product_family):
            continue
        if not _revision_ok(c, filters.revision_policy, revs):
            continue
        out.append(i)
    return out, trimmed


# ----------------------------------------------------------------------------- sparse
class BM25Retriever:
    """Okapi BM25 over stemmed content words (own implementation so it can score only the allowed chunks)."""
    name = "bm25"

    def __init__(self, index: IndexArtifact, k1: float = 1.2, b: float = 0.75) -> None:
        self.index = index
        self.k1, self.b = k1, b
        self.docs = [Counter(terms(_index_text(c))) for c in index.chunks]
        self.lens = np.array([sum(d.values()) for d in self.docs], dtype=float)
        self.avgdl = float(self.lens.mean()) if len(self.lens) else 1.0
        df: Counter = Counter()
        for d in self.docs:
            df.update(d.keys())
        n = len(self.docs)
        self.idf = {t: math.log(1 + (n - f + 0.5) / (f + 0.5)) for t, f in df.items()}

    def scores(self, query_terms: list[str], positions: Sequence[int]) -> np.ndarray:
        out = np.zeros(len(positions))
        for j, i in enumerate(positions):
            d = self.docs[i]
            norm = self.k1 * (1 - self.b + self.b * self.lens[i] / self.avgdl)
            s = 0.0
            for t in query_terms:
                f = d.get(t, 0)
                if f:
                    s += self.idf.get(t, 0.0) * f * (self.k1 + 1) / (f + norm)
            out[j] = s
        return out

    def rank(self, query: str, positions: Sequence[int], n: int, extra_terms: Sequence[str] = ()) -> list[tuple[int, float]]:
        q = unique(terms(query) + list(extra_terms))
        sc = self.scores(q, positions)
        order = sorted(range(len(positions)), key=lambda j: (-sc[j], positions[j]))
        return [(positions[j], float(sc[j])) for j in order[:n] if sc[j] > 0]


# ----------------------------------------------------------------------------- dense
class Embedder(Protocol):
    name: str

    def fit(self, texts: list[str]) -> None: ...

    def embed(self, texts: list[str]) -> np.ndarray: ...


class TfidfSvdEmbedder:
    """Local dense stand-in: TF-IDF (words + bigrams) -> truncated SVD (LSA), L2-normalised. Deterministic."""
    name = "tfidf-svd"

    def __init__(self, dim: int = 96) -> None:
        self.dim = dim
        self._vec = None
        self._svd = None

    def fit(self, texts: list[str]) -> None:
        from sklearn.decomposition import TruncatedSVD
        from sklearn.feature_extraction.text import TfidfVectorizer

        self._vec = TfidfVectorizer(sublinear_tf=True, ngram_range=(1, 2), min_df=1,
                                    preprocessor=lambda t: " ".join(terms(t)), token_pattern=r"(?u)\b[\w.%-]+\b")
        x = self._vec.fit_transform(texts)
        k = max(2, min(self.dim, x.shape[0] - 1, x.shape[1] - 1))
        self._svd = TruncatedSVD(n_components=k, random_state=0, algorithm="arpack")
        self._svd.fit(x)

    def embed(self, texts: list[str]) -> np.ndarray:
        if self._vec is None:
            raise RuntimeError("fit() first")
        z = self._svd.transform(self._vec.transform(texts))
        n = np.linalg.norm(z, axis=1, keepdims=True)
        return z / np.where(n == 0, 1, n)


class LLMEmbedder:
    """Embeddings from pg_common.llm.LLM.embed (StubLLM: hashed bag of words; Azure OpenAI: the embedding deployment)."""

    def __init__(self, llm) -> None:
        self.llm = llm
        self.name = f"llm:{getattr(llm, 'model', 'unknown')}"

    def fit(self, texts: list[str]) -> None:
        pass

    def embed(self, texts: list[str]) -> np.ndarray:
        z = np.array(self.llm.embed(texts), dtype=float)
        n = np.linalg.norm(z, axis=1, keepdims=True)
        return z / np.where(n == 0, 1, n)


class DenseRetriever:
    name = "dense"

    def __init__(self, index: IndexArtifact, embedder: Optional[Embedder] = None) -> None:
        self.index = index
        self.embedder = embedder or TfidfSvdEmbedder()
        texts = [_index_text(c) for c in index.chunks]
        self.embedder.fit(texts)
        self.matrix = self.embedder.embed(texts) if texts else np.zeros((0, 1))

    def rank(self, query: str, positions: Sequence[int], n: int, extra_terms: Sequence[str] = ()) -> list[tuple[int, float]]:
        if not positions:
            return []
        q = self.embedder.embed([" ".join([query, *extra_terms])])[0]
        sims = self.matrix[list(positions)] @ q
        order = sorted(range(len(positions)), key=lambda j: (-sims[j], positions[j]))
        return [(positions[j], float(sims[j])) for j in order[:n] if sims[j] > 0]


class HybridRetriever:
    name = "hybrid"

    def __init__(self, bm25: BM25Retriever, dense: DenseRetriever, fuse: Optional[Fuse] = None, rrf_k: int = 60) -> None:
        self.bm25, self.dense = bm25, dense
        self.fuse = fuse or (lambda lists: rrf_fuse(lists, k=rrf_k))

    def rank(self, query: str, positions: Sequence[int], n: int, extra_terms: Sequence[str] = ()) -> list[tuple[int, float]]:
        pool = max(n, 50)
        a = [i for i, _ in self.bm25.rank(query, positions, pool, extra_terms)]
        b = [i for i, _ in self.dense.rank(query, positions, pool, extra_terms)]
        return self.fuse([a, b])[:n]


def _index_text(c: DocChunk) -> str:
    """What gets indexed: document title + section titles + text (cheap 'contextual' chunk headers)."""
    return " ".join([c.doc_id, c.title, *c.section_path, c.text])


# Question-form words that say WHAT KIND of answer is wanted, not what it is about. The relevance score ignores them.
QUESTION_WORDS = frozenset(terms("often many much kind type according allowed required used happen happened "
                                 "mean meaning define defined describe explain"))


def ranking_query(question: str) -> str:
    """The revision named in the question becomes a FILTER, so it is taken out of the ranking text."""
    return REVISION_RE.sub(" ", question or "")


# ----------------------------------------------------------------------------- rewriting & decomposition
class QueryRewriter(Protocol):
    def rewrite(self, question: str) -> tuple[str, list[str]]: ...


_DEFINITION_RE = re.compile(r"^\s*what\s+(is|are|does)\s+(an?\s+|the\s+)?[\w\- ]{2,40}(\s+mean)?\s*\??\s*$", re.I)


class GlossaryRewriter:
    """Rule-based: adds glossary synonyms and unit names as extra search terms; a definition question ("What is a
    busbar?") also searches for glossary entries ("term", "meaning"). The question text itself is unchanged."""
    name = "glossary"

    def rewrite(self, question: str) -> tuple[str, list[str]]:
        extra = expand_terms(question)
        if _DEFINITION_RE.match(question or ""):
            extra += terms("term meaning glossary")
        return question, extra


class LLMQueryRewriter:
    """Asks the LLM for extra search keywords (same interface). Output is treated as search terms only, never as policy."""
    name = "llm"

    def __init__(self, llm) -> None:
        self.llm = llm

    def rewrite(self, question: str) -> tuple[str, list[str]]:
        resp = self.llm.complete([
            {"role": "system", "content": "Return up to 8 extra search keywords for the question, comma separated. No sentences."},
            {"role": "user", "content": f"Question: {question}"},
        ], max_tokens=60)
        words = [w.strip() for w in re.split(r"[,\n]", resp.text or "") if w.strip() and len(w) < 40][:8]
        return question, [t for w in words for t in terms(w)]


_SPLIT_RE = re.compile(r"(?<=[?.])\s+|,\s+and\s+|\s+and\s+(?=(?:what|which|how|when|why|who|is|are|should|must)\b)", re.I)


def decompose(question: str) -> list[str]:
    """Split a multi-part question into its clauses. One-part questions come back unchanged (a list of one)."""
    parts = [p.strip(" ,") for p in _SPLIT_RE.split(question or "") if p and len(p.strip().split()) >= 3]
    return parts if len(parts) > 1 else [question]


# ----------------------------------------------------------------------------- reranking & relevance
class LexicalReranker:
    """Cross scorer: idf-weighted share of the question's terms found in the chunk (+ section titles), with a bonus
    for matching numbers/units and the asked product family. Score in [0, 1]. Azure: the semantic ranker plays this role."""
    name = "lexical"

    def __init__(self, idf: dict[str, float]) -> None:
        self.idf = idf
        self.default_idf = max(idf.values()) if idf else 1.0

    def score(self, question: str, chunk: DocChunk, extra_terms: Sequence[str] = (), product_family: Optional[str] = None) -> float:
        q = [t for t in unique(terms(ranking_query(question))) if t not in QUESTION_WORDS]
        if not q:
            return 0.0
        hay = set(terms(_index_text(chunk))) | set(expand_terms(chunk.text))
        w_total = sum(self.idf.get(t, self.default_idf) for t in q)
        w_hit = sum(self.idf.get(t, self.default_idf) for t in q if t in hay or term_synonyms(t) & hay)
        s = w_hit / w_total if w_total else 0.0
        qn = set(numbers(question))
        if qn and qn & set(numbers(chunk.text)):
            s += 0.1
        if product_family and chunk.product_family == product_family:
            s += 0.05
        return min(1.0, s)


# ----------------------------------------------------------------------------- the searcher
@dataclass
class SearchConfig:
    retriever: str = "hybrid"              # bm25 | dense | hybrid
    k: int = 4                             # hits passed on to generation
    candidates: int = 20                   # first-stage depth (what the reranker sees)
    rerank: bool = True
    cutoff: float = 0.0                    # relevance threshold on the reranker score (0 = keep everything)
    rewrite: bool = False                  # glossary rewriter
    decompose: bool = False
    use_filters: bool = True               # product family + revision policy (the ACL filter is ALWAYS applied)
    rrf_k: int = 60


@dataclass
class SearchResult:
    query: str
    hits: list[RetrievalHit]                       # final (after rerank + cut-off)
    candidates: list[RetrievalHit]                 # first stage (before rerank + cut-off)
    filters: dict = field(default_factory=dict)
    sub_queries: list[str] = field(default_factory=list)
    extra_terms: list[str] = field(default_factory=list)
    trimmed_by_acl: int = 0
    restricted_match: bool = False                 # restricted content would have matched (audit only, never shown)
    authorised: bool = True
    timings_ms: dict = field(default_factory=dict)


class Searcher:
    """The local retrieval pipeline over one IndexArtifact. Same interface as pg_rag.azure_search.AzureSearchRetriever."""

    def __init__(self, index: IndexArtifact, config: Optional[SearchConfig] = None, *, embedder: Optional[Embedder] = None,
                 fuse: Optional[Fuse] = None, rewriter: Optional[QueryRewriter] = None) -> None:
        self.index = index
        self.config = config or SearchConfig()
        self.bm25 = BM25Retriever(index)
        self._embedder = embedder
        self._dense: Optional[DenseRetriever] = None
        self._fuse = fuse
        self.reranker = LexicalReranker(self.bm25.idf)
        self.rewriter = rewriter or GlossaryRewriter()
        if self.config.retriever in ("dense", "hybrid"):
            _ = self.dense                     # fit the dense model now, so ask() latency does not include index building

    @property
    def dense(self) -> DenseRetriever:
        if self._dense is None:
            self._dense = DenseRetriever(self.index, self._embedder)
        return self._dense

    def _first_stage(self):
        r = self.config.retriever
        if r == "bm25":
            return self.bm25
        if r == "dense":
            return self.dense
        if r == "hybrid":
            return HybridRetriever(self.bm25, self.dense, fuse=self._fuse, rrf_k=self.config.rrf_k)
        raise ValueError(f"unknown retriever '{r}' (bm25 | dense | hybrid)")

    def search(self, query: str, principal: Optional[Principal], *, k: Optional[int] = None,
               product_family: Optional[str] = None, revision: Optional[str] = None) -> SearchResult:
        cfg = self.config
        k = k or cfg.k
        t: dict[str, float] = {}
        with span("rag.retrieve", retriever=cfg.retriever, k=k, rerank=cfg.rerank, cutoff=cfg.cutoff) as sp:
            ok, reason = authz.is_allowed(principal, "criteria.read")
            if not ok:
                sp.set_attribute("authorised", False)
                _audit_deny(principal, "criteria.read", "knowledge/criteria", reason)
                return SearchResult(query, [], [], authorised=False)
            # 2. filters (pre-retrieval)
            t0 = time.perf_counter()
            if cfg.use_filters:
                policy = revision or mentioned_revision(query) or "effective"
                filters = Filters(product_family=product_family, revision_policy=policy)
            else:
                filters = Filters(product_family=None, revision_policy="all")
            with span("rag.retrieve.filter", **filters.as_dict()) as fs:
                positions, trimmed = allowed_positions(self.index, principal, filters)
                fs.set_attribute("allowed", len(positions))
                fs.set_attribute("trimmed_by_acl", trimmed)
            t["filter"] = _ms(t0)
            # 3. rewrite / decompose
            t0 = time.perf_counter()
            extra: list[str] = []
            if cfg.rewrite:
                _, extra = self.rewriter.rewrite(query)
            rq = ranking_query(query)
            subs = decompose(rq) if cfg.decompose else [rq]
            t["rewrite"] = _ms(t0)
            # 4. first stage
            t0 = time.perf_counter()
            with span("rag.retrieve.first_stage", retriever=cfg.retriever, sub_queries=len(subs)):
                stage = self._first_stage()
                if len(subs) == 1:
                    ranked = stage.rank(rq, positions, cfg.candidates, extra)
                else:
                    lists = [[i for i, _ in stage.rank(q, positions, cfg.candidates, extra)] for q in [rq, *subs]]
                    ranked = rrf_fuse(lists, k=cfg.rrf_k)[: cfg.candidates]
            t["first_stage"] = _ms(t0)
            cands = [RetrievalHit(chunk=self.index.chunks[i], score=round(s, 6), retriever=cfg.retriever, rank=r)
                     for r, (i, s) in enumerate(ranked, start=1)]
            # 5. rerank + 6. cut-off
            t0 = time.perf_counter()
            with span("rag.retrieve.rerank", enabled=cfg.rerank, cutoff=cfg.cutoff) as rs:
                scored = []
                for h in cands:
                    rel = self.reranker.score(query, h.chunk, extra, product_family)
                    if len(subs) > 1:
                        rel = max([rel] + [self.reranker.score(q, h.chunk, extra, product_family) for q in subs])
                    scored.append((h, rel))
                if cfg.rerank:
                    scored.sort(key=lambda hs: (-hs[1], hs[0].rank))
                kept = [(h, rel) for h, rel in scored if rel >= cfg.cutoff]
                hits = [RetrievalHit(chunk=h.chunk, score=round(rel, 6), retriever="rerank" if cfg.rerank else h.retriever,
                                     rank=r) for r, (h, rel) in enumerate(kept[:k], start=1)]
                rs.set_attribute("kept", len(hits))
            t["rerank"] = _ms(t0)
            restricted = False
            if trimmed:
                restricted = self._restricted_would_match(query, principal, filters, cfg.cutoff, extra)
                if restricted:
                    _audit_deny(principal, "criteria.read_restricted", "knowledge/restricted",
                                "document-level security trimming removed matching restricted content",
                                detail={"query_terms": len(terms(query))})
            sp.set_attribute("hits", len(hits))
            sp.set_attribute("top_chunk", hits[0].chunk.chunk_id if hits else "")
            return SearchResult(query, hits, cands, filters=filters.as_dict(), sub_queries=subs if len(subs) > 1 else [],
                                extra_terms=extra, trimmed_by_acl=trimmed, restricted_match=restricted, timings_ms=t)

    def _restricted_would_match(self, query: str, principal: Optional[Principal], filters: Filters, cutoff: float,
                                extra: list[str]) -> bool:
        """Audit-only check: would a chunk the principal may NOT read have been relevant? Never returned to the caller."""
        hidden = [i for i, c in enumerate(self.index.chunks) if not acl_allowed(principal, c)]
        for i, _ in self.bm25.rank(query, hidden, 3, extra):
            if self.reranker.score(query, self.index.chunks[i], extra) >= max(cutoff, 0.5):
                return True
        return False


def _ms(t0: float) -> float:
    return round((time.perf_counter() - t0) * 1000, 3)


def _audit_deny(principal: Optional[Principal], action: str, resource: str, reason: str, detail: Optional[dict] = None) -> None:
    try:
        audit.record(AuditEvent(actor_id=principal.id if principal else "anonymous",
                                actor_kind=principal.kind if principal else "user", action=action, resource=resource,
                                decision="deny", reason=reason, trace_id=current_trace_id(), detail=detail or {}))
    except Exception:  # noqa: BLE001 - audit failure must not turn a deny into an allow; the caller still gets nothing
        pass

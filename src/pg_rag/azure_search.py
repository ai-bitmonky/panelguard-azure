"""Production adapter: Azure AI Search (hybrid BM25 + vector, semantic ranker, OData security filter), keyless.

Checked against the installed azure-search-documents 12.1.0:
  SearchClient(endpoint, index_name, credential)                      credential = DefaultAzureCredential() (Entra ID)
  SearchClient.search(search_text=..., filter=..., top=..., select=[...], query_type="semantic",
                      semantic_configuration_name=..., vector_queries=[VectorizedQuery(vector=..., k_nearest_neighbors=...,
                      fields="content_vector")], vector_filter_mode="preFilter")
  azure.search.documents.indexes.models.SearchIndex(mapping)          accepts the REST JSON below

Security trimming follows Microsoft Learn "Security filters for trimming results": a filterable Collection(Edm.String)
field holding group ids and the filter  acl_groups/any(g: search.in(g, '<groups>', ','))  on EVERY query.
This adapter builds that filter itself from the principal (never from the caller or the prompt), refuses to query
when the principal has no groups, and re-checks the ACL on every returned document (defence in depth).

Only unit-tested with a fake client (tests/rag/test_azure_adapter.py). It has NOT been run against a live service.
"""
from __future__ import annotations

import base64
import json
import re
import time
from pathlib import Path
from typing import Any, Optional

from pg_common import authz
from pg_common.schemas import DocChunk, Principal, RetrievalHit
from pg_common.tracing import span

from .retrieve import SearchResult, _audit_deny, mentioned_revision, ranking_query

SCHEMA_PATH = Path(__file__).resolve().parent / "azure" / "index.schema.json"
VECTOR_FIELD = "content_vector"
SEMANTIC_CONFIG = "pg-semantic"
VECTOR_PROFILE = "pg-vector-profile"
SELECT_FIELDS = ["id", "chunk_id", "doc_id", "title", "content", "section_path", "revision", "superseded", "effective_date",
                 "product_family", "kind", "page", "parent_id", "acl_groups", "source_path"]
_SAFE_VALUE = re.compile(r"^[A-Za-z0-9._@\-]+$")


def index_schema(name: str = "pg-knowledge", dimensions: int = 1536) -> dict:
    """REST JSON of the index (the same shape SearchIndex(mapping) accepts). dimensions: 1536 = text-embedding-3-small."""
    s = lambda n, **kw: {"name": n, "type": "Edm.String", **kw}  # noqa: E731
    return {
        "name": name,
        "fields": [
            s("id", key=True, filterable=True, retrievable=True),
            s("chunk_id", filterable=True, retrievable=True),
            s("doc_id", filterable=True, facetable=True, retrievable=True),
            s("title", searchable=True, retrievable=True),
            s("section", searchable=True, retrievable=True),
            {"name": "section_path", "type": "Collection(Edm.String)", "retrievable": True},
            s("content", searchable=True, retrievable=True, analyzer="en.microsoft"),
            s("revision", filterable=True, facetable=True, retrievable=True),
            {"name": "superseded", "type": "Edm.Boolean", "filterable": True, "retrievable": True},
            s("effective_date", filterable=True, sortable=True, retrievable=True),
            s("product_family", filterable=True, facetable=True, retrievable=True),
            s("kind", filterable=True, retrievable=True),
            {"name": "page", "type": "Edm.Int32", "filterable": True, "retrievable": True},
            s("parent_id", filterable=True, retrievable=True),
            s("source_path", retrievable=True),
            # Security trimming field. Retrievable so the client can re-check every hit (group names are not secret here).
            {"name": "acl_groups", "type": "Collection(Edm.String)", "filterable": True, "retrievable": True},
            {"name": VECTOR_FIELD, "type": "Collection(Edm.Single)", "searchable": True, "retrievable": False,
             "dimensions": dimensions, "vectorSearchProfile": VECTOR_PROFILE},
        ],
        "vectorSearch": {
            "algorithms": [{"name": "pg-hnsw", "kind": "hnsw",
                            "hnswParameters": {"metric": "cosine", "m": 4, "efConstruction": 400, "efSearch": 500}}],
            "profiles": [{"name": VECTOR_PROFILE, "algorithm": "pg-hnsw"}],
        },
        "semantic": {
            "defaultConfiguration": SEMANTIC_CONFIG,
            "configurations": [{"name": SEMANTIC_CONFIG, "prioritizedFields": {
                "titleField": {"fieldName": "title"},
                "prioritizedContentFields": [{"fieldName": "content"}],
                "prioritizedKeywordsFields": [{"fieldName": "section"}]}}],
        },
    }


def write_schema(path: Path = SCHEMA_PATH, **kw: Any) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(index_schema(**kw), indent=2) + "\n", encoding="utf-8")
    return path


def sdk_index(schema: Optional[dict] = None) -> Any:
    """The schema as an azure-search-documents SearchIndex (pass it to SearchIndexClient.create_or_update_index)."""
    from azure.search.documents.indexes.models import SearchIndex

    return SearchIndex(schema or index_schema())


def document_key(chunk_id: str) -> str:
    """Azure Search keys allow letters, digits, '_', '-', '='. Chunk ids contain ':' so they are base64url-encoded."""
    return base64.urlsafe_b64encode(chunk_id.encode()).decode()


def to_search_document(chunk: DocChunk, vector: Optional[list[float]] = None) -> dict:
    doc = {"id": document_key(chunk.chunk_id), "chunk_id": chunk.chunk_id, "doc_id": chunk.doc_id, "title": chunk.title,
           "section": " > ".join(chunk.section_path), "section_path": list(chunk.section_path), "content": chunk.text,
           "revision": chunk.revision, "superseded": chunk.superseded, "effective_date": chunk.effective_date,
           "product_family": chunk.product_family, "kind": chunk.kind, "page": chunk.page, "parent_id": chunk.parent_id,
           "source_path": chunk.source_path, "acl_groups": list(chunk.acl_groups)}
    if vector is not None:
        doc[VECTOR_FIELD] = list(vector)
    return doc


def _quote(v: str) -> str:
    if not _SAFE_VALUE.match(v or ""):
        raise ValueError(f"unsafe value for an OData filter: {v!r}")
    return v


def acl_filter(groups: list[str]) -> Optional[str]:
    """acl_groups/any(g: search.in(g, 'a,b', ',')) ; None when there are no groups (the caller must then return nothing)."""
    gs = sorted({_quote(g) for g in groups if g})
    if not gs:
        return None
    return f"acl_groups/any(g: search.in(g, '{','.join(gs)}', ','))"


def build_filter(principal: Optional[Principal], *, product_family: Optional[str] = None,
                 revision_policy: str = "effective") -> Optional[str]:
    """The full OData filter. The ACL clause is always first and always present; None means 'do not search'."""
    if principal is None:
        return None
    acl = acl_filter(principal.groups)
    if acl is None:
        return None
    parts = [acl]
    if product_family:
        parts.append(f"(product_family eq '{_quote(product_family)}' or product_family eq '*')")
    if revision_policy == "effective":
        parts.append("superseded eq false")
    elif revision_policy != "all":
        parts.append(f"(superseded eq false or revision eq '{_quote(revision_policy)}')")
    return " and ".join(parts)


def _default_client(endpoint: str, index_name: str) -> Any:
    from azure.identity import DefaultAzureCredential
    from azure.search.documents import SearchClient

    return SearchClient(endpoint=endpoint, index_name=index_name, credential=DefaultAzureCredential())


class AzureSearchRetriever:
    """Same interface as pg_rag.retrieve.Searcher, so RagKnowledgeAssistant(searcher=AzureSearchRetriever(...)) works."""

    def __init__(self, endpoint: Optional[str] = None, index_name: Optional[str] = None, *, client: Any = None,
                 embed: Any = None, k: int = 4, candidates: int = 50, semantic: bool = True,
                 semantic_configuration: str = SEMANTIC_CONFIG) -> None:
        from pg_common.config import get_settings

        s = get_settings()
        self.endpoint = endpoint or s.azure_search_endpoint
        self.index_name = index_name or s.azure_search_index
        self._client = client
        self.embed = embed                     # callable(list[str]) -> list[list[float]] (e.g. AzureOpenAILLM().embed)
        self.k, self.candidates = k, candidates
        self.semantic, self.semantic_configuration = semantic, semantic_configuration

    @property
    def client(self) -> Any:
        if self._client is None:
            if not self.endpoint or not self.index_name:
                raise RuntimeError("set AZURE_SEARCH_ENDPOINT and AZURE_SEARCH_INDEX (or pass endpoint/index_name)")
            self._client = _default_client(self.endpoint, self.index_name)
        return self._client

    def search(self, query: str, principal: Optional[Principal], *, k: Optional[int] = None,
               product_family: Optional[str] = None, revision: Optional[str] = None) -> SearchResult:
        k = k or self.k
        policy = revision or mentioned_revision(query) or "effective"
        with span("rag.retrieve.azure_search", k=k, semantic=self.semantic, revision_policy=policy) as sp:
            ok, reason = authz.is_allowed(principal, "criteria.read")
            if not ok:
                _audit_deny(principal, "criteria.read", "knowledge/criteria", reason)
                return SearchResult(query, [], [], authorised=False)
            flt = build_filter(principal, product_family=product_family, revision_policy=policy)
            filters = {"product_family": product_family, "revision_policy": policy, "odata": flt}
            if flt is None:                         # no groups -> no documents. Never send an unfiltered query.
                return SearchResult(query, [], [], filters=filters)
            kwargs: dict[str, Any] = {"search_text": ranking_query(query), "filter": flt, "top": k, "select": SELECT_FIELDS}
            if self.semantic:
                kwargs.update(query_type="semantic", semantic_configuration_name=self.semantic_configuration)
            if self.embed is not None:
                from azure.search.documents.models import VectorizedQuery

                vec = self.embed([query])[0]
                kwargs.update(vector_queries=[VectorizedQuery(vector=list(vec), k_nearest_neighbors=self.candidates,
                                                              fields=VECTOR_FIELD)], vector_filter_mode="preFilter")
            t0 = time.perf_counter()
            results = list(self.client.search(**kwargs))
            took = round((time.perf_counter() - t0) * 1000, 3)
            hits: list[RetrievalHit] = []
            groups = set(principal.groups) if principal else set()
            for doc in results:
                if not groups & set(doc.get("acl_groups") or []):     # second check on the client side; fail closed
                    _audit_deny(principal, "criteria.read_restricted", f"doc/{doc.get('doc_id')}",
                                "search service returned a document outside the principal's groups; dropped")
                    continue
                chunk = DocChunk(chunk_id=doc.get("chunk_id") or doc["id"], doc_id=doc["doc_id"], title=doc.get("title", ""),
                                 product_family=doc.get("product_family") or "*", revision=doc.get("revision") or "?",
                                 effective_date=doc.get("effective_date"), superseded=bool(doc.get("superseded")),
                                 section_path=list(doc.get("section_path") or []), page=doc.get("page"),
                                 kind=doc.get("kind") or "text", text=doc.get("content", ""), parent_id=doc.get("parent_id"),
                                 acl_groups=list(doc.get("acl_groups") or []), source_path=doc.get("source_path") or "")
                score = doc.get("@search.reranker_score") or doc.get("@search.score") or 0.0
                hits.append(RetrievalHit(chunk=chunk, score=float(score), retriever="azure-semantic" if self.semantic
                                         else "azure-hybrid", rank=len(hits) + 1))
            sp.set_attribute("hits", len(hits))
            return SearchResult(query, hits[:k], hits, filters=filters, timings_ms={"azure_search": took})

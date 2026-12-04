"""Azure AI Search adapter with a FAKE client (no network): the ACL filter is always present."""
import json

import pytest

from pg_rag import azure_search as az
from pg_rag.assistant import DEFAULT_CONFIG, RagKnowledgeAssistant


class FakeSearchClient:
    def __init__(self, docs):
        self.docs = docs
        self.calls = []

    def search(self, search_text=None, **kwargs):
        self.calls.append({"search_text": search_text, **kwargs})
        return iter(self.docs)


def _doc(doc_id="IC-EL-001", groups=("all-employees",), text="Reject if crack length > 10 mm.", rev="C"):
    return {"id": az.document_key(f"{doc_id}:{rev}:5-1-cracks:2"), "chunk_id": f"{doc_id}:{rev}:5-1-cracks:2",
            "doc_id": doc_id, "title": "EL inspection acceptance criteria", "content": text,
            "section_path": ["5 Acceptance criteria", "5.1 Cracks"], "revision": rev, "superseded": False,
            "effective_date": "2026-10-01", "product_family": "*", "kind": "text", "page": None, "parent_id": None,
            "acl_groups": list(groups), "source_path": "corpus/x.md", "@search.score": 3.2, "@search.reranker_score": 2.9}


def test_filter_always_has_acl_clause(principals):
    fake = FakeSearchClient([_doc()])
    r = az.AzureSearchRetriever("https://x.search.windows.net", "pg-knowledge", client=fake, embed=lambda t: [[0.1, 0.2]])
    res = r.search("What is the crack limit in Revision B?", principals["op.asha"], product_family="mono")
    call = fake.calls[0]
    assert call["filter"].startswith("acl_groups/any(g: search.in(g, 'all-employees', ','))")
    assert "(product_family eq 'mono' or product_family eq '*')" in call["filter"]
    assert "(superseded eq false or revision eq 'B')" in call["filter"]
    assert "Revision B" not in call["search_text"]
    assert call["query_type"] == "semantic" and call["semantic_configuration_name"] == az.SEMANTIC_CONFIG
    vq = call["vector_queries"][0]
    assert vq.fields == az.VECTOR_FIELD and vq.k_nearest_neighbors == 50 and call["vector_filter_mode"] == "preFilter"
    assert res.hits and res.hits[0].score == 2.9


def test_every_query_shape_carries_the_acl(principals):
    for who in ("op.asha", "qe.rahul", "aud.meera", "agent.investigator"):
        fake = FakeSearchClient([])
        r = az.AzureSearchRetriever("e", "i", client=fake, semantic=False)
        for rev in (None, "B", "all"):
            r.search("crack limit", principals[who], revision=rev)
        groups = ",".join(sorted(principals[who].groups))
        assert all(c["filter"].startswith(f"acl_groups/any(g: search.in(g, '{groups}', ','))") for c in fake.calls)


def test_no_groups_means_no_query():
    from pg_common.schemas import Principal, Role

    fake = FakeSearchClient([_doc()])
    r = az.AzureSearchRetriever("e", "i", client=fake)
    res = r.search("crack", Principal(id="u", roles=[Role.OPERATOR], groups=[]))
    assert res.hits == [] and fake.calls == []
    res = r.search("crack", None)
    assert res.hits == [] and not res.authorised and fake.calls == []


def test_unsafe_group_name_is_refused():
    from pg_common.schemas import Principal, Role

    r = az.AzureSearchRetriever("e", "i", client=FakeSearchClient([]))
    with pytest.raises(ValueError):
        r.search("crack", Principal(id="u", roles=[Role.OPERATOR], groups=["x') or true or ('"]))


def test_client_side_recheck_drops_foreign_documents(principals):
    fake = FakeSearchClient([_doc("SQA-PV-007", groups=("supplier-quality",), text="Chargeback 2.5%"), _doc()])
    res = az.AzureSearchRetriever("e", "i", client=fake).search("limits", principals["op.asha"])
    assert [h.chunk.doc_id for h in res.hits] == ["IC-EL-001"]


def test_assistant_runs_on_the_adapter(principals):
    fake = FakeSearchClient([_doc()])
    ka = RagKnowledgeAssistant(DEFAULT_CONFIG, searcher=az.AzureSearchRetriever("e", "i", client=fake))
    ans = ka.ask("What is the crack length limit?", principals["op.asha"])
    assert not ans.abstained and "10 mm" in ans.text and ans.citations[0].chunk_id == "IC-EL-001:C:5-1-cracks:2"


def test_schema_file_matches_code_and_sdk():
    assert json.loads(az.SCHEMA_PATH.read_text()) == az.index_schema()
    idx = az.sdk_index()
    d = idx.as_dict()
    acl = next(f for f in d["fields"] if f["name"] == "acl_groups")
    assert acl["filterable"] is True and acl["type"] == "Collection(Edm.String)"
    assert d["semantic"]["configurations"][0]["name"] == az.SEMANTIC_CONFIG
    assert ":" not in az.document_key("IC-EL-001:C:5-1-cracks:2")
    doc = az.to_search_document(__import__("pg_rag.chunk", fromlist=["x"]).build_index(write=False).chunks[0], [0.0, 1.0])
    assert set(doc) - {"content_vector"} == {f["name"] for f in az.index_schema()["fields"]} - {"content_vector"}

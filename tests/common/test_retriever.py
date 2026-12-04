from pg_common.knowledge import BaselineKnowledgeAssistant, KnowledgeAssistant, get_knowledge_assistant
from pg_common.retriever_baseline import get_baseline_retriever


def test_crack_question_finds_ic_el_001(principals):
    hits = get_baseline_retriever().search("What is the crack length limit for rejecting a cell?", principals["op.asha"], k=5)
    assert hits and hits[0].chunk.doc_id == "IC-EL-001"


def test_restricted_doc_trimmed(principals):
    r = get_baseline_retriever()
    q = "micro-crack incidence per lot supplier quality agreement"
    assert all(h.chunk.doc_id != "SQA-PV-007" for h in r.search(q, principals["op.asha"], k=10))
    assert any(h.chunk.doc_id == "SQA-PV-007" for h in r.search(q, principals["aud.meera"], k=10))
    a = r.answer("What micro-crack incidence per lot does the supplier quality agreement allow?", principals["aud.meera"])
    assert not a.abstained and "0.5%" in a.text and a.citations[0].doc_id == "SQA-PV-007"


def test_abstains_on_out_of_scope(principals):
    a = get_baseline_retriever().answer("What is the warranty period for finished solar modules?", principals["qe.rahul"])
    assert a.abstained and a.abstain_reason == "no_evidence"


def test_knowledge_seam(principals, monkeypatch):
    monkeypatch.setenv("PG_KNOWLEDGE", "baseline")
    ka = get_knowledge_assistant()
    assert isinstance(ka, BaselineKnowledgeAssistant) and isinstance(ka, KnowledgeAssistant)
    a = ka.ask("What is the crack length limit?", principals["qe.rahul"], revision="C")
    assert "10 mm" in a.text and all(c.revision == "C" for c in a.citations)

import asyncio
import json
import math
from types import SimpleNamespace

import pytest

from pg_common import tracing
from pg_common.config import Settings
from pg_common.llm import NO_ANSWER, AzureOpenAILLM, LLMScriptExhausted, LLMTimeout, StubLLM, approx_tokens, get_llm

CTX = ("[[chunk:IC-EL-001@C#p1]] Reject if crack length > 10 mm. Reject any crack touching a busbar. [[/chunk]]\n"
       "[[chunk:MNT-EL-020@A#p1]] Clean the lens every 7 days. [[/chunk]]\n")


def test_stub_extractive_cites_chunks():
    r = StubLLM().complete([{"role": "user", "content": CTX + "Question: What is the crack length limit?"}])
    assert "10 mm" in r.text and "[IC-EL-001@C#p1]" in r.text
    assert r.usage["prompt_tokens"] > 0 and r.model.startswith("stub")


def test_stub_no_answer():
    assert StubLLM().complete([{"role": "user", "content": CTX + "Question: Who won the cricket final?"}]).text == NO_ANSWER
    assert StubLLM().complete([{"role": "user", "content": "Question: anything"}]).text == NO_ANSWER


def test_stub_json_schema_mode():
    schema = {"type": "object", "properties": {"answer": {"type": "string"}, "chunk_ids": {"type": "array"}}}
    out = StubLLM().complete([{"role": "user", "content": CTX + "Question: How often to clean the lens?"}],
                             json_schema=schema).json()
    assert out["chunk_ids"] == ["MNT-EL-020@A#p1"] and "7 days" in out["answer"]


def test_stub_scripted_and_exhausted():
    llm = StubLLM(script=["hello", {"tool": "get_maintenance_log", "args": {"station_id": "EL-03"}}])
    assert llm.complete([{"role": "user", "content": "x"}]).text == "hello"
    assert json.loads(llm.complete([{"role": "user", "content": "x"}]).text)["tool"] == "get_maintenance_log"
    with pytest.raises(LLMScriptExhausted):
        llm.complete([{"role": "user", "content": "x"}])
    assert len(llm.calls) == 3


def test_stub_faults():
    llm = StubLLM(fault=["timeout", "malformed_json", None])
    with pytest.raises(LLMTimeout):
        llm.complete([{"role": "user", "content": "x"}])
    with pytest.raises(ValueError):
        llm.complete([{"role": "user", "content": "x"}]).json()
    assert llm.complete([{"role": "user", "content": CTX + "Question: crack length limit?"}]).text != NO_ANSWER


def test_embed_deterministic_and_normalised():
    a, b = StubLLM().embed(["lens haze on EL-03", "lens haze on EL-03"])
    assert a == b and len(a) == 256 and math.isclose(sum(x * x for x in a), 1.0, rel_tol=1e-9)
    assert approx_tokens("abcdefgh") == 2


def test_azure_adapter_with_fake_client():
    calls = {}

    class Completions:
        def create(self, **kw):
            calls.update(kw)
            msg = SimpleNamespace(content="ok")
            return SimpleNamespace(choices=[SimpleNamespace(message=msg)], usage=SimpleNamespace(prompt_tokens=5, completion_tokens=1),
                                   model="gpt-x")

    class Embeddings:
        def create(self, **kw):
            return SimpleNamespace(data=[SimpleNamespace(embedding=[0.1, 0.2]) for _ in kw["input"]])

    fake = SimpleNamespace(chat=SimpleNamespace(completions=Completions()), embeddings=Embeddings())
    s = Settings(llm="azure", azure_openai_endpoint="https://example.invalid", azure_openai_chat_deployment="chat",
                 azure_openai_embed_deployment="emb")
    llm = AzureOpenAILLM(s, client=fake)
    r = llm.complete([{"role": "user", "content": "hi"}], json_schema={"title": "o", "type": "object"})
    assert r.text == "ok" and r.usage == {"prompt_tokens": 5, "completion_tokens": 1}
    assert calls["model"] == "chat" and calls["response_format"]["type"] == "json_schema"
    assert llm.embed(["a", "b"]) == [[0.1, 0.2], [0.1, 0.2]]
    assert isinstance(get_llm(Settings()), StubLLM)
    with pytest.raises(ValueError):
        get_llm(Settings(llm="gpt"))


def test_nested_spans_and_async():
    tracing.init_tracing("t", exporter="memory")
    with tracing.span("outer", a=1):
        tid = tracing.current_trace_id()
        with tracing.span("inner", secret="token=abc123"):
            assert tracing.current_trace_id() == tid

    async def work(n):
        with tracing.span(f"task{n}"):
            await asyncio.sleep(0)
            return tracing.current_trace_id()

    async def main():
        with tracing.span("root"):
            return await asyncio.gather(work(1), work(2)), tracing.current_trace_id()

    ids, root = asyncio.run(main())
    assert ids == [root, root]
    spans = {s["name"]: s for s in tracing.memory_spans()}
    assert spans["inner"]["parent_id"] == spans["outer"]["span_id"]
    assert spans["outer"]["parent_id"] is None and spans["inner"]["duration_ms"] >= 0
    assert spans["task1"]["parent_id"] == spans["root"]["span_id"]


def test_jsonl_exporter_and_azure_fallback(tmp_path):
    tracing.init_tracing("svc", exporter="jsonl", trace_dir=str(tmp_path))
    with tracing.span("x"):
        pass
    rec = json.loads((tmp_path / "svc.jsonl").read_text().splitlines()[0])
    assert rec["name"] == "x" and len(rec["trace_id"]) == 32
    with pytest.warns(RuntimeWarning):
        tracing.init_tracing("svc2", exporter="azure", trace_dir=str(tmp_path))


def test_redact():
    s = tracing.redact("Authorization: Bearer abc.def.ghi api_key=XYZ123 InstrumentationKey=1234;"
                       " mail asha@example.com AccountKey=Zm9vYmFy==")
    for leaked in ("abc.def.ghi", "XYZ123", "1234;", "asha@example.com", "Zm9vYmFy"):
        assert leaked not in s

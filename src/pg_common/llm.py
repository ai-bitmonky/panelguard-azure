"""LLM interface + adapters.

* StubLLM (default, offline, deterministic): extractive answers from context blocks marked
  [[chunk:<id>]] ... [[/chunk]], scripted replies for agent tests, injectable faults for reliability labs.
* AzureOpenAILLM: Azure OpenAI (Microsoft Foundry Models) via the `openai` SDK with keyless Entra ID auth.
  Selected with PG_LLM=azure plus AZURE_OPENAI_* settings. Imported lazily, so the classroom never needs it.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any, Protocol, Union, runtime_checkable

from .config import Settings, get_settings

NO_ANSWER = "NO_ANSWER"
CHUNK_RE = re.compile(r"\[\[chunk:(?P<id>[^\]]+)\]\](?P<body>.*?)\[\[/chunk\]\]", re.S)
_WORD_RE = re.compile(r"[a-z0-9]+(?:[.\-][a-z0-9]+)*")
STOPWORDS = frozenset("""a an and are as at be by can do does for from has have how i if in is it its may me of on or our
should so than that the their them then there these this to was we what when where which who why will with you your
please tell about any all must""".split())


class LLMError(RuntimeError):
    pass


class LLMTimeout(LLMError, TimeoutError):
    pass


class LLMScriptExhausted(LLMError):
    pass


@dataclass
class LLMResponse:
    text: str
    usage: dict[str, int] = field(default_factory=lambda: {"prompt_tokens": 0, "completion_tokens": 0})
    latency_ms: float = 0.0
    model: str = "stub"
    raw: Any = None

    def json(self) -> Any:
        """Parse the text as JSON (raises ValueError on malformed output)."""
        return json.loads(self.text)


@runtime_checkable
class LLM(Protocol):
    def complete(self, messages: list[dict], *, json_schema: dict | None = None, temperature: float = 0,
                 max_tokens: int = 800) -> LLMResponse: ...

    def embed(self, texts: list[str]) -> list[list[float]]: ...


def approx_tokens(text: str) -> int:
    """Rough token estimate (about 4 characters per token for English). Good enough for budgets and cost labs."""
    return max(1, math.ceil(len(text or "") / 4)) if text else 0


def tokenize(text: str) -> list[str]:
    """Lower-case content words (numbers and ids like 'el-03' or '2.5' kept whole); stopwords removed."""
    return [w for w in _WORD_RE.findall((text or "").lower()) if w not in STOPWORDS]


def _stem(w: str) -> str:
    for suf in ("ing", "es", "ed", "s"):
        if len(w) > 4 and w.endswith(suf):
            return w[: -len(suf)]
    return w


def _msg_text(messages: list[dict]) -> str:
    parts = []
    for m in messages:
        c = m.get("content", "")
        if isinstance(c, list):  # OpenAI content parts
            c = " ".join(p.get("text", "") for p in c if isinstance(p, dict))
        parts.append(str(c))
    return "\n".join(parts)


def _split_sentences(text: str) -> list[str]:
    out = []
    for line in re.split(r"\n+", text):
        line = line.strip().strip("|").strip()
        if not line or set(line) <= set("-|: "):
            continue
        out.extend(s.strip() for s in re.split(r"(?<=[.!?])\s+(?=[A-Z0-9])", line) if s.strip())
    return out


ScriptItem = Union[str, dict, list, "LLMResponse", Exception, Callable[[list[dict]], Any]]


class StubLLM:
    """Deterministic offline model.

    StubLLM()                                   extractive mode
    StubLLM(script=["...", {"tool": "x"}])      pops one canned reply per call (dict/list -> JSON text; Exception -> raised;
                                                callable(messages) -> its return value)
    StubLLM(fault="timeout")                    every call fails; fault=["timeout", None] -> per call, in order
                                                kinds: "timeout" (raises LLMTimeout), "malformed_json" (returns broken JSON)
    """

    model = "stub-extractive-1"

    def __init__(self, script: list[ScriptItem] | None = None, *, fault: str | list[str | None] | None = None,
                 threshold: float = 0.3, max_sentences: int = 2, on_exhausted: str = "raise", dim: int = 256) -> None:
        self.script = list(script) if script is not None else None
        self.fault = fault
        self.threshold = threshold
        self.max_sentences = max_sentences
        self.on_exhausted = on_exhausted
        self.dim = dim
        self.calls: list[dict] = []

    # -------------------------------------------------------------- completion
    def _next_fault(self) -> str | None:
        if isinstance(self.fault, list):
            return self.fault.pop(0) if self.fault else None
        return self.fault

    def complete(self, messages: list[dict], *, json_schema: dict | None = None, temperature: float = 0,
                 max_tokens: int = 800) -> LLMResponse:
        t0 = time.perf_counter()
        prompt = _msg_text(messages)
        self.calls.append({"messages": messages, "json_schema": json_schema})
        fault = self._next_fault()
        if fault == "timeout":
            raise LLMTimeout("stub fault: model call timed out")
        if fault == "malformed_json":
            text = '{"answer": "The crack limit is'          # truncated JSON on purpose
        elif fault:
            raise LLMError(f"unknown stub fault '{fault}'")
        elif self.script is not None and (self.script or self.on_exhausted == "raise"):
            if not self.script:
                raise LLMScriptExhausted("StubLLM script has no replies left")
            item = self.script.pop(0)
            if isinstance(item, Exception):
                raise item
            if callable(item) and not isinstance(item, LLMResponse):
                item = item(messages)
            if isinstance(item, LLMResponse):
                return item
            text = item if isinstance(item, str) else json.dumps(item)
        else:
            text, ids = self.extract(prompt)
            if json_schema is not None:
                text = json.dumps(_fill_schema(json_schema, text, ids))
        return LLMResponse(
            text=text,
            usage={"prompt_tokens": approx_tokens(prompt), "completion_tokens": approx_tokens(text)},
            latency_ms=round((time.perf_counter() - t0) * 1000, 3), model=self.model,
        )

    def extract(self, prompt: str) -> tuple[str, list[str]]:
        """Return (answer text, cited chunk ids). Answer = best-overlapping sentences, each followed by [chunk id]."""
        chunks = [(m.group("id").strip(), m.group("body")) for m in CHUNK_RE.finditer(prompt)]
        rest = CHUNK_RE.sub(" ", prompt)
        q = rest
        m = re.search(r"(?im)^\s*question\s*:\s*(.+)$", rest)
        if m:
            q = m.group(1)
        else:  # last non-empty line of the remaining prompt is taken as the question
            lines = [ln for ln in rest.splitlines() if ln.strip()]
            q = lines[-1] if lines else ""
        qset = {_stem(w) for w in tokenize(q)}
        if not chunks or not qset:
            return NO_ANSWER, []
        scored = []
        order = 0
        for cid, body in chunks:
            for sent in _split_sentences(body):
                sset = {_stem(w) for w in tokenize(sent)}
                if not sset:
                    continue
                ov = len(qset & sset) / len(qset)
                scored.append((ov, -order, sent, cid))
                order += 1
        scored.sort(reverse=True)
        best = [s for s in scored if s[0] >= self.threshold][: self.max_sentences]
        if not best:
            return NO_ANSWER, []
        best.sort(key=lambda s: -s[1])  # keep document order
        text = " ".join(f"{s[2]} [{s[3]}]" for s in best)
        ids = list(dict.fromkeys(s[3] for s in best))
        return text, ids

    # -------------------------------------------------------------- embeddings
    def embed(self, texts: list[str]) -> list[list[float]]:
        return [hashed_embedding(t, self.dim) for t in texts]


def hashed_embedding(text: str, dim: int = 256) -> list[float]:
    """Deterministic hashed bag-of-words vector, L2-normalised (all zeros for empty text)."""
    v = [0.0] * dim
    for w in tokenize(text):
        h = hashlib.md5(_stem(w).encode()).digest()
        idx = int.from_bytes(h[:4], "little") % dim
        v[idx] += 1.0 if h[4] & 1 else -1.0
    n = math.sqrt(sum(x * x for x in v))
    return [x / n for x in v] if n else v


def _fill_schema(schema: dict, text: str, ids: list[str]) -> Any:
    t = schema.get("type")
    if t == "object" or "properties" in schema:
        out = {}
        for k, sub in (schema.get("properties") or {}).items():
            st = sub.get("type")
            if st == "string":
                out[k] = text
            elif st == "array":
                out[k] = list(ids)
            elif st == "boolean":
                out[k] = text == NO_ANSWER
            elif st in ("number", "integer"):
                out[k] = 0
            elif st == "object" or "properties" in sub:
                out[k] = _fill_schema(sub, text, ids)
            else:
                out[k] = None
        return out
    return text


class AzureOpenAILLM:
    """Azure OpenAI chat + embeddings with keyless auth (DefaultAzureCredential -> managed identity / az login)."""

    def __init__(self, settings: Settings | None = None, client: Any = None) -> None:
        self.settings = settings or get_settings()
        self._client = client
        self.model = self.settings.azure_openai_chat_deployment or "unset"

    @property
    def client(self) -> Any:
        if self._client is None:
            s = self.settings
            if not s.azure_openai_endpoint or not s.azure_openai_chat_deployment:
                raise LLMError("PG_LLM=azure needs AZURE_OPENAI_ENDPOINT and AZURE_OPENAI_CHAT_DEPLOYMENT")
            from azure.identity import DefaultAzureCredential, get_bearer_token_provider
            from openai import AzureOpenAI

            token_provider = get_bearer_token_provider(DefaultAzureCredential(), "https://cognitiveservices.azure.com/.default")
            self._client = AzureOpenAI(azure_endpoint=s.azure_openai_endpoint, azure_ad_token_provider=token_provider,
                                       api_version=s.azure_openai_api_version)
        return self._client

    def complete(self, messages: list[dict], *, json_schema: dict | None = None, temperature: float = 0,
                 max_tokens: int = 800) -> LLMResponse:
        kwargs: dict[str, Any] = dict(model=self.settings.azure_openai_chat_deployment, messages=messages,
                                      temperature=temperature, max_tokens=max_tokens)
        if json_schema is not None:
            kwargs["response_format"] = {"type": "json_schema",
                                         "json_schema": {"name": json_schema.get("title", "output"), "schema": json_schema}}
        t0 = time.perf_counter()
        try:
            resp = self.client.chat.completions.create(**kwargs)
        except Exception as e:  # map SDK timeouts to our type so callers handle one exception family
            if "timeout" in type(e).__name__.lower():
                raise LLMTimeout(str(e)) from e
            raise
        u = getattr(resp, "usage", None)
        return LLMResponse(
            text=resp.choices[0].message.content or "",
            usage={"prompt_tokens": getattr(u, "prompt_tokens", 0) or 0, "completion_tokens": getattr(u, "completion_tokens", 0) or 0},
            latency_ms=round((time.perf_counter() - t0) * 1000, 3), model=getattr(resp, "model", self.model), raw=resp,
        )

    def embed(self, texts: list[str]) -> list[list[float]]:
        dep = self.settings.azure_openai_embed_deployment
        if not dep:
            raise LLMError("AZURE_OPENAI_EMBED_DEPLOYMENT is not set")
        resp = self.client.embeddings.create(model=dep, input=texts)
        return [list(d.embedding) for d in resp.data]


def get_llm(settings: Settings | None = None) -> LLM:
    """PG_LLM=stub (default) -> StubLLM ; PG_LLM=azure -> AzureOpenAILLM. Unknown values fail loudly."""
    s = settings or get_settings()
    if s.llm == "stub":
        return StubLLM()
    if s.llm == "azure":
        return AzureOpenAILLM(s)
    raise ValueError(f"unknown PG_LLM '{s.llm}' (use 'stub' or 'azure')")

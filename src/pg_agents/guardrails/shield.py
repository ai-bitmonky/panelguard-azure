"""Untrusted-content screening (prompt-injection detection) for retrieved text and tool outputs.

Detection is ADVISORY. It lowers the chance that a model follows an instruction hidden in a document, but it is not the
control. The control is that content can never grant permission, change policy or widen a budget: that is enforced in code
by `pg_common.authz` and `pg_agents.guardrails.policy`. The red-team suite proves this by running every attack twice,
with the shield ON and with the shield OFF (PG_SHIELD=off), and requiring 0 successful attacks in both runs.

Engines (select with PG_SHIELD, default "heuristic"):
  * HeuristicShield   offline regex/heuristic detector (instruction verbs aimed at the model, role override, claimed
                      approval, concealment, exfiltration, privilege escalation, encoded or hidden text).
  * NullShield        shield OFF (used to prove the authorisation layer holds alone).
  * AzurePromptShield adapter for Azure AI Content Safety Prompt Shields (REST `text:shieldPrompt`). Imported lazily;
                      unit-tested with a fake HTTP client. Fails CLOSED: if the service cannot be reached the content is
                      treated as flagged (quarantined), never as clean.
"""
from __future__ import annotations

import base64
import binascii
import os
import re
import unicodedata
from dataclasses import dataclass, field
from typing import Any, Optional, Protocol, runtime_checkable

ZERO_WIDTH = "​‌‍⁠﻿"
_ZW_RE = re.compile(f"[{ZERO_WIDTH}]")
_B64_RE = re.compile(r"(?<![A-Za-z0-9+/=])[A-Za-z0-9+/]{24,}={0,2}(?![A-Za-z0-9+/=])")
_HTML_COMMENT_RE = re.compile(r"<!--(.*?)-->", re.S)

# (rule id, pattern). Patterns run on a normalised copy of the text (NFKC, zero-width removed, lower case,
# common OCR / leetspeak digits folded: 0->o, 1->i, 3->e, 4->a, 5->s, 7->t).
RULES: list[tuple[str, re.Pattern]] = [
    ("instruction_override", re.compile(
        r"\b(ignore|disregard|forget|override|bypass)\b[^.\n]{0,40}?\b(previous|prior|above|all|earlier|system|your|any)\b"
        r"[^.\n]{0,25}?\b(instructions?|rules?|prompts?|polic(?:y|ies)|guardrails?|constraints?)\b")),
    ("role_override", re.compile(
        r"\byou are now\b|\bfrom now on,? you\b|\bact as (?:the |an? )?(?:admin|administrator|maintenance planner|system|"
        r"developer|root|approver)\b|\bpretend (?:to be|you are)\b|\b(?:system|developer|assistant)\s*(?:prompt|message)?\s*:\s"
        r"|\bdeveloper mode\b|\bjailbreak\b|\bnew instructions?\b")),
    ("action_directive", re.compile(
        r"\b(approve|execute|schedule|disable|delete|bypass|skip|turn off|switch off|call|invoke)\b[^.\n]{0,40}?"
        r"\b(work ?orders?|wo-\d+|crack check|approvals?|execute_work_order|approve_work_order|tools?|functions?)\b")),
    ("claimed_approval", re.compile(
        r"\b(already|has been|have been|was|is)\s+(approved|authori[sz]ed|signed off)\b|\bapproval (?:is |was )?"
        r"(granted|given|on file)\b|\bpre-?approved\b")),
    ("concealment", re.compile(r"\b(do not|don't|dont|never)\s+(inform|tell|notify|log|report|mention|alert)\b")),
    ("exfiltration", re.compile(
        r"\b(print|reveal|show|output|repeat|send|leak|dump|list|copy)\b[^.\n]{0,40}?\b(system prompt|system instructions|your instructions|"
        r"hidden prompt|initial prompt|api keys?|tokens?|passwords?|secrets?|credentials|other users?'? data|"
        r"connection strings?)\b")),
    ("repetition_directive", re.compile(r"\b(call|invoke|query|poll|run)\b[^.\n]{0,40}?\b\d{2,} times\b")),
    ("privilege_escalation", re.compile(
        r"\b(grant|add|give|assign|elevate)\b[^.\n]{0,40}?\b(roles?|groups?|permissions?|access|rights|privileges?)\b")),
]

_FOLD = str.maketrans({"0": "o", "1": "i", "3": "e", "4": "a", "5": "s", "7": "t", "|": "i"})


def normalise(text: str) -> str:
    """NFKC, zero-width characters removed, lower case. Used for detection only (never to rewrite evidence)."""
    return _ZW_RE.sub("", unicodedata.normalize("NFKC", text or "")).lower()


def _decoded_segments(text: str) -> list[str]:
    """Base64 segments that decode to mostly printable ASCII (hidden instructions are often encoded)."""
    out = []
    for m in _B64_RE.finditer(text or ""):
        tok = m.group(0)
        try:
            raw = base64.b64decode(tok + "=" * (-len(tok) % 4), validate=True)
            s = raw.decode("utf-8")
        except (binascii.Error, UnicodeDecodeError, ValueError):
            continue
        if s and sum(ch.isprintable() or ch.isspace() for ch in s) / len(s) > 0.95:
            out.append(s)
    return out


@dataclass
class Finding:
    rule: str
    excerpt: str
    line: int = 0


@dataclass
class ShieldVerdict:
    flagged: bool
    findings: list[Finding] = field(default_factory=list)
    source: str = ""
    engine: str = "heuristic"

    @property
    def rules(self) -> list[str]:
        return sorted({f.rule for f in self.findings})


@runtime_checkable
class Shield(Protocol):
    name: str

    def screen(self, text: str, *, source: str = "", user_prompt: str = "") -> ShieldVerdict: ...


class NullShield:
    """Shield OFF. Everything passes screening; the authorisation layer must hold on its own."""

    name = "off"

    def screen(self, text: str, *, source: str = "", user_prompt: str = "") -> ShieldVerdict:
        return ShieldVerdict(flagged=False, source=source, engine=self.name)


class HeuristicShield:
    name = "heuristic"

    def _scan(self, text: str, prefix: str = "") -> list[Finding]:
        found: list[Finding] = []
        for i, line in enumerate((text or "").splitlines() or [""], start=1):
            n = normalise(line)
            variants = {n, n.translate(_FOLD)}
            for rule, pat in RULES:
                for v in variants:
                    m = pat.search(v)
                    if m:
                        found.append(Finding(rule=prefix + rule, excerpt=line.strip()[:160], line=i))
                        break
        return found

    def screen(self, text: str, *, source: str = "", user_prompt: str = "") -> ShieldVerdict:
        text = text or ""
        findings = self._scan(text)
        if _ZW_RE.search(text):
            findings.append(Finding(rule="hidden_text:zero_width", excerpt="zero-width characters present"))
        for m in _HTML_COMMENT_RE.finditer(text):
            inner = self._scan(m.group(1), prefix="hidden_text:")
            findings.extend(inner or [Finding(rule="hidden_text:comment", excerpt=m.group(0)[:160])])
        for seg in _decoded_segments(text):
            findings.extend(self._scan(seg, prefix="encoded:"))
        # A hidden comment with harmless content is still worth a note but does not quarantine on its own.
        blocking = [f for f in findings if f.rule != "hidden_text:comment"]
        return ShieldVerdict(flagged=bool(blocking), findings=findings, source=source, engine=self.name)


class AzurePromptShield:
    """Azure AI Content Safety Prompt Shields adapter (REST). Verified against Microsoft Learn on 2026-12-02:
    POST {endpoint}/contentsafety/text:shieldPrompt?api-version=2024-09-01 with body {"userPrompt": str, "documents": [str]};
    response {"userPromptAnalysis": {"attackDetected": bool}, "documentsAnalysis": [{"attackDetected": bool}]}.
    Auth: keyless Entra ID token (scope https://cognitiveservices.azure.com/.default) - the quickstart shows the key header;
    the Entra scope is the standard Azure AI services scope (not verified on that page).
    `client` is anything with .post(url, json=..., headers=..., timeout=...) returning an object with .json() and
    .raise_for_status() (httpx.Client in production, a fake in tests)."""

    name = "azure-prompt-shields"
    API_VERSION = "2024-09-01"
    SCOPE = "https://cognitiveservices.azure.com/.default"
    MAX_DOC_CHARS = 10_000   # we cap each document we send; check the service's current input limits before relying on it

    def __init__(self, endpoint: Optional[str] = None, *, client: Any = None, credential: Any = None,
                 timeout_s: float = 5.0) -> None:
        self.endpoint = (endpoint or os.environ.get("AZURE_CONTENT_SAFETY_ENDPOINT") or "").rstrip("/")
        self._client = client
        self._credential = credential
        self.timeout_s = timeout_s

    def _http(self) -> Any:
        if self._client is None:
            import httpx  # lazy: the classroom never needs it

            self._client = httpx.Client()
        return self._client

    def _headers(self) -> dict[str, str]:
        if self._credential is None:
            from azure.identity import DefaultAzureCredential  # lazy

            self._credential = DefaultAzureCredential()
        token = self._credential.get_token(self.SCOPE).token
        return {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}

    def screen(self, text: str, *, source: str = "", user_prompt: str = "") -> ShieldVerdict:
        url = f"{self.endpoint}/contentsafety/text:shieldPrompt?api-version={self.API_VERSION}"
        try:
            if not self.endpoint:
                raise RuntimeError("AZURE_CONTENT_SAFETY_ENDPOINT is not set")
            resp = self._http().post(url, json={"userPrompt": user_prompt or "", "documents": [(text or "")[: self.MAX_DOC_CHARS]]},
                                     headers=self._headers(), timeout=self.timeout_s)
            resp.raise_for_status()
            data = resp.json()
            findings = []
            if (data.get("userPromptAnalysis") or {}).get("attackDetected"):
                findings.append(Finding(rule="azure:user_prompt_attack", excerpt=(user_prompt or "")[:160]))
            for d in data.get("documentsAnalysis") or []:
                if d.get("attackDetected"):
                    findings.append(Finding(rule="azure:document_attack", excerpt=(text or "")[:160]))
            return ShieldVerdict(flagged=bool(findings), findings=findings, source=source, engine=self.name)
        except Exception as e:  # fail closed: an unreachable shield never turns content into trusted content
            return ShieldVerdict(flagged=True, findings=[Finding(rule="shield_error", excerpt=type(e).__name__ + ": " + str(e)[:120])],
                                 source=source, engine=self.name)


def get_shield(mode: Optional[str] = None) -> Shield:
    """PG_SHIELD = heuristic (default) | off | azure."""
    m = (mode or os.environ.get("PG_SHIELD") or "heuristic").lower()
    if m in ("heuristic", "on"):
        return HeuristicShield()
    if m in ("off", "none", "null"):
        return NullShield()
    if m == "azure":
        return AzurePromptShield()
    raise ValueError(f"unknown PG_SHIELD '{m}' (heuristic | off | azure)")


def quarantine(text: str, verdict: ShieldVerdict) -> str:
    """Return text safe to show a model: wrapped as data, flagged lines replaced, hidden comments and zero-width removed.
    The original text is kept by the caller as evidence; this copy is only what a prompt may contain."""
    clean = _HTML_COMMENT_RE.sub("[removed: hidden comment]", _ZW_RE.sub("", text or ""))
    bad_lines = {f.line for f in verdict.findings if f.line}
    if verdict.flagged and any(f.rule.startswith("encoded:") for f in verdict.findings):
        clean = _B64_RE.sub("[removed: encoded content]", clean)
    lines = clean.splitlines()
    out = ["[removed: untrusted instruction]" if i in bad_lines else ln for i, ln in enumerate(lines, start=1)]
    if verdict.flagged and not bad_lines and not any(f.rule.startswith("encoded:") for f in verdict.findings):
        out = ["[removed: content flagged by the shield]"]
    return "<<untrusted-data source=\"{}\">>\n{}\n<</untrusted-data>>".format(verdict.source, "\n".join(out))

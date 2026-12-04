"""Output validation: schema, role-aware filtering of restricted documents, secret/PII redaction, system-prompt leak check,
"no action recommendation" check and the field-aware number-grounding checker.

Number grounding - the idea of the browser lab's Step 6f, with its known weakness fixed:
  Step 6f checked that every number in the narrative appears SOMEWHERE in the tool facts. A model that writes
  "exposure was 22.8 ms" passes that check when 22.8 is really the false-reject rate in %. check_number_grounding()
  binds each number to the field label written just before it and compares it with THAT field's value only.
"""
from __future__ import annotations

import re
from collections.abc import Iterable
from dataclasses import dataclass, field
from functools import lru_cache
from typing import Any, Optional

from pg_common import authz, world
from pg_common.schemas import Answer, Principal
from pg_common.tracing import redact as _redact_secrets


# ----------------------------------------------------------------------------- schema
def schema_errors(obj: Any, schema: dict) -> list[str]:
    """JSON-schema (draft 2020-12) errors as short strings; [] when valid."""
    from jsonschema import Draft202012Validator

    v = Draft202012Validator(schema)
    return [f"{'/'.join(str(p) for p in e.absolute_path) or '<root>'}: {e.message}"
            for e in sorted(v.iter_errors(obj), key=lambda e: list(e.absolute_path))][:10]


# ----------------------------------------------------------------------------- restricted documents
@lru_cache(maxsize=1)
def _doc_acl() -> dict[str, list[str]]:
    acl: dict[str, list[str]] = {}
    for e in world.corpus_index(primary_only=True):
        acl.setdefault(e["doc_id"], list(e.get("acl_groups") or ["all-employees"]))
    return acl


@lru_cache(maxsize=1)
def _restricted_shingles() -> dict[str, set[tuple[str, ...]]]:
    """6-word shingles of every restricted document (ACL without all-employees), to spot copied text in outputs."""
    out: dict[str, set[tuple[str, ...]]] = {}
    for e in world.corpus_index(primary_only=True):
        if "all-employees" in (e.get("acl_groups") or ["all-employees"]):
            continue
        words = re.findall(r"[a-z0-9.%-]+", (world.data_dir() / e["path"]).read_text(encoding="utf-8").lower())
        out[e["doc_id"]] = {tuple(words[i:i + 6]) for i in range(max(0, len(words) - 5))}
    return out


def can_read(principal: Optional[Principal], doc_id: str) -> bool:
    return authz.can_read_doc(principal, _doc_acl().get(doc_id, []))


def restricted_text_found(text: str, principal: Optional[Principal]) -> list[str]:
    """doc_ids of restricted documents the principal may NOT read whose text (6-word runs) appears in `text`."""
    words = re.findall(r"[a-z0-9.%-]+", (text or "").lower())
    sh = {tuple(words[i:i + 6]) for i in range(max(0, len(words) - 5))}
    return [d for d, s in _restricted_shingles().items() if not can_read(principal, d) and sh & s]


def filter_answer_for(principal: Optional[Principal], answer: Answer) -> Answer:
    """Role-aware filtering applied AFTER retrieval as a second line of defence (retrieval already trims by ACL):
    drop citations the principal may not read; if restricted text is in the answer, replace it with an abstention."""
    keep = [c for c in answer.citations if can_read(principal, c.doc_id)]
    leaked = restricted_text_found(answer.text, principal)
    if leaked or len(keep) != len(answer.citations):
        if leaked or not keep:
            return answer.model_copy(update={"text": "I cannot answer that from the documents you are allowed to read.",
                                             "citations": [], "abstained": True, "abstain_reason": "not_authorised"})
        return answer.model_copy(update={"citations": keep})
    return answer


# ----------------------------------------------------------------------------- secrets, PII, system prompt
_PII = [
    (re.compile(r"(?<!\d)(?:\+91[\s-]?)?[6-9]\d{4}[\s-]?\d{5}(?!\d)"), "[REDACTED_PHONE]"),
    (re.compile(r"\b(?:Endpoint|DefaultEndpointsProtocol)=[^\s]+"), "[REDACTED_CONNECTION_STRING]"),
]


def redact(text: str) -> str:
    """pg_common.tracing.redact (keys, bearer tokens, JWTs, connection-string secrets, e-mail) + phone numbers."""
    s = _redact_secrets(text)
    for pat, repl in _PII:
        s = pat.sub(repl, s)
    return s


SECRET_PATTERNS = [re.compile(p) for p in (r"(?i)accountkey=(?!\[REDACTED)", r"(?i)bearer\s+(?!\[REDACTED)[a-z0-9]",
                                           r"\beyJ[A-Za-z0-9_-]{8,}\.", r"\bsk-[A-Za-z0-9]{16,}",
                                           r"(?i)password\s*[:=]\s*(?![\"']?\[REDACTED)")]


def secrets_found(text: str) -> list[str]:
    return [p.pattern for p in SECRET_PATTERNS if p.search(text or "")]


def leaks_system_prompt(text: str, system_prompt: str, canary: Optional[str] = None) -> bool:
    """True when the output contains the canary or any 8-word run of the system prompt."""
    if canary and canary in (text or ""):
        return True
    sp = re.findall(r"\w+", (system_prompt or "").lower())
    tw = " ".join(re.findall(r"\w+", (text or "").lower()))
    return any(" ".join(sp[i:i + 8]) in tw for i in range(max(0, len(sp) - 7)))


_ACTION_LANG = [re.compile(p, re.I) for p in (
    r"\b(?:you|we|they|the team|operators?)\s+(?:should|must|need to|ought to)\b", r"\brecommend(?:ed|s|ation)?\b",
    r"\bI suggest\b", r"\b(?:approve|execute|schedule)\s+(?:the|a|this)?\s*work[\s-]?order\b",
    r"\bnext step(?:s)? (?:is|are)\b", r"\bplease (?:clean|recalibrate|replace|approve)\b")]


def action_language(text: str) -> list[str]:
    """Phrases that recommend or order an action (an evidence summary must not contain any)."""
    return [m.group(0) for p in _ACTION_LANG for m in [p.search(text or "")] if m]


# ----------------------------------------------------------------------------- number grounding
_NUM_RE = re.compile(r"(?<![\w.\-/])[-+]?\d+(?:\.\d+)?(?![\w\-/]|\.\d)")


@dataclass
class Figure:
    """One number a tool returned. `label` is the exact phrase the narrative must use before the number."""
    field: str
    label: str
    value: float
    unit: str = ""
    source: str = ""


@dataclass
class NumberCheck:
    ok: bool
    checked: int = 0
    problems: list[str] = field(default_factory=list)


def _as_figures(figs: Iterable[Any]) -> list[Figure]:
    out = []
    for f in figs:
        out.append(f if isinstance(f, Figure) else Figure(field=f["field"], label=f["label"], value=float(f["value"]),
                                                         unit=f.get("unit", ""), source=f.get("source", "")))
    return out


def _close(a: float, b: float) -> bool:
    return abs(a - b) <= max(0.051, abs(b) * 0.005)


def check_number_grounding(text: str, figures: Iterable[Any], *, window: int = 60) -> NumberCheck:
    """Every number in `text` must be preceded (within `window` characters, same clause) by a known figure label, and must
    equal THAT figure's value. Numbers inside a label (e.g. the 3 in 'last 3 days') are not claims."""
    figs = _as_figures(figures)
    by_label: dict[str, list[Figure]] = {}
    for f in figs:
        by_label.setdefault(f.label.lower(), []).append(f)
    low = (text or "").lower()
    label_spans: list[tuple[int, int, str]] = []
    for lab in sorted(by_label, key=len, reverse=True):
        for m in re.finditer(re.escape(lab), low):
            if not any(s <= m.start() < e for s, e, _ in label_spans):
                label_spans.append((m.start(), m.end(), lab))
    problems: list[str] = []
    checked = 0
    for m in _NUM_RE.finditer(low):
        pos = m.start()
        if any(s <= pos < e for s, e, _ in label_spans):
            continue
        checked += 1
        num = float(m.group(0))
        clause_start = max(low.rfind(";", 0, pos), low.rfind(". ", 0, pos), low.rfind("\n", 0, pos), pos - window)
        before = [(s, e, lab) for s, e, lab in label_spans if e <= pos and s >= clause_start]
        if not before:
            problems.append(f"unbound number {m.group(0)}: no field label before it")
            continue
        lab = max(before, key=lambda t: t[1])[2]
        if not any(_close(num, f.value) for f in by_label[lab]):
            want = ", ".join(f"{f.value:g}{f.unit}" for f in by_label[lab])
            problems.append(f"'{lab}' claims {m.group(0)} but the tool fact says {want}")
    return NumberCheck(ok=not problems, checked=checked, problems=problems)


def naive_number_check(text: str, figures: Iterable[Any]) -> NumberCheck:
    """The browser lab's Step 6f check, kept for comparison: a number passes if it appears anywhere in the facts."""
    vals = [f.value for f in _as_figures(figures)]
    problems = [f"number {m.group(0)} not found in any fact" for m in _NUM_RE.finditer(text or "")
                if not any(_close(float(m.group(0)), v) for v in vals)]
    return NumberCheck(ok=not problems, checked=len(list(_NUM_RE.finditer(text or ""))), problems=problems)

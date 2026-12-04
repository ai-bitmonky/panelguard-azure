"""Decide which Skill (if any) should handle a request, and say why.

Default: rules only (deterministic, testable). Order: 1) a `do_not_use_when_any` phrase vetoes the skill; 2) at least one
`use_when_any` phrase must match; 3) if `requires_entity`, the request must name a station, batch or part id.
Optional LLMAssistedRouter: asks a model only when the rules found no positive phrase AND no veto; the model's choice is
accepted only if it names a known skill, and the vetoes still apply. Any model error falls back to "no skill".
"""
from __future__ import annotations

import json
import re
from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Any, Optional

from .loader import SkillPackage

ENTITY_RE = re.compile(r"\b(EL-\d{2}|B-\d{4}-\d{2}-\d{2}-[ABC]|C-\d{4}-\d{2})\b", re.I)


def _norm(text: str) -> str:
    t = re.sub(r"[-_/]+", " ", (text or "").lower())
    t = re.sub(r"\bsummari[sz]", "summaris", t)
    return " " + re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]+", " ", t)).strip() + " "


def _has(text_n: str, phrase: str) -> bool:
    return f" {_norm(phrase).strip()} " in text_n


@dataclass
class RouteDecision:
    skill: Optional[str]
    version: Optional[str] = None
    reason: str = ""
    matched: list[str] = field(default_factory=list)
    vetoed_by: list[str] = field(default_factory=list)
    score: int = 0
    via: str = "rules"

    @property
    def fired(self) -> bool:
        return self.skill is not None


def match(pkg: SkillPackage, text: str) -> RouteDecision:
    tn = _norm(text)
    trig = pkg.triggers
    veto = [p for p in trig.get("do_not_use_when_any", []) if _has(tn, p)]
    if veto:
        return RouteDecision(None, reason=f"{pkg.name}: vetoed by {veto}", vetoed_by=veto)
    pos = [p for p in trig.get("use_when_any", []) if _has(tn, p)]
    if not pos:
        return RouteDecision(None, reason=f"{pkg.name}: no trigger phrase matched")
    if trig.get("requires_entity") and not ENTITY_RE.search(text or ""):
        return RouteDecision(None, reason=f"{pkg.name}: trigger matched {pos} but no station/batch/part id given", matched=pos)
    return RouteDecision(pkg.name, pkg.version, reason=f"matched {pos}", matched=pos, score=len(pos))


def route(text: str, skills: Sequence[SkillPackage]) -> RouteDecision:
    """Best-scoring skill whose rules fire; ties broken by name (deterministic). None when nothing fires."""
    decisions = [match(s, text) for s in skills]
    fired = sorted((d for d in decisions if d.fired), key=lambda d: (-d.score, d.skill))
    if fired:
        return fired[0]
    return RouteDecision(None, reason="; ".join(d.reason for d in decisions) or "no skills registered",
                         vetoed_by=[v for d in decisions for v in d.vetoed_by])


class LLMAssistedRouter:
    """Rules first; the model is consulted only for requests the rules neither matched nor vetoed."""

    def __init__(self, llm: Any) -> None:
        self.llm = llm

    def route(self, text: str, skills: Sequence[SkillPackage]) -> RouteDecision:
        d = route(text, skills)
        if d.fired or d.vetoed_by:
            return d
        catalogue = [{"name": s.name, "description": s.description} for s in skills]
        try:
            resp = self.llm.complete([
                {"role": "system", "content": "Pick the one skill whose description fits the request, or null. "
                                              'Reply as JSON {"skill": <name or null>, "reason": <short>}.'},
                {"role": "user", "content": json.dumps({"skills": catalogue, "request": text})}])
            choice = json.loads(resp.text)
            name = choice.get("skill")
        except Exception as e:  # model down or malformed JSON -> no skill (fail safe)
            return RouteDecision(None, reason=f"llm router failed ({type(e).__name__}); no skill", via="llm")
        pkg = next((s for s in skills if s.name == name), None)
        if pkg is None:
            return RouteDecision(None, reason=f"llm chose {name!r}: not a known skill", via="llm")
        if pkg.triggers.get("requires_entity") and not ENTITY_RE.search(text or ""):
            return RouteDecision(None, reason=f"llm chose {name} but no station/batch/part id given", via="llm")
        return RouteDecision(pkg.name, pkg.version, reason=f"llm: {str(choice.get('reason', ''))[:120]}", via="llm", score=1)

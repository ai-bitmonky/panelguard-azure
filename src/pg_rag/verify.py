"""Answer verification against the retrieved evidence.

A sentence is SUPPORTED only when
  1. it carries at least one citation marker, and every marker names a block that was really in the context;
  2. every number (with its unit) in the sentence appears in the cited block(s);
  3. most of its content words (default 60 %, glossary synonyms count) appear in the cited block(s).
Unsupported sentences are removed. If nothing is left, the answer abstains.

A citation-shaped string is not evidence: "[IC-EL-001:C:x:1]" after an invented sentence fails check 2 or 3.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

from .text import bare_numbers, numbers, term_synonyms, terms


@dataclass
class SentenceCheck:
    text: str
    ids: list[str]
    supported: bool
    reasons: list[str] = field(default_factory=list)


@dataclass
class VerificationReport:
    sentences: list[SentenceCheck] = field(default_factory=list)

    @property
    def kept(self) -> list[SentenceCheck]:
        return [s for s in self.sentences if s.supported]

    @property
    def removed(self) -> list[SentenceCheck]:
        return [s for s in self.sentences if not s.supported]

    @property
    def faithfulness(self) -> Optional[float]:
        """Share of the model's sentences that the cited evidence supports (None when there were no sentences)."""
        return faithfulness(self.sentences)


def faithfulness(checks: list[SentenceCheck]) -> Optional[float]:
    if not checks:
        return None
    return sum(1 for c in checks if c.supported) / len(checks)


def verify_sentence(text: str, ids: list[str], evidence: dict[str, str], min_term_coverage: float = 0.6) -> SentenceCheck:
    """evidence: marker id -> block text that was in the context."""
    reasons: list[str] = []
    if not ids:
        return SentenceCheck(text, ids, False, ["no citation marker"])
    unknown = [i for i in ids if i not in evidence]
    if unknown:
        return SentenceCheck(text, ids, False, [f"unknown citation id: {u}" for u in unknown])
    ev = "\n".join(evidence[i] for i in ids)
    ev_nums, ev_bare = set(numbers(ev)), bare_numbers(ev)
    for n in numbers(text):
        if n not in ev_nums and not (" " not in n and not n.endswith("%") and n in ev_bare):
            reasons.append(f"number not in cited evidence: {n}")
    st = [t for t in terms(text) if not t.replace(".", "").isdigit()]
    if st:
        ev_terms = set(terms(ev))
        hit = sum(1 for t in st if t in ev_terms or term_synonyms(t) & ev_terms)
        cov = hit / len(st)
        if cov < min_term_coverage:
            reasons.append(f"only {cov:.0%} of the sentence's terms are in the cited evidence")
    return SentenceCheck(text, ids, not reasons, reasons)


def verify_answer(sentences: list[tuple[str, list[str]]], evidence: dict[str, str],
                  min_term_coverage: float = 0.6) -> VerificationReport:
    return VerificationReport([verify_sentence(t, ids, evidence, min_term_coverage) for t, ids in sentences])

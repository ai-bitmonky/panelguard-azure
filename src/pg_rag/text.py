"""Small text helpers shared by ingestion, retrieval, generation and verification (pure Python, deterministic)."""
from __future__ import annotations

import re
from collections.abc import Iterable

from pg_common.llm import STOPWORDS, tokenize

__all__ = ["tokenize", "stem", "terms", "numbers", "slugify", "norm_ws", "expand_terms", "GLOSSARY_SYNONYMS", "STOPWORDS"]

_NUM_RE = re.compile(r"(?<![A-Za-z0-9.])(\d+(?:\.\d+)?)\s*(%|mm|ms|days?|dB|A|C|pixels?)?(?![A-Za-z0-9])")


def stem(w: str) -> str:
    """Very small suffix stripper (same idea as the StubLLM uses): 'cracks' -> 'crack', 'cleaning' -> 'clean'."""
    for suf in ("ing", "es", "ed", "s"):
        if len(w) > 4 and w.endswith(suf):
            return w[: -len(suf)]
    return w


def terms(text: str) -> list[str]:
    """Stemmed content words. Underscores split words ('dark_area' -> 'dark', 'area'). Hyphenated ids are kept whole
    AND split into their parts, so 'SOP' finds 'SOP-EL-010' and 'micro-crack' also finds 'crack'."""
    out: list[str] = []
    for w in tokenize((text or "").replace("_", " ")):
        out.append(stem(w))
        if "-" in w:
            out.extend(stem(p) for p in w.split("-") if len(p) >= 2 and p not in STOPWORDS)
    return out


def numbers(text: str) -> list[str]:
    """Numbers with an optional unit, normalised: '8 %' -> '8%', '30 days' -> '30 day', '0.5%' -> '0.5%'."""
    out = []
    for m in _NUM_RE.finditer(text or ""):
        unit = _UNIT.get(m.group(2) or "", m.group(2) or "")
        out.append(m.group(1) + ("%" if unit == "%" else (f" {unit}" if unit else "")))
    return out


_UNIT = {"day": "day", "days": "day", "pixel": "px", "pixels": "px"}


def bare_numbers(text: str) -> set[str]:
    return {m.group(1) for m in _NUM_RE.finditer(text or "")}


def slugify(s: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", (s or "").lower()).strip("-")
    return s[:48].rstrip("-") or "doc"


def norm_ws(s: str) -> str:
    return re.sub(r"\s+", " ", s or "").strip()


# Domain glossary used by the rule-based query rewriter and by verification (both directions are applied).
GLOSSARY_SYNONYMS: dict[str, list[str]] = {
    "micro-crack": ["crack"],
    "microcrack": ["crack"],
    "millisecond": ["ms"],
    "milliseconds": ["ms"],
    "millimetre": ["mm"],
    "millimeter": ["mm"],
    "afternoon shift": ["shift b"],
    "electroluminescence": ["el"],
    "dark area": ["dark_area", "inactive area"],
    "finger interruption": ["finger_break", "interrupted fingers"],
    "interrupted fingers": ["finger_break"],
    "photos": ["photo", "reshoot"],
    "dirty lens": ["lens haze", "lens cleaning"],
    "hazy lens": ["lens haze"],
}


def expand_terms(text: str) -> list[str]:
    """Extra (stemmed) terms implied by the glossary for this text."""
    low = (text or "").lower()
    extra: list[str] = []
    for key, syns in GLOSSARY_SYNONYMS.items():
        if key in low:
            for s in syns:
                extra.extend(terms(s))
    return extra


def unique(seq: Iterable[str]) -> list[str]:
    return list(dict.fromkeys(seq))


def term_synonyms(t: str) -> set[str]:
    """Stemmed synonyms of one stemmed term, from the single-word glossary keys ('micro-crack' -> {'crack'})."""
    return _SINGLE.get(t, set())


_SINGLE: dict[str, set[str]] = {}
for _k, _v in GLOSSARY_SYNONYMS.items():
    _kt = terms(_k)
    if len(_kt) == 1:
        _SINGLE.setdefault(_kt[0], set()).update(x for s in _v for x in terms(s))

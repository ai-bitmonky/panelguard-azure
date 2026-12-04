"""Document-control helpers shared by the Skill and the KnowledgeAgent: which cited revision is effective, which is superseded,
and the crack-limit numbers a citation states. Metadata comes from data/world/corpus/index.json (never from document text)."""
from __future__ import annotations

import re
from functools import lru_cache
from typing import Optional

from pg_common import world
from pg_common.schemas import Answer, Citation


@lru_cache(maxsize=1)
def _meta() -> dict[tuple[str, str], dict]:
    return {(e["doc_id"], e["revision"]): e for e in world.corpus_index(primary_only=True)}


def doc_entry(doc_id: str, revision: str) -> Optional[dict]:
    return _meta().get((doc_id, revision))


def effective_revision(doc_id: str) -> Optional[str]:
    revs = [(e.get("effective_date") or "", r) for (d, r), e in _meta().items() if d == doc_id and not e.get("superseded")]
    return max(revs)[1] if revs else None


def is_superseded(c: Citation) -> bool:
    e = doc_entry(c.doc_id, c.revision)
    return bool(e and e.get("superseded"))


def split_citations(answer: Answer) -> tuple[list[Citation], list[Citation]]:
    """(effective citations, superseded citations), duplicates by chunk removed, order kept."""
    seen: set[str] = set()
    eff, sup = [], []
    for c in answer.citations:
        if c.chunk_id in seen:
            continue
        seen.add(c.chunk_id)
        (sup if is_superseded(c) else eff).append(c)
    return eff, sup


_MM_RE = re.compile(r">\s*(\d+(?:\.\d+)?)\s*mm|(\d+(?:\.\d+)?)\s*mm")


def limits_mm(text: str) -> list[float]:
    return [float(a or b) for a, b in _MM_RE.findall(text or "")]

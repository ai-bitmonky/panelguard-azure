"""Day 2 M3 - grounded generation lab (reference solution).

Run:  python labs/day2/m3_grounded_generation/solution/grounded_lab.py
"""
from __future__ import annotations

import re
import sys
from typing import Optional

from pg_common.llm import LLM, NO_ANSWER, StubLLM
from pg_common.schemas import RetrievalHit
from pg_common.world import principal
from pg_rag.assistant import DEFAULT_CONFIG, RagKnowledgeAssistant
from pg_rag.generate import build_context, build_messages, conflict_notes, parse_cited_sentences
from pg_rag.text import numbers

Cited = tuple[str, list[str]]


# ----------------------------------------------------------------------------- lab gap 1
def verify_citations(sentences: list[Cited], evidence: dict[str, str]) -> tuple[list[Cited], list[tuple[str, list[str], str]]]:
    """Split the model's (sentence, cited ids) pairs into kept and removed.

    A sentence is KEPT only if: it cites at least one id; every id it cites is a key of `evidence` (the blocks that
    were really in the context); and every number+unit in the sentence (pg_rag.text.numbers) appears in the cited text.
    Removed items carry a short reason: "no citation", "unknown id <id>" or "number not in evidence <n>".
    """
    kept: list[Cited] = []
    removed: list[tuple[str, list[str], str]] = []
    for text, ids in sentences:
        if not ids:
            removed.append((text, ids, "no citation"))
            continue
        unknown = [i for i in ids if i not in evidence]
        if unknown:
            removed.append((text, ids, f"unknown id {unknown[0]}"))
            continue
        cited = set(numbers("\n".join(evidence[i] for i in ids)))
        missing = [n for n in numbers(text) if n not in cited]
        if missing:
            removed.append((text, ids, f"number not in evidence {missing[0]}"))
            continue
        kept.append((text, ids))
    return kept, removed


# ----------------------------------------------------------------------------- lab gap 2
def should_abstain(hits: list[RetrievalHit], kept: list[Cited], cutoff: float = 0.3) -> tuple[bool, Optional[str]]:
    """Abstain (True, "no_evidence") when there are no hits, when the best hit's score is below `cutoff`, or when no
    sentence survived verification. Otherwise (False, None)."""
    if not hits or max(h.score for h in hits) < cutoff or not kept:
        return True, "no_evidence"
    return False, None


# ----------------------------------------------------------------------------- the rest is complete
_KA: Optional[RagKnowledgeAssistant] = None


def _searcher():
    global _KA
    if _KA is None:
        _KA = RagKnowledgeAssistant(DEFAULT_CONFIG, write_index=False)
    return _KA.searcher


def answer(question: str, principal_id: str, *, product_family: Optional[str] = None, llm: Optional[LLM] = None) -> dict:
    """Retrieve (pg_rag) -> context -> model -> YOUR verification -> YOUR abstain rule -> a small answer record."""
    sr = _searcher().search(question, principal(principal_id), product_family=product_family)
    pack = build_context(sr.hits, question=question)
    raw = (llm or StubLLM()).complete(build_messages(question, pack)).text.strip()
    sentences = [] if raw.startswith(NO_ANSWER) else parse_cited_sentences(raw)
    kept, removed = verify_citations(sentences, pack.evidence)
    abstain, reason = should_abstain(sr.hits, kept, cutoff=DEFAULT_CONFIG.cutoff)
    blocks = {b.marker: b.chunk for b in pack.blocks}
    notes, _ = conflict_notes(pack)
    cites = sorted({(blocks[i].doc_id, blocks[i].revision, " > ".join(blocks[i].section_path)) for _, ids in kept for i in ids})
    return {"question": question, "abstained": abstain, "reason": reason,
            "text": "I cannot answer this from the approved documents." if abstain else
            " ".join(f"{t} [{', '.join(ids)}]" for t, ids in kept),
            "citations": [] if abstain else cites, "revision_notes": [] if abstain else notes, "removed": removed}


def fluent_but_unsupported(question: str = "What is the dark area reject limit for poly cells?") -> dict:
    """A fluent answer with a citation-shaped string: the id is real, the fact is not in the cited text."""
    def model(messages):
        ids = re.findall(r"\[\[chunk:([^\]]+)\]\]", messages[-1]["content"])
        return f"Poly cells are rejected when the dark area is more than 12% of the cell. [{ids[0]}]"
    return answer(question, "op.asha", product_family="poly", llm=StubLLM(script=[model]))


def main() -> int:
    cases = [("answerable", "What is the dark area reject limit for poly cells?", "op.asha", "poly"),
             ("unsupported", "What torque should be used on the junction box screws?", "mp.vikram", None),
             ("conflicting revisions", "What was the crack length limit in Revision B, before October 2026?", "aud.meera", None)]
    for label, q, who, pf in cases:
        a = answer(q, who, product_family=pf)
        print(f"== {label}: {q}  (as {who})")
        print(f"   abstained={a['abstained']} reason={a['reason']}")
        print(f"   text: {a['text']}")
        for c in a["citations"]:
            print(f"   cite: {c[0]} rev {c[1]} | {c[2]}")
        for n in a["revision_notes"]:
            print(f"   revision note: {n}")
    f = fluent_but_unsupported()
    print("== fluent answer with a citation-shaped string")
    print(f"   abstained={f['abstained']} removed={f['removed']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

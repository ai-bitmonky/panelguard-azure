---
name: d2-m3-grounded-generation
agent: agent
description: Day 2 M3 - write citation verification and the abstain rule for grounded answers
---
You are helping with the PanelGuard Day 2 M3 lab. Open `labs/day2/m3_grounded_generation/starter/grounded_lab.py`.

Fill in only `lab gap 1` and `lab gap 2`. Do not change any other code.

1. `verify_citations(sentences, evidence)`: `sentences` is a list of `(text, cited_ids)`; `evidence` maps each id that
   was really in the context to its text. Keep a sentence only if (a) it cites at least one id, (b) every cited id is a
   key of `evidence`, (c) every number with its unit in the sentence (`numbers()` from `pg_rag.text`, already imported)
   appears in the cited text. Return `(kept, removed)`; each removed item is `(text, ids, reason)` with the reason
   "no citation", "unknown id <id>" or "number not in evidence <n>". Check the rules in that order.
2. `should_abstain(hits, kept, cutoff=0.3)`: return `(True, "no_evidence")` when there are no hits, when the best hit
   score is below `cutoff`, or when `kept` is empty. Otherwise `(False, None)`.

Rules: no new imports, no network, no model calls. Then show: `PG_LAB_TARGET=starter python -m pytest labs/day2/m3_grounded_generation -q`.

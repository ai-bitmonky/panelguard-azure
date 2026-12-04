# Day 1 assignment (reviewed inside Module 4)

Hand in one folder per team: `teams/<team>/day1/`. Reviewed live in the last 30 minutes of Module 4.

1. **Diagrams with rationale and governance matrix**
   - [ ] Inspection architecture diagram (final version, after M4 changes) with trust boundaries marked
   - [ ] Hybrid diagram for the drawing case (M2) with the requirement that justifies each component
   - [ ] Governance matrix (M3), every allow row with a non-prompt enforcement point
   - [ ] At least two ADRs (one revised after the M4 scenario change)
2. **Acceptance metrics, latency budget, fallback, release/rollback owners**
   - [ ] Problem/metric sheet: accuracy definition with abstentions, escape / false-reject / review-rate limits, class counts
   - [ ] Latency budget from line speed (takt arithmetic + split)
   - [ ] Failure table (no row ends in PASS)
   - [ ] Release and rollback owners sheet with measurable rollback triggers
3. **Individual explanation**: each participant explains one changed-use-case decision (trainer picks a question from
   `individual_questions.md`; 2 minutes each).

Code evidence (individual): your starter files for M1-M4 passing their tests:

```bash
PG_LAB_TARGET=starter python -m pytest labs/day1 -q
```

Windows PowerShell:

```powershell
$env:PG_LAB_TARGET="starter"; python -m pytest labs/day1 -q
```

Expected when all four starters are finished: `295 passed` (182 lab tests + 113 documentation checks in `test_d1_docs.py`). M3 gains one test for each check you add to
`records.json`.

# Day 2 assignment and review

Hand in one folder per team: `labs/day2/teams/<team-name>/`. Every number must come from a command you ran; paste the
command above each table.

## 1. Ingestion, chunking and retrieval rationale, with executable code

* Your filled `starter/` files from M1 and M2 and the passing test output
  (`PG_LAB_TARGET=starter python -m pytest labs/day2/m1_ingestion_chunking labs/day2/m2_retrieval_benchmark -q`).
  Windows PowerShell: `$env:PG_LAB_TARGET="starter"; python -m pytest labs/day2/m1_ingestion_chunking labs/day2/m2_retrieval_benchmark -q`
* The extraction-quality checklist (M1) and three sentences on what the naive extractor loses and why it matters for
  an operator at EL-03.
* The ADR from M2 (`adr_retrieval.md`) with the business constraints filled in: response-time budget at the station,
  cost per question, who owns the index.

## 2. Baseline and improved benchmark, citations and no-answer cases

* The before/after table from your M4 experiment (dev questions only).
* Two answers with their citations (doc, revision, section) that you checked by hand against the document.
* Two no-answer cases: one question with no answer in the documents, one that `op.asha` may not see
  (supplier agreement). Show that both get the same "cannot answer" response and that the second one wrote an audit event
  (`criteria.read_restricted`).
* The Rev B / Rev C conflict case: the answer, both citations, and the revision note.

## 3. One measured improvement and one unresolved failure

* One improvement: the change, the fixed question ids, and the evidence (source passage) for one of them.
* One unresolved failure: its failure tag, what you tried or would try next, and why you did not tune on the held-out
  questions to fix it.

## Review checklist (trainer)

| Item | Pass when |
|---|---|
| Code runs | tests green on `starter/`; commands reproduce the tables |
| Evidence-based choice | the ADR quotes dev numbers and a business constraint |
| Honesty | regressions and unchanged results are reported |
| Security | no restricted text in any answer; ACL is not a setting anywhere in the team's code |
| Held-out discipline | no team file reads `questions_heldout.jsonl` |

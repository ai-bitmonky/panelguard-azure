---
name: d3-m2-trace-stage
description: Day 3 M2 - add the retrieval span and its attributes to the instrumented knowledge assistant
agent: agent
argument-hint: "[path to starter file]"
---
Work only in `labs/day3/m2_observability/starter/observe_lab.py`, function `ask_traced`.

Replace the `TODO(lab)` with a `span("rag.retrieve", k=k, product_family=product_family or "*")` (from
`pg_common.tracing`) around `r.search(question, principal, k=k, product_family=product_family)`. Inside the span set:
`hits` (int), `top_doc_ids` (list of doc ids, or `["-"]` when empty) and, only when `expected_doc_ids` is given,
`expected_hit` (bool: any expected id among the retrieved doc ids).

Rules: do not put the question text, user names, e-mail addresses, tokens or keys in span attributes. No new imports
beyond `pg_common`. Do not catch exceptions. Show the code; do not run it. I will run
`PG_LAB_TARGET=starter python -m pytest labs/day3/m2_observability -q` after review.

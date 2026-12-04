---
name: d2-m2-retrieval-benchmark
agent: agent
description: Day 2 M2 - write reciprocal rank fusion and a fail-closed ACL filter for the retrieval benchmark
---
You are helping with the PanelGuard Day 2 M2 lab. Open `labs/day2/m2_retrieval_benchmark/starter/bench_lab.py`.

Fill in only `lab gap 1` and `lab gap 2`. Do not change any other code.

1. `rrf(rank_lists, k=60)`: reciprocal rank fusion. Each list holds chunk positions, best first, rank starts at 1.
   score = sum over the lists that contain the position of 1 / (k + rank). Return `(position, score)` pairs, best first;
   on equal scores the smaller position comes first.
2. `acl_filter(chunks, principal)`: keep a chunk only if `principal.groups` and `chunk.acl_groups` share at least one
   group. Fail closed: no principal, a principal without groups, or a chunk with an empty ACL means "not readable".

Rules: pure Python, no new imports, no file or network access. The ACL rule must never depend on text inside a document
or a question. Then show the test command: `PG_LAB_TARGET=starter python -m pytest labs/day2/m2_retrieval_benchmark -q`.

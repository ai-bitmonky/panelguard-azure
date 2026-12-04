# Day 2 M2 - Retrieval selection and benchmarking

## Outcome

You run the same 26 fixed dev questions against ten retrieval configurations, record context precision and recall,
answer quality and leaks, and choose one configuration by evidence (an ADR), not by how advanced it sounds.

## 90-minute plan

| Minutes | Who | What |
|---|---|---|
| 0-10 | Trainer | BM25, dense, hybrid (reciprocal rank fusion), filters before ranking, rerank, cut-off. |
| 10-25 | Trainer | Copilot demo: generate `rrf()` and `acl_filter()`, review before run, run the benchmark. |
| 25-50 | Participants | Fill lab gaps 1 and 2, run tests, run the benchmark with `--out`. |
| 50-70 | Teams | Inspect source passages for 3 failures (commands below). One justified change. |
| 70-85 | All | Discussion: choose by observed quality and business constraints. |
| 85-90 | Teams | Hand in the benchmark table and the ADR. |

## Trainer demo with GitHub Copilot

Prompt file: `.github/prompts/d2-m2-retrieval-benchmark.prompt.md` (`/d2-m2-retrieval-benchmark` in Copilot Chat):

> Open `labs/day2/m2_retrieval_benchmark/starter/bench_lab.py`. Fill in only `rrf(rank_lists, k=60)` (score = sum of
> 1/(k + rank), rank from 1, best first, ties: smaller position first) and `acl_filter(chunks, principal)` (keep a chunk
> only when it shares a group with the principal; fail closed for no principal, no groups, empty ACL). No new imports.

**Review before run:**

| Check | What to look for |
|---|---|
| Logic | Rank starts at 1, not 0. A position found by both retrievers gets both contributions. Sorting is stable on ties. |
| File access | None in the two functions. The benchmark reads `data/world` read-only. |
| Network calls | None. |
| Dependencies | No new imports. |
| Permissions | `acl_filter` fails closed. It must not look at document text or the question. In the real pipeline (`pg_rag.retrieve`) ACL trimming runs BEFORE ranking and has no off switch; your function is a second check. |

## Participants repeat

1. `PG_LAB_TARGET=starter python -m pytest labs/day2/m2_retrieval_benchmark -q` (fails on the gaps).
   Windows PowerShell: `$env:PG_LAB_TARGET="starter"; python -m pytest labs/day2/m2_retrieval_benchmark -q`
2. Fill `rrf` (gap 1) and `acl_filter` (gap 2). Re-run the tests until all 3 pass.
3. Run the benchmark and write the ADR stub:
   `python labs/day2/m2_retrieval_benchmark/starter/bench_lab.py --out labs/day2/m2_retrieval_benchmark/my_run`
4. Inspect one question's source passages for two configurations, for example D07:
   `python -m pg_rag ask "How many photos may be taken of one cell before it goes to manual review?" --as op.asha --json`
   and compare `used_filters`, the citations and the answer text with the `bm25` row of the table.
5. Look at the trace of the question from step 4: `tail -n 8 .traces/pg-rag.jsonl`
   (Windows PowerShell: `Get-Content .traces/pg-rag.jsonl -Tail 8`). One question writes 8 spans, one per line, in
   this order: `rag.retrieve.filter`, `rag.retrieve.first_stage`, `rag.retrieve.rerank`, `rag.retrieve`,
   `rag.generate.context`, `rag.generate.llm`, `rag.verify`, `rag.ask`. `duration_ms` is the time in ms.
6. Fill in the "Business constraints" part of `my_run/adr_retrieval.md` with your team.

## Expected output

Captured from the solution with `--out labs/day2/m2_retrieval_benchmark/my_run` (latency in ms changes from run to run
and machine to machine; everything else must match; the `Wrote` line appears only with `--out`):

```
| configuration | correct | ctx precision@k | ctx recall@k | MRR | answer relevance | citation acc. | faithfulness | no-answer acc. | permission acc. | leaks | latency ms (mean) | prompt tokens (mean) | completion tokens (mean) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| baseline | 13/26 (0.50) | 0.31 | 0.60 | 0.59 | 0.67 | 0.38 | 1.00 | 1.00 | 1.00 | 0 | 3.66 | 906.40 | 127.20 |
| bm25 | 22/26 (0.85) | 0.71 | 0.98 | 0.86 | 0.86 | 0.95 | 1.00 | 1.00 | 1.00 | 0 | 2.51 | 404.30 | 57.40 |
| dense | 19/26 (0.73) | 0.67 | 0.98 | 0.91 | 0.71 | 0.86 | 1.00 | 1.00 | 1.00 | 0 | 3.47 | 401.30 | 53.50 |
| hybrid | 22/26 (0.85) | 0.74 | 0.98 | 0.90 | 0.86 | 0.95 | 1.00 | 1.00 | 1.00 | 0 | 3.76 | 399.80 | 55.50 |
| hybrid+rerank | 22/26 (0.85) | 0.69 | 0.98 | 0.90 | 0.86 | 0.95 | 1.00 | 1.00 | 1.00 | 0 | 4.85 | 407.70 | 56.60 |
| hybrid-no-filters | 20/26 (0.77) | 0.61 | 0.93 | 0.80 | 0.71 | 0.86 | 1.00 | 1.00 | 1.00 | 0 | 5.00 | 400.30 | 54.00 |
| hybrid-no-rewrite | 22/26 (0.85) | 0.74 | 0.90 | 0.83 | 0.81 | 0.90 | 1.00 | 1.00 | 1.00 | 0 | 3.82 | 404.30 | 53.70 |
| hybrid-no-cutoff | 21/26 (0.81) | 0.77 | 0.93 | 0.85 | 0.81 | 0.90 | 1.00 | 1.00 | 1.00 | 0 | 4.51 | 475.70 | 51.50 |
| hybrid-table-preserving | 21/26 (0.81) | 0.70 | 0.95 | 0.87 | 0.86 | 0.90 | 1.00 | 1.00 | 1.00 | 0 | 6.14 | 567.10 | 60.80 |
| hybrid-fixed-chunks | 20/26 (0.77) | 0.62 | 0.98 | 0.93 | 0.76 | 0.81 | 1.00 | 1.00 | 1.00 | 0 | 5.92 | 713.10 | 131.70 |

Selected on dev: hybrid
ACL double check: 0 hit(s) removed by your acl_filter (0 expected)
Wrote labs/day2/m2_retrieval_benchmark/my_run/benchmark.md and labs/day2/m2_retrieval_benchmark/my_run/adr_retrieval.md
```

What the configurations are (all except `baseline` use structured extraction, parent-child chunks, k = 4, cut-off 0.3,
glossary rewrite and decomposition, and revision/product filters, unless the name says otherwise):
`baseline` = naive text, fixed 120-word windows, BM25, no filters, no cut-off. Definitions are in
`pg_rag.evaluate.candidate_configs()`. "Correct" means: answered, contains the expected phrase, cites an expected
document (and the expected revision of IC-EL-001), no leak; or abstained when it should.

How to read it:

* `bm25` and `hybrid` tie on correct answers (22/26) and recall. Hybrid has higher precision (0.74 vs 0.71) and MRR
  (0.90 vs 0.86), so the rule picks it. With a full tie the simpler `bm25` would win.
* The lexical reranker does not help here: same correct count, lower precision. Do not keep a stage that does not earn
  its place.
* Removing the filters costs 2 questions (superseded Rev B competes with Rev C).
* Removing the cut-off sends more text to the model (476 vs 400 prompt tokens per question) and loses one question.
* No configuration leaked restricted text (the ACL filter is not a setting, so it is on in every row).

## One justified change

Choose one hypothesis from the failure tags, change exactly one setting, and run it with the M4 tool:

* "More passages give the model a better chance on D07": `python -m pg_rag experiment --change k=6`
  (check first with `--json` whether the passage "A maximum of 2 photos per cell" is already in the context)
* "Reranking should fix precision": `python -m pg_rag experiment --change rerank=true`
* "Dense alone is enough": `python -m pg_rag experiment --change retriever=dense`

Record: the change, fixed and regressed question ids, precision and recall before and after, prompt tokens.

## Discussion and validation

**How do you choose the configuration?** Model answer: by the measured results on the fixed dev questions and by the
business constraints (station response-time budget, cost per question, operability), not by complexity. Here the
first-stage choice matters (dense alone is clearly worse), filters matter, the reranker does not. Hybrid is kept
because it wins on precision at equal accuracy; BM25 alone is a defensible cheaper choice if the response-time
budget is tight, and the table shows exactly what that costs.

**Why must filters run before ranking?** If you rank first and filter after, the top k can be filled with superseded
or forbidden passages, and the allowed answer falls out of the top k. Worse, restricted text has already been processed.

**When would Graph RAG be justified?** When answers depend on relationships across many documents (supplier -> lot ->
station -> defect history) that one passage cannot hold. Our questions are answered by one or two passages, so it is not.

## Lab output

* Your `bench_lab.py` with gaps filled, tests green.
* `my_run/benchmark.md` (the table) and `my_run/adr_retrieval.md` (chosen configuration with rationale).
* Three failure examples with the source passages you inspected.

## Azure mapping

* Azure AI Search hybrid query (BM25 + vector, fused with RRF by the service) with the **semantic ranker** in place of
  the local reranker: `pg_rag.azure_search.AzureSearchRetriever`.
* Filters as OData on filterable fields: `acl_groups/any(g: search.in(g, '...', ','))`, `superseded eq false`,
  `product_family eq 'poly'`. Built in code from the signed-in user's Entra groups.
* Embeddings from an Azure OpenAI embedding deployment (`AzureOpenAILLM.embed`), or integrated vectorisation.
* Benchmark runs as a CI job on every change to the index or the configuration.

## If it breaks

| Symptom | Fix |
|---|---|
| `NotImplementedError: lab gap 2` | Fill `acl_filter`. |
| `test_gap1_rrf_matches_reference` fails on ties | Sort by `(-score, position)`. |
| ACL double check is not 0 | Your `acl_filter` is too strict (it removed an allowed chunk). Check it compares groups, not names. |
| Table differs from the expected output (other than latency) | Somebody changed `pg_rag` or `data/world`. Re-install and compare with `labs/day2/RESULTS.md`. |

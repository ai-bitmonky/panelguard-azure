# Day 2 M4 - RAG evaluation and hypothesis-led improvement

## Outcome

Your team classifies the assistant's failures, picks one hypothesis, changes exactly one setting, and reports the
improvements AND the regressions on the dev questions, without touching the held-out set.

## 90-minute plan

| Minutes | Who | What |
|---|---|---|
| 0-10 | Trainer | The metrics: context precision/recall, faithfulness, answer relevance, citation accuracy, no-answer accuracy. Limits of automatic and judge-based scores. |
| 10-25 | Trainer | Copilot demo: generate `faithfulness()` and `diff_runs()`; run the naive -> structured experiment. |
| 25-45 | Participants | Fill gaps 1 and 2, run tests, reproduce the trainer's experiment. |
| 45-70 | Teams | Read the failure taxonomy, pick one hypothesis, run one change, write the before/after report. |
| 70-85 | All | Teams present: one improvement, one regression or unchanged result, one unresolved failure. |
| 85-90 | Trainer | Held-out discipline; the next experiment. |

## Trainer demo with GitHub Copilot

Prompt file: `.github/prompts/d2-m4-evaluation.prompt.md` (`/d2-m4-evaluation`):

> Open `labs/day2/m4_evaluation_improvement/starter/experiment_lab.py`. Fill in only `faithfulness(checks)` (share of
> supported sentences; empty list -> None) and `diff_runs(before, after)` (fixed, regressed, unchanged_correct,
> unchanged_wrong; keep the order of `before`; skip ids missing from `after`). No new imports. Do not read the held-out file.

**Review before run:**

| Check | What to look for |
|---|---|
| Logic | `None` for no sentences (an abstention is neither 0 % nor 100 % faithful). Every question lands in exactly one bucket. |
| File access | The experiment writes `experiment.md` / `experiment.json` only into the `--out` folder you name. |
| Network calls | None. |
| Dependencies | None new. |
| Permissions | `run_experiment` refuses the held-out questions and refuses more than one change (`HeldOutGuardError`, `ValueError`). |

## Participants repeat

1. `PG_LAB_TARGET=starter python -m pytest labs/day2/m4_evaluation_improvement -q` and fill gaps 1 and 2 (4 tests).
   Windows PowerShell: `$env:PG_LAB_TARGET="starter"; python -m pytest labs/day2/m4_evaluation_improvement -q`
2. Reproduce the trainer's experiment:
   `python labs/day2/m4_evaluation_improvement/starter/experiment_lab.py --change extractor=structured --from baseline --out labs/day2/m4_evaluation_improvement/my_runs/structured`
3. Look at the failure tags of the selected configuration in `labs/day2/RESULTS.md` (section 2, "Failures left on dev").
4. Write your hypothesis in one sentence: "Changing <setting> from <a> to <b> fixes <tag> on <questions> because ...".
5. Run it: `python -m pg_rag experiment --change <setting>=<value> --out labs/day2/m4_evaluation_improvement/my_runs/<name>`
   (settings: see `RagConfig` in `src/pg_rag/assistant.py`).
6. Open two changed questions with `python -m pg_rag ask "..." --as <who> --json` and explain the change from the evidence.
7. Write the before/after report (template below). Report what got worse too.

## Expected output

Trainer demo, from `experiment_lab.py --change extractor=structured --from baseline --out labs/day2/m4_evaluation_improvement/my_runs/structured`
(dev questions; the `Wrote` line appears only with `--out`):

```
# One-change experiment (dev questions)

Change: `extractor`: 'naive' -> 'structured'

| configuration | correct | ctx precision@k | ctx recall@k | MRR | answer relevance | citation acc. | faithfulness | no-answer acc. | permission acc. | leaks | prompt tokens (mean) | completion tokens (mean) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| baseline | 13/26 (0.50) | 0.31 | 0.60 | 0.59 | 0.67 | 0.38 | 1.00 | 1.00 | 1.00 | 0 | 906.40 | 127.20 |
| baseline+extractor=structured | 18/26 (0.69) | 0.50 | 0.93 | 0.85 | 0.67 | 0.76 | 1.00 | 1.00 | 1.00 | 0 | 895.60 | 134.00 |


* Fixed (6): D01, D02, D03, D09, D10, D11
* Regressed (1): D04
* Unchanged, still correct: 12
* Unchanged, still wrong (7): D07, D08, D20, D22, D24, D25, D26

| question | category | before | after | failure before | failure after |
|---|---|---|---|---|---|
| D01 | table_lookup | wrong | ok | wrong_revision | - |
| D02 | table_lookup | wrong | ok | wrong_revision | - |
| D03 | table_lookup | wrong | ok | wrong_revision | - |
| D04 | table_lookup | ok | wrong | - | generation_unsupported |
| D08 | revision_conflict | wrong | wrong | wrong_revision | generation_unsupported |
| D09 | revision_conflict | wrong | ok | wrong_revision | - |
| D10 | revision_conflict | wrong | ok | wrong_revision | - |
| D11 | revision_conflict | wrong | ok | wrong_revision | - |

Failure counts before: {"generation_unsupported": 5, "rerank_dropped": 1, "wrong_revision": 7}
Failure counts after: {"generation_unsupported": 7, "rerank_dropped": 1}

Your diff_runs agrees with pg_rag: True
Failure taxonomy before: {"generation_unsupported": ["D07", "D22", "D24", "D25", "D26"], "rerank_dropped": ["D20"], "wrong_revision": ["D01", "D02", "D03", "D08", "D09", "D10", "D11"]}
Failure taxonomy after:  {"generation_unsupported": ["D04", "D07", "D08", "D22", "D24", "D25", "D26"], "rerank_dropped": ["D20"]}
Faithfulness (your function, first 6 dev questions, after): [('D01', 1.0), ('D02', 1.0), ('D03', 1.0), ('D04', 1.0), ('D05', 1.0), ('D06', 1.0)]
Wrote labs/day2/m4_evaluation_improvement/my_runs/structured/experiment.md and experiment.json
```

How to read it: the hypothesis was "wrong_revision failures come from extraction losing the revision tag". Confirmed:
all 7 wrong_revision failures disappear, 6 questions are fixed. One question regressed: D04 (lens cleaning interval).
The naive baseline was right by luck: one 120-word window happened to hold "every 7 days"; after the change the window
with the intervals table was not in the top 4. D08 moved from wrong_revision to generation_unsupported: the revision is
right now, but without filters (`use_filters=False` in this baseline) the answer still picks the wrong passage. That
is the next hypothesis, not part of this experiment: add `use_filters=True` on top of `baseline+extractor=structured`.
Measured in Python, this fixes D08 (18/26 -> 19/26). The command line cannot run it, because it starts only from
`baseline` or `selected`. From `baseline`, `--change use_filters=true` changes nothing (13/26), because the naive
extractor keeps no revision tags for the filter to use. `selected` already has `use_filters=True`.

A second example from the selected configuration (`python -m pg_rag experiment --change rewrite=false`):
correct stays 22/26, but D07 is fixed and D20 regresses. Same score, different questions: that is why the per-question
diff is part of the report.

The failure tags (`pg_rag.evaluate.FAILURE_TAGS`), earliest pipeline stage first:

| Tag | Meaning |
|---|---|
| extraction_lost_fact | an expected phrase is in no indexed chunk of the expected document |
| wrong_revision | the expected document was retrieved, but only in the wrong revision |
| retrieval_miss | no relevant chunk among the first-stage candidates |
| rerank_dropped | a relevant chunk was a candidate but was cut by reranking, the cut-off or k |
| generation_unsupported | a relevant chunk reached the model, the answer still missed or cited something else |
| should_have_abstained | the question has no answer in the documents (or none this user may see), but the assistant answered |
| leaked_restricted | anything from a document the user may not read reached hits, context, citations or the answer |

Report template (`my_runs/<name>/report.md`):

```
Hypothesis: ...
Change (one setting): ...            Questions: dev (26)        Held-out: not used
Before -> after: correct, precision, recall, citation accuracy, prompt tokens
Fixed: ...   Regressed: ...   Why (evidence from two questions): ...
Decision: keep / revert          Unresolved failure: ...        Next experiment: ...
```

## One justified change

This whole module is the one justified change. Good first hypotheses for the selected configuration's remaining
failures (D07, D22, D24, D25): `max_sentences=3` (generation), `k=6` (more context), `context_unit=parent`
(whole sections), `chunker=table_preserving`. Predict before you run. Several of these make things worse; report it.

## Discussion and validation

**Why report unchanged or worse results?** Model answer: a change that fixes 6 and breaks 1 is a trade-off the quality
owner must see. Hiding D04 would hide a real risk (a maintenance interval answered wrongly). Unchanged results are
information too: they rule out a hypothesis.

**Why never tune on the held-out set?** Every look you take and act on makes it part of training. Then its score no
longer predicts the next unseen question. Here the selection ran on dev only; held-out was reported once
(`labs/day2/heldout_ledger.json`) and it shows a failure dev did not: H08 ("Who is the plant manager?") was answered
from a document-control row instead of abstaining. That is a finding for the next cycle on NEW dev questions, not a
reason to re-tune on H08.

**Limits of automatic and judge-based evaluation:** our checks are string matches on expected phrases and citations.
They miss a correct answer phrased differently and can pass a lucky one (D04 in the baseline). An LLM judge has its own
errors and bias. Keep a human-reviewed reference answer for each question and sample real answers for review.

**Quality versus cost:** the token columns are part of the result. `hybrid-no-cutoff` sends about 19 % more prompt
tokens per question (476 vs 400) for one fewer correct answer.

## Lab output

* Before/after report for your one change (`my_runs/<name>/experiment.md` + `report.md`).
* Your failure taxonomy (counts per tag before and after).
* The next experiment you would run, with its hypothesis.

## Azure mapping

* The same `run_experiment` runs in GitHub Actions on every pull request that touches `src/pg_rag/` or the corpus; the
  report is attached to the pull request and a regression on dev blocks the merge.
* Production traces (Application Insights) give new questions; a person labels a sample into the NEXT dev set.
* Azure AI Foundry evaluation runs can add groundedness and relevance scores; treat them as signals next to these
  checks, not as the release gate.

## If it breaks

| Symptom | Fix |
|---|---|
| `ValueError: ... changes exactly one setting` | You passed two `--change` options (one experiment, one change), or the value you gave is already the current value ("this one changes nothing"). |
| `HeldOutGuardError` | You pointed an experiment or a selection at held-out questions. Use dev. |
| `ValidationError: ... Extra inputs are not permitted` | The setting name is wrong. See `RagConfig` in `src/pg_rag/assistant.py`. |

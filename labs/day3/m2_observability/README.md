# Day 3 · Module 2 — RAG observability and production regression

## Outcome
Each team can trace a correct answer, a retrieval miss and a tool timeout, point at the failing stage with evidence,
and compare a changed retrieval configuration against the baseline regression set with a written alert rule.

## 90-minute plan

| Minutes | Who | What |
|---|---|---|
| 0-15 | Trainer | One request = one trace. Spans `rag.request > rag.retrieve, rag.generate, rag.verify`, plus `tool.*`. Correlation id, stage timings, version attributes (prompt, model, retrieval). Redaction. |
| 15-30 | Trainer | Copilot demo: add the `rag.retrieve` span in `starter/observe_lab.py`; review before run; run tests |
| 30-50 | Participants | Repeat; run the three-trace demo; open the dashboard |
| 50-70 | Teams | Regression: baseline vs changed retrieval config; read the newly failing questions in their traces |
| 70-80 | Teams | One justified change (below) |
| 80-90 | All | Discussion: failing stage vs root cause |

## Trainer demo with GitHub Copilot

1. Open `labs/day3/m2_observability/starter/observe_lab.py`; show `ask_traced` and the `TODO(lab)`.
2. Copilot Chat, agent mode: **`/d3-m2-trace-stage`** (`.github/prompts/d3-m2-trace-stage.prompt.md`). Core:

   > In labs/day3/m2_observability/starter/observe_lab.py replace the TODO(lab) with a span("rag.retrieve", ...) around
   > r.search(...). Set attributes hits (int), top_doc_ids (list of doc ids or ["-"]) and, when expected_doc_ids is given,
   > expected_hit (bool). Use pg_common.tracing.span. Do not log the question text or any secret in this span.

3. **Review before run**:

| Check | What to look for |
|---|---|
| Logic | the span wraps only retrieval; `hits` from the real result; `expected_hit` only when expected ids are given |
| File access | none (spans go to the exporter configured by `init_tracing`) |
| Network calls | none; in Azure the exporter is Application Insights, configured outside this function |
| Dependencies | `pg_common.tracing` only (OpenTelemetry underneath) |
| Permissions / privacy | no question text, user e-mail, token or key in attributes; the root span stores `redact(question)` only |
| Failure behaviour | an exception inside the span is recorded and re-raised, never swallowed |

## Participants repeat

1. `PG_LAB_TARGET=starter python -m pytest labs/day3/m2_observability -q` (fails at the gap) → fill it → green.
   Windows PowerShell: `$env:PG_LAB_TARGET="starter"; python -m pytest labs/day3/m2_observability -q`
2. Three traces: `python -m pg_agents.observability.demo` (writes `./.traces/*.jsonl`).
3. Report + dashboard: `python -m pg_agents.observability.trace_report` → open `.traces/report/dashboard.html`.
4. Regression: `python -m pg_agents.observability.regression --base baseline-k4 --candidate k2-nofilter`.
5. Run the report again, so the dashboard also holds the regression traces:
   `python -m pg_agents.observability.trace_report --waterfalls 0`. Open the trace of each newly failing question
   (the trace id is on the `newly failing` line) in `.traces/report/dashboard.html`. Write down the first failing stage
   and the evidence.

## Expected output

`python -m pg_agents.observability.demo` in an empty folder (captured):

```
== correct_answer: trace 225ce45cf10a -> failed stage: none
rag.request                          request            3.31 ms |########################################|
  rag.retrieve                       retrieval          0.94 ms | ###########                            |
  rag.generate                       generation         1.51 ms |                  ##################    |
    knowledge.baseline_answer        generation         1.28 ms |                   ###############      |
  rag.verify                         verification       0.02 ms |                                      # |

== retrieval_miss: trace a2822a85fb40 -> failed stage: retrieval rag.retrieve: hits=2, expected_hit=False, top=['IC-EL-002', 'GLOS-001']
...
== tool_timeout: trace 77be2c39c340 -> failed stage: integration tool.get_station_telemetry: timeout
rag.request                          request            1.17 ms |########################################|
  tool.get_station_telemetry         integration        0.59 ms |   xxxxxxxxxxxxxxxxxxxx                 | timeout
  tool.get_station_telemetry         integration        0.12 ms |                            xxxx        | timeout
  tool.get_station_telemetry         integration        0.08 ms |                                   xx   | timeout

all traces in folder: 3; failures by stage: {'extraction': 0, 'retrieval': 1, 'generation': 0, 'integration': 1}
```

`python -m pg_agents.observability.regression` (dev set, 26 questions, TF-IDF baseline, captured):

```
dev: baseline-k4 15/26 vs k2-nofilter 14/26
  glossary_units     1/3 -> 1/3
  multi_hop          2/3 -> 2/3
  no_answer          3/3 -> 3/3
  ocr_noise          0/3 -> 0/3
  permission_denied  3/3 -> 3/3
  revision_conflict  1/4 -> 1/4
  table_lookup       5/7 -> 4/7
  newly failing D06 (table_lookup): abstained (no_evidence)  trace f33e0a1930c8
no alert: k2-nofilter vs baseline-k4 -3.8 pts
```

Trace ids and millisecond values change on every run. These numbers are for the deliberately simple baseline
retriever on synthetic documents; Day 2's pipeline is measured the same way.

## One justified change
The alert rule (`pass-rate drop > 5 pts OR any permission_denied regression`) did **not** fire for a lost table lookup.
Change one thing — the threshold, or a per-category rule such as "any table_lookup regression" — and justify it with
the cost of a missed alert vs a noisy one. Record: rule, why, and which runs would have alerted.

## Discussion and validation
* **Identify the failing stage using evidence.** Retrieval miss: `rag.retrieve` has `expected_hit=False` and the top
  documents are IC-EL-002 / GLOS-001, not MNT-EL-020. Tool timeout: three `tool.get_station_telemetry` spans with
  `error.code=timeout` (1 call + 2 retries). Wrong answer with the right document retrieved: generation.
* **Quality alert vs root cause.** The regression alert says *where and how much* quality changed (pass rate, newly
  failing ids). The root cause needs the traces: D06 has no product filter at all, so the filter change is not the
  cause; its trace shows an abstention (`no_evidence`), which points at the stricter score floor (0.20) of the
  candidate config. Two different causes can produce the same alert.
* **Logging hygiene.** Spans carry ids, counts and versions, not raw questions or documents; free text goes through
  `pg_common.tracing.redact` (keys, bearer tokens, JWTs, e-mail). A test proves a fake key in a tool argument never
  reaches the trace file or the audit log (`tests/agents/test_observability.py`).
* **Role-aware retrieval tests.** The `permission_denied` category asks restricted questions as people outside
  `supplier-quality`; they must abstain in both configurations (3/3).

## Lab output
Trace samples (`.traces/*.jsonl`), the dashboard specification (`.traces/report/dashboard.html` + the stage rules in
`pg_agents/observability/trace_report.py`), and regression evidence (the regression output + alert decision).

## Azure mapping
* `init_tracing(..., exporter="azure")` → Azure Monitor OpenTelemetry → Application Insights (same span names).
* Foundry tracing for agent runs; workbook or Azure Managed Grafana for the failure dashboard.
* Regression set runs in GitHub Actions on every change of prompt, model deployment or index; results stored as a
  build artefact; alert rule as an Azure Monitor scheduled query alert on the regression table.

## If it breaks
* No spans in `.traces/` — the process never called `init_tracing` and wrote to the default `./.traces/panelguard.jsonl`
  of another folder: check your working directory or set `PG_TRACE_DIR`.
* Dashboard shows old traces — the report reads every `*.jsonl` in the folder; delete or move old files first.
* The first request is slow — the TF-IDF index is built once per process; later requests take milliseconds.

# Plan of our group

Fill every section before any stage is written. How to fill it: the roadmap, section 8.1. The checklist: the
roadmap, section 8.2. Save it as `capstone_service/results/plan.md`. Use step numbers and an order, no dates.

## 1. Who does what

Every stage has one person who builds it and a different person who checks it (the checker explains every function
to the group).

| work | builds it | checks it |
|---|---|---|
| S1 Ingest and chunk | | |
| S2 Index | | |
| S3 Retrieve | | |
| S4 Grounded answer | | |
| S5 MCP servers and client | | |
| S6 LangGraph workflow | | |
| S7 Evaluation runner | | |
| S8 Final test and report | | |
| experiment log | | |
| failure lists | | |
| results page | | |

## 2. Our pipeline

```mermaid
flowchart LR
  D[documents] --> S1[S1 chunks] --> S2[S2 index] --> S3[S3 retrieve] --> S4[S4 answer]
  T[ticket] --> S6[S6 workflow]
  S5[S5 MCP servers] --> S6
  S4 --> S6 --> S7[S7 evaluate] --> S8[S8 final test]
```

Add, next to each arrow, what goes over it (a file, a list of dicts, a tool result). Mark the stages that can be
built at the same time.

## 3. Hand-overs

| from | to | what exactly (function and format) |
|---|---|---|
| S1 | S2 | |
| S2 | S3 | |
| S3, S4 | S6 | |
| S5 | S6 | |
| S6 | S7 | |
| S7 | S8 | |

## 4. Experiments, in our order

Every required card of the roadmap, section 7. One change per run, against a named reference run.

| order | card | run name | reference run | one change | prediction (better, same, worse; which measure) | why we think so |
|---|---|---|---|---|---|---|
| 1 | 7.1 | baseline | none | none | | |
| | | | | | | |

After Step 13: our recipe (the last kept run of the chain) and the decision for every lever.

## 5. Decision rules we use

<The rules of the roadmap, section 9, in your own words.>

## 6. Risks

| risk | what we do then |
|---|---|
| | |
| | |

## 7. Review

| sections | read by (did not write them) | result: pass / not yet | items to fix |
|---|---|---|---|
| | | | |

## 8. Our laptops

| laptop of | used for (experiments, final test, cross-check, Copilot) |
|---|---|
| | |

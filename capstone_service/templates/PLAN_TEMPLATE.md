# Plan of our group

Fill every section. How to fill it: the roadmap, section 8.1. Save it as `capstone_service/results/plan.md`. Use
step numbers and an order, no dates.

## 1. Who does what

Every stage needs one person who builds it and a different person who checks it.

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
| results page | | |

## 2. Our pipeline

```mermaid
flowchart LR
  D[documents] --> S1[S1 chunks] --> S2[S2 index] --> S3[S3 retrieve] --> S4[S4 answer]
  T[ticket] --> S6[S6 workflow]
  S5[S5 MCP servers] --> S6
  S4 --> S6 --> S7[S7 evaluate] --> S8[S8 final test]
```

Add, next to each box, what goes in and what comes out (a file, a list of dicts, a tool result).

## 3. Hand-overs

| from | to | what exactly (function and format) |
|---|---|---|
| S1 | S2 | |
| S2 | S3 | |
| S3, S4 | S6 | |
| S5 | S6 | |
| S6 | S7 | |

## 4. Experiments, in our order

| step | one change | our prediction (better, same, worse) | why we think so |
|---|---|---|---|
| | | | |

## 5. Decision rules we use

<Copy the rules of the roadmap, section 9, that you will apply, in your own words.>

## 6. Risks

| risk | what we do then |
|---|---|
| | |

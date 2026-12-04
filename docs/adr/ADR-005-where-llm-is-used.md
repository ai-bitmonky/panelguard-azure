# ADR-005 Where an LLM is used, and where it is not

| Field | Value |
|---|---|
| Status | Accepted (reference design) |
| Deciders | architecture board, quality engineer |
| Review trigger | any proposal to put an LLM on a decision path |

## Context
The team must explain why an LLM is or is not required (curriculum Day 1 M1). LLMs are good at language over documents; they are
not calibrated, not deterministic and can be steered by injected text.

## Options
1. An LLM on the decision path (pass / stop, approvals) as a general decision-maker.
2. No LLM anywhere.
3. LLMs only where language over documents helps, always cited, advisory or reviewed; decisions stay with models + code + people.

## Decision
Option 3:
| Task | LLM? | What is used instead / why |
|---|---|---|
| PASS / STOP for a cell | **No** | calibrated image classifier + policy code: measurable, fast, reproducible |
| Image quality gate | **No** | deterministic statistics (brightness, contrast, sharpness) |
| Input validation, authorisation | **No** | code (Day 1 M1, M3) |
| Answering questions over criteria and SOPs | Yes | RAG with citations or abstention (Foundry chat deployment + Azure AI Search) |
| Wording an investigation report | Yes | facts and hypotheses come from tools and rules; the LLM only words them |
| Interpreting an unfamiliar drawing symbol | Yes, advisory | must cite regions; can only send to REVIEW (ADR-004) |
| Approving a work order, a release, a label | **No** | a named person with the right Entra app role |

## Rejected alternatives
* LLM as general decision-maker ("agent decides the disposition"): no measurable accuracy, excessive agency.
* No LLM at all: loses the knowledge assistant and investigation summaries that save engineers time.

## Assumptions
* Foundry model deployments are approved by client IT and reachable through private endpoints.

## Consequences
* Every LLM output is either cited, advisory, or reviewed by a person.
* LLM outages degrade convenience features only; the line keeps deciding.

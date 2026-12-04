# ADR-006 Agent / workflow framework: Microsoft Agent Framework, LangGraph as portable alternative

| Field | Value |
|---|---|
| Status | Accepted (reference design) |
| Deciders | platform owner, ML engineer |
| Review trigger | framework major version; hosting choice (Foundry Agent Service vs Container Apps) |

## Context
The investigation must be a **bounded** workflow: fixed steps, typed state, budgets, checkpoints, a human-approval pause and
resume, MCP tools and OpenTelemetry. The client is a Microsoft shop.

## Options
1. Microsoft Agent Framework (Python, `agent-framework-core`) graph workflows.
2. LangGraph (Python).
3. Free-form tool-calling agent loop.
4. Hand-written state machine.

## Decision
Option 1, hosted on Azure Container Apps or as a Foundry Agent Service hosted agent. Same node names in a LangGraph version as the
documented portable alternative (see the plain-vs-framework mapping table in `labs/day3/m3_bounded_workflow/README.md`).

## Rejected alternatives
* Free-form agent: unbounded steps and tool calls, hard to test, approval easy to skip.
* Hand-written machine: we would rebuild checkpoints, human-in-the-loop and tracing.

## Assumptions
* The framework runs offline with deterministic executors for class and tests.

## Consequences
* The approval pause and resume are framework features, but the hash check and the role check stay in our code.

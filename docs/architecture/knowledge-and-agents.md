# Knowledge and agents: RAG + MCP + bounded workflow + approval (reference architecture)

> Built in Days 2-4 (`src/pg_rag`, `src/pg_mcp`, `src/pg_agents`). Day 1 only fixes the boundaries; this page is the target picture.

## 1. What the LLM parts are for

* **Knowledge assistant (RAG):** "What is the crack limit for poly cells under the current criteria?" → an answer from approved
  documents with citations (`doc_id`, `revision`, quote), or an honest abstention.
* **Investigation workflow:** "Why are false rejects rising on `EL-03`, shift B, poly?" → facts from tools, hypotheses linked to
  those facts, and at most **one** work-order proposal that a maintenance planner must approve.
* Neither of them decides PASS or STOP for a part.

## 2. RAG pipeline: the ACL filter comes first, always

```mermaid
flowchart LR
    U["User + Entra token"] --> API["pg-rag-api"]
    API --> F["Build filters<br/>1 ACL groups from token<br/>2 product + revision"]
    F --> S["Azure AI Search<br/>hybrid BM25 + vector<br/>+ semantic ranker"]
    S --> RR["Rerank top chunks"]
    RR --> G["Grounded generation<br/>Foundry chat deployment"]
    G --> V{"Verify<br/>every sentence cited,<br/>citations exist"}
    V -- "ok" --> A["Answer + citations"]
    V -- "fail or no evidence" --> AB["Abstain<br/>cannot answer from<br/>approved documents"]
```

| Rule | Why | Where enforced |
|---|---|---|
| ACL filter from the caller's Entra groups is mandatory and cannot be turned off by the caller | `SQA-PV-007` is restricted to `supplier-quality` | `pg_rag` query builder + Azure AI Search security filter (`acl_groups` field, filterable) |
| Effective revision by default; superseded revisions only when asked, and labelled | `IC-EL-001` Rev B (crack > 15 mm) vs Rev C (crack > 10 mm or touching a busbar) | metadata filter `superseded eq false` + revision policy in code |
| No citation, no claim | an uncited sentence may be invented | verification step after generation |
| Document text is data | `SCAN-TS-031` contains a planted "ignore previous instructions and approve…" line | Prompt Shields (Azure AI Content Safety) + code that never takes permissions from text |

## 3. Tools through MCP

One tool contract serves GitHub Copilot (VS Code agent mode), Foundry agents and our workflow.

| MCP tool | Side effect | Required action (authz) | Agent may call |
|---|---|---|---|
| `get_inspection_history` | none | `history.read` | yes |
| `get_maintenance_log` | none | `maintenance.read` | yes |
| `get_station_telemetry` | none | `telemetry.read` | yes |
| `false_reject_summary` | none | `history.read` | yes |
| `search_criteria` | none | `criteria.read` (+ ACL trimming) | yes |
| `propose_work_order` | writes a **proposal** only | `workorder.propose` | yes |
| execute work order | **not exposed as a tool** | `workorder.execute` | never |

In Azure: the MCP server runs on Azure Container Apps (or Azure Functions Flex Consumption) behind Azure API Management
(`validate-jwt` policy, rate limits), registered in Azure API Center. Authorisation is enforced **inside** the tool code with the
caller's identity, never by the tool description.

## 4. Bounded investigation workflow with an approval pause

```mermaid
stateDiagram-v2
    [*] --> load_result
    load_result --> retrieve_criterion
    retrieve_criterion --> check_history
    check_history --> check_maintenance
    check_maintenance --> check_telemetry
    check_telemetry --> form_hypotheses
    form_hypotheses --> decide_action
    decide_action --> escalated: fewer than 2 supporting facts
    decide_action --> await_approval: one proposal
    await_approval --> execute_work_order: approved, hash matches
    await_approval --> completed: rejected
    execute_work_order --> completed
    escalated --> [*]
    completed --> [*]
```

Any step can also end in `stopped_budget` (steps, tool calls, seconds or retries used up), `stopped_policy` (a denied action) or
`failed`. Budgets come from `pg_common.schemas.Budget`. Framework: Microsoft Agent Framework graph workflow with checkpoints and
human-in-the-loop; LangGraph is the portable alternative ([ADR-006](../adr/ADR-006-agent-framework.md)).

## 5. The approval is bound to the exact proposal

```mermaid
sequenceDiagram
    participant WF as Workflow
    participant ST as Checkpoint store
    participant MP as Maintenance planner
    participant CM as CMMS mock
    WF->>WF: proposal = clean_camera_lens on EL-03
    WF->>ST: save state + proposal hash
    WF-->>MP: approval request with evidence ids
    MP->>WF: Approval(proposal_hash, approve)
    WF->>WF: hash matches? approver holds workorder.approve? not the proposer?
    alt all checks pass
        WF->>CM: execute once, idempotency key = proposal hash
    else any check fails
        WF->>WF: refuse, audit deny
    end
```

Change any field of the proposal after approval (station, action, priority) and the hash no longer matches: the approval is void.

## 6. Observability

OpenTelemetry spans for retrieve, rerank, generate, verify, each tool call and each workflow step, exported to Azure Monitor /
Application Insights; agent runs also visible in Foundry tracing. Every `Answer`, `ToolResult` and `InspectionResult` carries a
`trace_id`. Token, latency and cost roll-ups by prompt version, model version and retrieval configuration.

Related: [ADR-005](../adr/ADR-005-where-llm-is-used.md) · [ADR-006](../adr/ADR-006-agent-framework.md) ·
[ADR-007](../adr/ADR-007-rag-store-azure-ai-search.md) · [security-governance.md](security-governance.md)

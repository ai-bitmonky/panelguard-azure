# How the M3 simulation maps to the Agent2Agent (A2A) protocol and to Microsoft's stack

Sources checked with a web fetch on **2026-12-02**. Anything not confirmed there is marked *unverified*. Preview items are
marked *preview*. Re-check before quoting to the client: these products change monthly.

## 1. Our objects vs A2A objects

| PanelGuard (in-process) | A2A protocol | Notes |
|---|---|---|
| `AgentCard` (`cards.py`) | **Agent Card** | A2A latest released spec is **1.0.0** (earlier 0.3.0, 0.2.6, 0.1.0). Required card fields per the spec's canonicalisation rules: `name`, `description`, `supportedInterfaces` (each with a `url`), `version`, `capabilities`, `defaultInputModes`, `defaultOutputModes`, `skills`. `AgentCard.to_a2a_card()` emits that shape. Our extra fields (`tools`, `permissions`, `owns`, `limits`, `failure_conditions`) are governance metadata, not A2A fields. |
| capability `answer_criteria_question` | **AgentSkill** inside the card | A2A "skills" describe what an agent can do; not the same thing as an Agent Skills `SKILL.md` folder (M2). |
| `AgentMessage(kind="task")` + reply | **Message** (role `user`/`agent`, one or more **Parts**: text, file, structured data) within a **Task** | We send one structured payload; in A2A that is a data Part. |
| correlation id | **Task id / context id** | A Task is the stateful unit of work with an id, status, artifacts and optional history. |
| reply `kind="result"` | Task reaching **COMPLETED** with an **Artifact** (made of Parts) | |
| reply `kind="error"` (timeout, not_authorised, malformed_output …) | Task **FAILED** / **REJECTED** (terminal) or **AUTH_REQUIRED** (interrupted) | Spec states named in what we read: WORKING, INPUT_REQUIRED, AUTH_REQUIRED, COMPLETED, FAILED, CANCELED, REJECTED. Full list: see the spec. |
| `kind="cancel"` | **CancelTask** | Spec method names are PascalCase in 1.0 (SendMessage, SendStreamingMessage, GetTask, ListTasks, CancelTask, SubscribeToTask). |
| `deadline_s` | *no deadline field confirmed in what we read (unverified)* | Enforce deadlines in the client (HTTP timeout + cancel). Our bus converts a late answer into an error. |
| `context_refs` (references, not transcripts) | Parts that reference files/data; task history is optional | Sharing references is our design rule, not an A2A requirement. |
| bus `MessageBus` (in-process) | **Bindings**: JSON-RPC, gRPC, HTTP+JSON/REST | Well-known card URI per spec: `https://<host>/.well-known/agent-card.json`. |
| requester identity set by the host, never in the payload | Auth in the transport: servers MUST reject missing/invalid credentials; card declares `securitySchemes` | The spec treats credentials as secrets sent over encrypted connections. That credentials must stay out of message payloads is **our rule** (not confirmed as spec text). |

Governance: the spec page lists The Linux Foundation as author and says A2A has joined the Agentic AI Foundation.

## 2. Microsoft Agent Framework (Python)

* Package **`agent-framework-a2a`**, installed with `pip install agent-framework-a2a --pre` (the `--pre` flag = prerelease
  package at the time of checking). Classes: `A2AAgent` (client side: wrap a remote A2A agent so it behaves like a local agent),
  `A2AExecutor` (server side), both from `agent_framework.a2a`; `A2ACardResolver` comes from the `a2a-sdk` package
  (`from a2a.client import A2ACardResolver`).
* `A2AAgent(name=..., url=...)` builds a minimal card and uses JSON-RPC; or resolve a card first and pass `agent_card=`.
* Card path discrepancy on the same Learn page: the Python section shows `/.well-known/agent.json`, the .NET section and the
  A2A spec show `/.well-known/agent-card.json`. Use what your `a2a-sdk` version resolves; verify before go-live.
* Not installed in this repo (we only have `agent-framework-core`); the simulation does not depend on it.

## 3. Foundry Agent Service

* **Calling a remote A2A agent** from a Foundry agent: the **A2A tool**. Tool type `a2a` targets A2A **1.0** and is
  **generally available**; `a2a_preview` targets 0.3 and is **preview**. Created via a project connection
  (`azd ai connection create --kind remote-a2a`, or portal Tools > Custom > Agent2Agent). Auth options include
  `project-managed-identity`, `agentic-identity`, `oauth2`, `custom-keys`, `user-entra-token`, and `AgentOnBehalfOfUser`
  (**preview**). Limits: text only, no streaming; A2A tasks/contexts retained 60 days; the classic "Connected Agents" tool is not
  in the new Foundry Agent Service. Microsoft advises treating third-party agent card descriptions as **untrusted input** (same
  rule as our bus: a card never grants permission).
* **Exposing a Foundry agent as an A2A endpoint**: prompt agents (responses protocol). A2A 1.0 **GA**, 0.3 **preview**; if a
  request names no version Foundry serves 0.3, so production clients must select 1.0 explicitly (`A2A-Version: 1.0` header).
  **Entra ID only** (no keys, no anonymous card); caller needs the *Foundry Agent Consumer* role; token scope
  `https://ai.azure.com/.default`; v1.0 = JSON-RPC only; card at `…/endpoint/protocols/a2a/agentCard/v1.0` (not the well-known
  path). Whether hosted agents can be exposed the same way was not stated on the page (*unverified*).
* **Identity**: Microsoft Entra Agent ID gives agents their own identities (blueprints → agent identities) and supports OAuth 2.0,
  MCP and A2A. The page carried no preview/GA label (*status unverified*); Agent 365 licensing applies to some features.

## 4. What maps to what in the client tenant

| Lab concept | Azure |
|---|---|
| `INVESTIGATION_CARD.identity = agent.investigator` | Entra agent identity or user-assigned managed identity; RBAC only on the read APIs + propose |
| KnowledgeAgent answers with the requester's rights | On-behalf-of flow (OBO) to Azure AI Search with security trimming by Entra groups |
| bus rejects tokens/transcripts in payloads | Tokens in the `Authorization` header only; APIM policy can reject bodies that carry `Bearer`/JWT patterns (*our design*) |
| deadline + one retry + escalate | HTTP client timeout + `CancelTask` + escalation to a human queue |
| delivery log + audit events | Foundry tracing / OpenTelemetry → Application Insights; audit to immutable storage |

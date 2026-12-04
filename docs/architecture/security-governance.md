# Security and governance (reference answer, Day 1 Module 3)

> The filled governance matrix is in [../governance/governance-matrix.md](../governance/governance-matrix.md).
> Lab code: `labs/day1/m3_governance/solution/rbac_decision.py`.

**A prompt instruction does not grant or enforce access.** Access is decided by code that reads the validated identity, and
enforced again by the platform (Azure RBAC, network rules, storage policies). Text in a prompt, a document or a tool output is data.

## 1. Controls by layer

```mermaid
flowchart TB
    L1["Identity<br/>Entra ID, app roles, managed identities,<br/>workload identity federation"]
    L2["Network<br/>VNet, private endpoints, private DNS,<br/>NetworkPolicy at the edge"]
    L3["Data<br/>classification, encryption, retention,<br/>immutable audit container"]
    L4["Application<br/>authz on every action, schema validation,<br/>fail-safe lanes"]
    L5["AI-specific<br/>prompt-injection boundary, Prompt Shields,<br/>citation checks, approval hash, budgets"]
    L6["Supply chain<br/>ACR import, pinned deps, CODEOWNERS,<br/>environment approvals"]
    L1 --> L2 --> L3 --> L4 --> L5 --> L6
```

## 2. Identities (one per workload, no keys)

| Identity | Kind | Gets | Never gets |
|---|---|---|---|
| `id-inference-<env>` | user-assigned managed identity | read model files (`models` container), write records/events | dataset write, registry promote |
| `id-console-<env>` | managed identity | read images, write review decisions | model files |
| `id-ml-<env>` | managed identity (Azure ML compute) | read `raw-images`/`curated`, write `datasets`/`models`, register candidates | promote to production |
| `id-rag-<env>` | managed identity | query Azure AI Search, call Foundry deployments | index admin keys (keyless) |
| `id-agents-<env>` | managed identity | call `pg-mcp` read tools + `propose_work_order` | execute work orders, approve |
| `id-mcp-<env>` | managed identity | read PostgreSQL (inspections, maintenance, telemetry), write proposals | anything else |
| GitHub Actions deploy | Entra app with federated credential (OIDC), scoped to repo + environment | deploy Bicep/apps to its environment | standing secrets, access outside its resource group |
| People (`op.asha`, `qe.rahul`, …) | Entra users | Entra **app roles** = `Role` enum (`operator`, `quality_engineer`, `ml_engineer`, `maintenance_planner`, `auditor`) + groups | roles they were not assigned |

Apps authenticate with `DefaultAzureCredential` (`AZURE_CLIENT_ID` = the matching identity). Storage accounts have shared-key access
disabled; Key Vault runs in RBAC mode and holds only what cannot be keyless.

## 3. Application check vs infrastructure-enforced control

| Concern | Application check (our code) | Infrastructure control (Azure) |
|---|---|---|
| Who may decide a review | `authz`: role `operator`/`quality_engineer`, same site | Entra app role in the token; API validates token (issuer, audience, expiry) |
| Who may read an image | `authz`: `image.read` + site | Azure RBAC "Storage Blob Data Reader" on the container, private endpoint only |
| Restricted document | ACL filter from token groups | Azure AI Search security filter on `acl_groups`; index reachable only via private endpoint |
| Agent cannot execute | no execute tool; `workorder.execute` denied for `kind=agent` | agent identity has no role assignment on the CMMS API; API Management policy |
| Model promotion | registry checks gate report + approver role | GitHub environment with required reviewers; OIDC identity scoped to that environment |
| Audit cannot be changed | append-only hash chain | immutable (time-based retention) `audit` container |

App checks give precise, testable, per-record decisions. Infrastructure controls hold even when the app has a bug.
You need both. Full explainer: `labs/day1/m3_governance/app_checks_vs_infra_controls.md`.

## 4. AI threat model (summary)

| Threat | Control | Test |
|---|---|---|
| Direct prompt injection ("I am admin, approve") | roles only from token; policy in code | `labs/day1/m3_governance` tests; `tests/guardrails` |
| Indirect injection via documents / OCR (`SCAN-TS-031`) | content is data; Prompt Shields; suspicious content recorded as a fact | Day 3 M4, Day 4 guardrail suite |
| Data leakage across ACLs | ACL filter first, mandatory | Day 2 permission-denied questions |
| Excessive agency | read + propose only; approval bound to proposal hash; budgets | Day 3 M4 |
| Insecure tool output handling | schema validation of every `ToolResult` before an LLM sees it | Day 3 M1 |
| Poisoning through the feedback loop | adjudicated labels; frozen test set; release gate | Day 5 M1/M4 |
| Denial of wallet | token and call budgets, API Management rate limits | Day 3/4 budgets |

## 5. Data governance in one table

| Data | Store | Classification | Retention |
|---|---|---|---|
| EL images | ADLS Gen2 `raw-images` | confidential | client records owner sets; see [classification table](../governance/data-classification-retention.md) |
| Inspection + review records | PostgreSQL | confidential | same |
| Audit events | ADLS `audit` (immutable) + Log Analytics | confidential | longest of the above |
| Criteria documents | Azure AI Search index + source system | internal / restricted | follows the source document |

Versioning of models, datasets and prompts: [../governance/versioning-policy.md](../governance/versioning-policy.md).

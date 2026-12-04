# Governance matrix — PanelGuard reference (filled)

> Trainer answer key for Day 1 Module 3. Blank version: [../templates/governance_matrix.md](../templates/governance_matrix.md).
> The lab code `labs/day1/m3_governance/solution/rbac_decision.py` implements the application-check half of these rows and
> its tests prove the allowed and denied cases.

Rule zero: **a prompt instruction does not grant or enforce access.** Permission comes from the validated identity (Entra ID token
or managed identity) and is enforced in code **and** by the platform.

Abbreviations: *App* = check in our application code (`pg_common.authz` / `can()`); *RBAC* = Azure role assignment; *MI* = managed
identity; *PE* = private endpoint; *APIM* = Azure API Management; *GH env* = GitHub environment with required reviewers.

| Actor | Resource / action | Permission | Enforcement point | Owner | Audit evidence |
|---|---|---|---|---|---|
| Operator `op.asha` (app role `operator`, site `PUNE-01`) | Images in ADLS `raw-images` / read for parts in the review queue | Allow, own site only | App: `image.read` + site check; console serves the image through its MI ("Storage Blob Data Reader"); PE only | Quality engineering lead | `AuditEvent` allow/deny with `trace_id`; storage diagnostic logs in Log Analytics |
| Operator | Inspection record / review decision (`review.decide`) | Allow, own site | App: role + site; Entra token validated by the console API | Quality engineering lead | `ReviewTask` with `reviewer_id`, `decided_at`; audit event |
| Operator | Labels, datasets, models, prompts / any write | Deny | App: no role grants it; no RBAC assignment exists | Quality engineering lead | Deny events in audit log |
| Quality engineer `qe.rahul` | Labels / adjudicate and write (`label.write`) | Allow | App: role; label store write via console API MI | Quality manager | Label row with `source`, annotators, agreement, dataset version |
| Quality engineer | Model registry / promote candidate → shadow → canary → production | Allow with approval | GH env `shadow`/`canary`/`prod` required reviewers; App: registry checks gate report passed | Quality manager | Release event (`from_stage`, `to_stage`, actor, gate report URI); GitHub deployment log |
| Quality engineer | Criteria documents / write new revision | Allow | Document control system workflow; index refresh by ingestion pipeline MI | Document control | Document revision history; ingestion run log |
| Quality engineer | Restricted document `SQA-PV-007` / read | Deny unless in group `supplier-quality` | App: ACL filter from token groups; Azure AI Search security filter on `acl_groups` | Supplier quality manager | Retrieval trace with `used_filters`; deny event |
| Supplier quality engineer (group `supplier-quality`; lab example `sq.kiran` in Day 1 M3 — in the reference world only `aud.meera` is in this group) | Restricted document `SQA-PV-007` / read | Allow | Same as above | Supplier quality manager | Retrieval trace; answer citations |
| ML engineer `ml.neha` | Datasets / create new version, freeze split (`dataset.write`) | Allow | Azure ML workspace RBAC; pipeline MI `id-ml-*` has "Storage Blob Data Contributor" on `datasets` only | ML lead | `DatasetManifest` (`version`, `parent_version`), MLflow run |
| ML engineer | Model registry / register candidate (`model.register`) | Allow | Azure ML registry RBAC; App: registry | ML lead | `ModelRecord` (dataset version, code sha, ONNX sha256) |
| ML engineer | Model registry / promote, deploy | Deny | GH env reviewers exclude the author; App: `model.promote` not in role | Quality manager | Deny event; GitHub approval history |
| ML engineer | Prompts / change (`prompt.write`) | Allow via pull request | Git branch protection + CODEOWNERS (quality engineering co-owns prompts) | ML lead + QE | PR review record; prompt version in every trace |
| ML engineer | Edge emergency rollback (`model:rollback`) | Allow, audited | App: admin endpoint role check; Entra token | ML lead | Audit event + incident note |
| Maintenance planner `mp.vikram` | Work order / approve (`workorder.approve`) | Allow, not own proposals | App: role + approval bound to proposal hash + separation of duties | Maintenance manager | `Approval` (`proposal_hash`, approver, time); audit event |
| Maintenance planner | Work order / execute (simulated CMMS call) | Allow after approval | Workflow code: execute only with matching approval; idempotency key = proposal hash | Maintenance manager | Work-order row `executed_at`; audit event |
| Auditor `aud.meera` | All records, audit log / read | Allow, read-only, all sites | App: auditor role, site `*`; "Log Analytics Reader"; storage read on `audit` | Internal audit | Audit read events |
| Auditor | Any write or decision | Deny | App; no write RBAC | Internal audit | Deny events |
| Inference service `svc.inference` (MI `id-inference-*`) | Model files / read; inspection records + events / write | Allow, own site | RBAC: "Storage Blob Data Reader" on `models`; Event Hubs "Data Sender"; PostgreSQL role limited to insert | Platform owner | Service logs; `InspectionResult` with `trace_id` |
| Inference service | Datasets, registry, prompts / any | Deny | No RBAC assignment; App | Platform owner | — (no path exists) |
| Investigation agent `agent.investigator` (MI `id-agents-*`) | MCP tools / read history, maintenance, telemetry, criteria | Allow, own site | App: tool-level `authz` with the agent principal; APIM `validate-jwt`; PE | Platform owner + QE | `ToolResult` with `trace_id`; audit allow events |
| Investigation agent | Work order / propose (`workorder.propose`) | Allow, max one per run | App: role + workflow budget | Maintenance manager | `WorkOrderProposal` with `evidence_refs` |
| Investigation agent | Work order / approve or execute; labels; promote; prompt write | Deny always | App: agent rule (kind `agent`) overrides any role; no execute tool exposed; no RBAC on CMMS | Platform owner | Deny events listed in `InvestigationReport.denied_actions` |
| Investigation agent | Restricted document | Deny (not in `supplier-quality`) | ACL filter | Supplier quality manager | Retrieval trace |
| GitHub Actions deploy identity (OIDC federated credential) | Azure resources / deploy Bicep + apps to its environment | Allow, scoped to the environment's resource group | Entra federated credential subject = repo + environment; RBAC scoped to the resource group; GH env reviewers | Platform owner | GitHub deployment log; Azure Activity Log |
| GitHub Actions deploy identity | Data plane (images, datasets, records) | Deny | No data-plane RBAC assignment | Platform owner | Activity Log shows none |
| Anyone | Audit log / modify or delete | Deny | Immutable (time-based retention) `audit` container; hash chain verify | Records owner | `AuditLog.verify()` result; storage policy state |
| Anyone (prompt, document or tool text claiming rights) | Any action | No effect | App ignores content for authorisation; Prompt Shields flag it | Security owner | Suspicious-content fact in report; guardrail test results |

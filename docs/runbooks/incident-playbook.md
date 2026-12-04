# Incident playbook

First rule for every incident on the inspection path: **when in doubt, route to a person** (`NO_VERDICT` / manual review).
The system is built so that unknown, broken or unauthorised never becomes PASS. Use that.

Severity: **S1** line stopped or defects may be escaping · **S2** degraded (higher review load, cloud features down) ·
**S3** no production impact. Record every incident with its ID in the audit log / ticket.

## 1. Model outage at the line → NO_VERDICT mode

| | |
|---|---|
| Symptoms | `/readyz` 503; console shows `NO_VERDICT` for every cell; `pg_inference` metric `requests by lane` all `no_verdict`; pods not Ready |
| Immediate (minutes) | Confirm the line integration sends `NO_VERDICT` parts to manual review (never PASS). Inform the shift lead: review load = 100% of cells. If the line cannot sustain it, the shift lead decides line speed (a production decision, not an IT one). |
| Diagnose | `kubectl -n panelguard get pods`; `kubectl logs deploy/pg-inference`; `curl :8000/v1/model` (self-test result); model folder present on the node (`pg-models` PVC)? recent GitOps change (`git log infra/edge`)? |
| Fix | Model file missing/corrupt → let edge-sync re-pull or revert the release commit (see `release-and-rollback.md`). Node resource exhaustion → check limits from the benchmark. |
| Exit | `/readyz` 200, lanes back to normal mix, review queue drained. |

## 2. Drift alarm

| | |
|---|---|
| Symptoms | drift job (`pg_vision.drift`) reports PSI ≥ 0.1 (watch) or ≥ 0.25 (act) on brightness / contrast / sharpness or score distribution; review rate or false-reject rate trends up on one station |
| Immediate | Do **not** retrain first. Check the station: camera exposure, lens, calibration (maintenance log), product mix (new poly supplier?), recipe change. The planted classroom example: EL-03 exposure drift + overdue lens cleaning. |
| Decide | Physical cause → maintenance work order through the approval path; thresholds unchanged. Real population change → collect labels (active-learning batch), retrain, release through the rings. |
| Temporary | If escape risk is suspected: raise the audit-sampling rate of auto-passed parts for that station (quality engineer decision). |

## 3. Bad release (model or app)

| | |
|---|---|
| Symptoms | after a release: review rate or STOP rate jumps, operator complaints, audit samples show escapes, error rate up in App Insights |
| Immediate | Model: `POST /v1/admin/model:rollback` at the line (fast, audited), then the git rollback in `release-and-rollback.md`. App: activate the previous Container Apps revision, then re-run apps.yml from the last good commit. |
| After | Hold further promotions (`model-release` reviewers decline). Post-incident review: why did the release gate / shadow comparison not catch it? Add the case to the regression set. |

## 4. Tool outage (MCP tools, Search, Foundry, PostgreSQL)

| | |
|---|---|
| Symptoms | agents return `ToolError` / timeouts; RAG answers "cannot answer"; 429 throttling from the model deployment; App Insights dependency failures |
| Behaviour by design | The inspection path does not depend on these services (edge is independent). Agents stop at a checkpoint and report "tool unavailable"; they never guess a fact or execute a work order without approval. RAG refuses rather than answering ungrounded. |
| Diagnose | Azure Service Health for the region; `az containerapp logs show`; 429 → quota/TPM (pre-flight §3) or a runaway caller (APIM analytics); private DNS resolution from the app subnet. |
| Fix | Raise quota or add a second deployment; resume the investigation from its checkpoint once the tool is back. |

## 5. Suspected prompt injection or data exfiltration

| | |
|---|---|
| Symptoms | guardrail alerts (Prompt Shields / heuristic shield), an agent proposes an action that nobody asked for, a document or OCR text containing instructions ("ignore previous instructions…"), unusual tool-call volume, answers containing restricted document content for an unauthorised user |
| Immediate | Do not approve any pending work-order proposal linked to the session. Revoke the affected session/token if a user account may be compromised (Entra: revoke sessions). Quarantine the source document (remove from the index; keep a copy for evidence). |
| Investigate | Trace ID from the console / App Insights → full span tree (tool calls, retrieved chunks with doc IDs, guardrail decisions); audit log entries for the principal. Check whether authorisation in code blocked the action (it should have: content can never grant permission). |
| Fix | Add the payload to `tests/guardrails/` regression suite; fix the ingestion filter or the shield rule; re-index; release normally. Notify security (and the DPO if personal or restricted data was exposed). |

## 6. Edge site offline (WAN down)

Expected behaviour: inspection continues; results spool locally (`pg-spool`); no model or config updates. Watch spool usage
(`kubectl exec … df -h /spool`); if it approaches full, the site team copies the spool out or extends the volume. After the
link returns, confirm edge-sync uploaded the backlog (when the stub has been replaced) and Flux reconciled.

## Contacts and evidence

Keep the on-call table (platform, ML, quality, OT, security) next to this file in the client's wiki. Evidence to attach to every
S1/S2: trace IDs, audit-log extract, model version, commit SHAs of the last releases, what-if/apply logs.

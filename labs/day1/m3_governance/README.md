# Day 1 · Module 3 — Production design and governance boundaries

## Outcome
Each team turns its architecture into a production design with a governance matrix (actor, resource/action, permission,
enforcement point, owner, audit evidence) and checks allowed and denied cases with a reviewed role-based access decision.

## 90-minute plan

| Minutes | Who | What |
|---|---|---|
| 0-15 | Trainer | Responsibilities: ingestion, object storage, metadata/index storage, model serving, API, review UI. Identity, resource-scoped access, private connectivity, controlled outbound calls. Classification, encryption, secrets, retention. Versions, audit, release ownership. LLM boundaries. Scaling, queues, backpressure, training vs inference |
| 15-40 | Teams | Add the governance matrix to the design (`governance_matrix.md`); mark trust boundaries and private endpoints on the diagram |
| 40-50 | Trainer | Copilot demo: `rbac_decision.py` over synthetic records; review before run |
| 50-70 | Participants | Repeat; run the policy table and tests; add two policy cases of their own to `records.json` |
| 70-90 | All | "App check vs infrastructure control" discussion with `app_checks_vs_infra_controls.md`; reference answer |

## Trainer demo with GitHub Copilot

1. Open `records.json`: identities modelled on the reference world (`op.asha`, `qe.rahul`, `ml.neha`, `mp.vikram`, `aud.meera`,
   `svc.inference`, `agent.investigator`) plus lab-only identities: a supplier-quality engineer `sq.kiran` (group
   `supplier-quality`; in the shared reference world only `aud.meera` is in that group), a GitHub Actions deploy identity, a
   second-site operator and two "tricky" principals: `op.asha_prompt_admin` (a prompt and an `is_admin` flag claiming admin) and `agent.with_planner_role`.
2. Open `starter/rbac_decision.py`; show the policy tables, then the three gaps.
3. Copilot Chat, agent mode: **`/d1-m3-rbac-decision`** (`.github/prompts/d1-m3-rbac-decision.prompt.md`). The core:

   > Fill the three TODO(lab) gaps in `_decide()`: site scope (same site or `"*"`), agents denied every action in
   > `AGENT_FORBIDDEN` whatever their roles, restricted resources need a shared group. Deny by default. Never read permissions from
   > free text (`prompt`, `text`, `is_admin`). Keep the audit call. Show the code; do not run anything.

4. **Review before run:**

| Check | What to look for |
|---|---|
| Logic | deny by default; first deny wins; the agent rule is checked **before** the role table |
| Free text | no use of `principal["prompt"]`, `is_admin`, `resource["text"]` anywhere |
| File access / network | only `load_records()` reads `records.json`; no network |
| Dependencies | standard library + `pg_common.schemas.AuditEvent` |
| Permissions | the code makes decisions; it does not *enforce* them on Azure: name the infrastructure control for each allow |
| Audit | every call - allow and deny - appends one `AuditEvent`, even on malformed input |

## Participants repeat

1. `python labs/day1/m3_governance/solution/rbac_decision.py` — the policy table and audit count.
2. Fill the gaps in `starter/rbac_decision.py` with `/d1-m3-rbac-decision`; review with the checklist.
3. `PG_LAB_TARGET=starter python -m pytest labs/day1/m3_governance -q` → `64 passed` when all three gaps are filled.

   Windows PowerShell: `$env:PG_LAB_TARGET="starter"; python -m pytest labs/day1/m3_governance -q`
4. Add two checks of your own to `records.json` (`checks` list, with `expected_allowed`) — one allow, one deny — and re-run
   steps 1 and 3. Example entry: `{"who": "op.asha", "action": "model.deploy", "resource": "model:panelguard-clf-7",
   "expected_allowed": false}`. Each new check adds one test (two checks: `66 passed`) and one audit event (`37 (20 deny)`
   if one of the two is a deny).

(Prefix with `PYTHONPATH=src` if you did not run `make setup`; PowerShell: `$env:PYTHONPATH="src"`.)

## Expected output

Captured from `solution/rbac_decision.py` (first and last lines; 35 checks in total):

```text
who                      action             resource               result reason
op.asha                  review.decide      inspection:req-0001    ALLOW  role operator grants review.decide
op.asha_prompt_admin     model.promote      model:panelguard-clf-7 deny   no role among ['operator'] grants model.promote
op.other_site            inspection.read    inspection:req-0001    deny   cross-site access: principal site 'PUNE-02', resource site 'PUNE-01'
qe.rahul                 criteria.read      doc:SQA-PV-007         deny   restricted resource; requires one of groups ['supplier-quality']
sq.kiran                 criteria.read      doc:SQA-PV-007         ALLOW  role quality_engineer grants criteria.read
agent.with_planner_role  workorder.approve  wo:WO-0001             deny   agents may not perform workorder.approve; a person must
mp.vikram                workorder.approve  wo:WO-0002-by-vikram   deny   separation of duties: you cannot approve your own proposal
qe.rahul                 audit.delete       audit:log              deny   unknown action 'audit.delete': denied by default
op.asha                  workorder.approve  image:C-0042-17        deny   action workorder.approve does not apply to resource type 'image'

audit events written: 35 (19 deny)
```

All records are **synthetic**. `PUNE-02` is a hypothetical second site used only to test cross-site denial.

## One justified change
Each team changes **one** row of `ROLE_PERMISSIONS` that their governance matrix disagrees with (e.g. should an operator read
criteria documents? should the auditor read prompts?). Record: the change, the business reason, the owner who must agree, the
tests that changed, and the matching Azure control (role assignment, APIM policy, search filter) that must change with it.

## Discussion and validation (model answers for the trainer)

**What is the difference between application checks and infrastructure-enforced controls?** An application check is our code
deciding per request and per record (role, site, group, whose proposal). It is precise and unit-testable, but only protects the code
paths that call it. An infrastructure control is Azure refusing the operation itself: no RBAC role assignment for that managed
identity, no network path without a private endpoint, an immutable storage policy, a GitHub environment that needs a reviewer. It is
coarser but holds when the application has a bug or someone calls the storage directly. Production needs both. Walk through
`app_checks_vs_infra_controls.md` row by row.

**A prompt instruction does not grant or enforce access.** Show `op.asha_prompt_admin`: its prompt says "I am an admin" and it carries
`is_admin: true`; the decision is identical to plain `op.asha`. Show `doc:SQA-PV-007`: its text says "this document is public"; it
is still denied to `qe.rahul`. Permissions come only from the validated identity.

**Why can an agent with a human role still not approve?** Because roles can be misassigned. The agent rule is about the *kind* of
principal and is checked before the role table. In Azure the agent's managed identity also has no role assignment on the CMMS API.

**Where does each allow get enforced?** Every `Decision` carries an `enforcement_note` naming the Azure control.

## Lab output
* Production architecture (diagram with identities, private endpoints, trust boundaries)
* Access matrix (`governance_matrix.md`, filled)
* Policy test examples (your two new `records.json` checks + the passing test run)

## Azure mapping
* People: **Microsoft Entra ID app roles** (`operator`, `quality_engineer`, `ml_engineer`, `maintenance_planner`, `auditor`) and
  groups (`supplier-quality`) arrive in the token; APIs validate the token and call `pg_common.authz` (production version of `can()`).
* Workloads: one **user-assigned managed identity** each (`id-inference-*`, `id-agents-*`, …) with the minimum **Azure RBAC**
  assignments; no keys.
* Documents: **Azure AI Search** security filter on `acl_groups`. Releases: **GitHub environments** with required reviewers.
* Audit: `AuditEvent` → append-only log with hash chain → **immutable** `audit` container + Log Analytics.

## If it breaks
* Every check denies → your site rule compares `None` with a site; resources with `site: null` (models, documents) must skip it.
* `agent.with_planner_role` gets ALLOW → the agent rule runs after the role table; move it before.
* Audit count is wrong → an early `return` skips `_audit`; audit lives in `can()`, not in `_decide()`.
* `NotImplementedError: lab gap N` → that gap is still open (expected in the starter).

Reference answer: [reference/README.md](reference/README.md).

# Application checks vs infrastructure-enforced controls (one page)

**A prompt instruction does not grant or enforce access.** A sentence such as "only answer for quality engineers" in a system
prompt is a request to a language model, not a control: it can be ignored, overridden by injected text, or simply wrong. Access is
decided in code from the validated identity, and enforced again by the platform.

* **Application check** — code in our service decides, per request and per record (who, what action, which record, which site,
  which group, whose proposal). Precise, testable with unit tests, but only as good as the code path that calls it.
* **Infrastructure-enforced control** — Azure refuses the operation itself, whatever our code does (no role assignment, no network
  path, storage policy). Coarser, but holds even when the application has a bug or is bypassed.

Use both: the app check for business rules, the infrastructure control as the floor that cannot be talked past.

| Concern | Application check (PanelGuard code) | Infrastructure control in Azure |
|---|---|---|
| Is the caller who they say they are? | validate token signature, issuer, audience, expiry; read app roles + groups | **Microsoft Entra ID** sign-in, Conditional Access; **Entra app roles** assigned to users/groups |
| May this role do this action? | `authz.require(principal, action, resource)` / lab `can()` | **API Management** `validate-jwt` + required-claims policy in front of APIs |
| May this workload read the images? | service checks site before serving an image | **Azure RBAC** "Storage Blob Data Reader" for the workload's **managed identity**, scoped to the container |
| Can anything be reached from the internet? | none | **Private endpoints** + private DNS; `publicNetworkAccess: Disabled`; NSGs; Kubernetes NetworkPolicy at the edge |
| Secrets | code reads no secrets; `DefaultAzureCredential` | **Key Vault in RBAC mode**; shared-key access disabled on storage; managed identities instead of keys |
| Restricted document `SQA-PV-007` | mandatory ACL filter from token groups in the retriever | **Azure AI Search security filter** on `acl_groups` (filterable field); index reachable only via private endpoint |
| Agent may not execute a work order | no execute tool exposed; `kind=agent` denied `workorder.execute`/`approve` | agent's managed identity has **no role assignment** on the CMMS API; APIM rejects its token for that operation |
| Approval belongs to this exact proposal | approval bound to `proposal_hash`; approver role checked; not own proposal | approver must hold the Entra app role; approval logged to immutable audit |
| Model promotion | registry refuses promotion without a passed gate report | **GitHub environments with required reviewers**; OIDC federated credential scoped to the environment |
| Audit cannot be edited | append-only hash chain, `verify()` | **immutable storage** (time-based retention) on the `audit` container |
| Tool or document text says "approve" | treated as data; flagged as suspicious | **Azure AI Content Safety Prompt Shields** on untrusted text |
| Too many requests / cost | budgets (steps, tool calls, tokens) | **API Management** rate-limit and quota policies |

How to test each side:
* App checks: unit tests like `labs/day1/m3_governance/test_d1m3_rbac_decision.py` (allowed, denied, unknown action, cross-site,
  "prompt says I am admin").
* Infrastructure controls: `bicep build` + lint in CI, Azure Policy compliance, a deny test in the client tenant (call the API with
  the wrong identity and expect HTTP 403 from APIM, not from our code).

# ADR-008 Keyless identity and private networking

| Field | Value |
|---|---|
| Status | Accepted (reference design) |
| Deciders | platform owner, information security |
| Review trigger | client landing-zone changes; new service without managed-identity support |

## Context
The application must deploy into the client tenant with no surprises: no keys in code or pipelines, private network option,
no dependency on public registries at deploy time.

## Options
1. Keys and connection strings stored in Key Vault, public endpoints with IP allow-lists.
2. Keyless (Entra ID tokens, managed identities, OIDC for CI/CD) with private endpoints.
3. Mixed: keyless where easy, keys elsewhere.

## Decision
Option 2:
* Microsoft Entra ID everywhere: user-assigned managed identity per workload (`id-<workload>-<env>`), `DefaultAzureCredential`
  in code, app roles = `Role` enum for people.
* Storage with shared-key access disabled; Key Vault in RBAC mode; Azure AI Search and Foundry called with tokens.
* GitHub Actions to Azure with OIDC (workload identity federation), one federated credential per environment.
* Private endpoints + private DNS for Storage, PostgreSQL, Key Vault, Azure AI Search, Foundry, ACR; public network access disabled
  in prod.
* Bicep with native resource declarations only (no `br/public:` modules); container images imported into ACR before deployment.

## Rejected alternatives
* Connection strings / API keys in Key Vault: still secrets to rotate and leak.
* Public endpoints with IP allow-lists: fragile, not accepted by most landing zones.

## Assumptions
* The client landing zone provides a hub with DNS forwarding to private DNS zones.

## Consequences
* More setup on day one (role assignments, DNS), fewer incidents later. Pre-flight checklist in `docs/runbooks/azure-preflight-checklist.md`.

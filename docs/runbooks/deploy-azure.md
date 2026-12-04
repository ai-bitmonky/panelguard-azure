# Deploying PanelGuard to Azure

Status of this guide: the Bicep **builds and lints clean**, the workflows and manifests **lint clean**; the steps below have
**not** been executed against a real subscription by the authors. Run every step in **dev** first and keep the what-if output.

Two paths:

* **Dev shortcut** — `azd up` from a laptop or the dev container into a dev subscription (public endpoints, small SKUs).
* **Pipeline path** (test/prod) — GitHub Actions with OIDC: `infra.yml` → `apps.yml` → `ml-train.yml` → `ml-release.yml`.

Before either: complete [azure-preflight-checklist.md](azure-preflight-checklist.md).

---

## Dev shortcut: `azd up`

```bash
az login && azd auth login
azd env new pg-dev                                  # environment name -> resource names
azd env set AZURE_LOCATION <region>                 # an allowed region with your model quota
azd env set AZURE_RESOURCE_GROUP rg-panelguard-dev  # resource-group scoped deployment (beta in azd)
azd env set PG_TAG_OWNER <team> && azd env set PG_TAG_COST_CENTER <cc>
azd up                                              # provision infra/main.bicep + build 4 images in ACR + deploy
```

* `azd` reads `infra/main.parameters.json` (dev settings). Model deployments are **not** in that file: add a
  `modelDeployments` value there, or use the CLI path below, once you have chosen models that exist in your region.
  Without models the apps run on the offline stub LLM (`PG_LLM=stub`).
* Images are built **in ACR** (`remoteBuild: true`), so your laptop needs no Docker and pulls nothing from Docker Hub.
* `azd down` deletes the resource group. Key Vault has purge protection: the vault name stays reserved for 90 days.

---

## Pipeline path (test / prod)

### Step 1 — Bootstrap identity and OIDC (once per environment)

Run by someone with app-registration rights and Owner / User Access Administrator / RBAC Administrator on the resource group:

```bash
infra/scripts/bootstrap-github-oidc.sh <org> <repo> dev  <dev-subscription-id>  rg-panelguard-dev  <region>
infra/scripts/bootstrap-github-oidc.sh <org> <repo> prod <prod-subscription-id> rg-panelguard-prod <region>
```

It creates an Entra app + service principal per environment, federated credentials for
`repo:<org>/<repo>:environment:<env>` (and `…:pull_request` for dev), **Contributor** on the RG and **Role Based Access
Control Administrator constrained to the 16 built-in roles PanelGuard assigns**. No client secret is created.
Then set the GitHub environment variables it prints — details in [github-oidc-setup.md](github-oidc-setup.md).

### Step 2 — Entra app registrations for the APIs (security team)

Full procedure and the trust assumption: [identity-and-auth.md](identity-and-auth.md).

* `panelguard-api` (console + RAG API + agents API + inference API) and `panelguard-mcp` (MCP API): expose
  `api://<client-id>`, define app roles matching `pg_common.schemas.Role` (`operator`, `quality_engineer`, `ml_engineer`,
  `maintenance_planner`, `auditor`, `admin` for users/groups; `service`, `agent` for applications), assign **groups** to
  roles (the identity team does it in Enterprise applications; business owners request), and add the `groups` claim
  (group IDs) to access tokens.
* Put the `panelguard-api` client ID into the GitHub environment variable `PG_APP_AUTH_CLIENT_ID`. With it,
  `enableBuiltInAuth` (default `true` in prod, `PG_ENABLE_BUILT_IN_AUTH`) adds Container Apps built-in authentication
  (Microsoft Entra ID, audience `api://<client-id>`, issuer = your tenant, unauthenticated → 401, no client secret) to every
  container app and sets `PG_AUTH_MODE=easy-auth`. Without the client ID the apps run with `PG_AUTH_MODE=none` and refuse
  every caller.
* Set `PG_GROUP_MAP` on the apps (JSON: group object id → `all-employees` / `quality-engineering` / `maintenance` /
  `supplier-quality`) so document security trimming works, and `PG_DEFAULT_SITE` for a single-site deployment.
* Give the managed identity `id-agents-<prefix>-<env>` the `agent` app role on `panelguard-mcp` (this is the "invoke rights on
  MCP"; it is an Entra app-role assignment, not Azure RBAC):
  `az rest --method POST --uri https://graph.microsoft.com/v1.0/servicePrincipals/<id-agents-sp-object-id>/appRoleAssignments --body '{"principalId":"<id-agents-sp-object-id>","resourceId":"<panelguard-mcp-sp-object-id>","appRoleId":"<agent-role-id>"}'`
* Put the MCP client ID into the GitHub variable `PG_MCP_AUTH_CLIENT_ID` (used when `deployFunctionsMcp=true`).

### Step 3 — What-if

Open a PR that touches `infra/`: `infra.yml` posts the what-if as a PR comment. Or locally:

```bash
export AZURE_ENV_NAME=prod PG_HUB_DNS_ZONE_IDS='{"blob":"/subscriptions/.../privatelink.blob.core.windows.net", ...}'
infra/scripts/deploy.sh prod rg-panelguard-prod what-if
```

Read it for: resources you did not expect, `Delete` actions, policy denials (they appear as errors), role assignments.

### Step 4 — Deploy infrastructure (first time: without apps)

First deployment order matters because the registry must exist before images can be built:

1. Set GitHub variable `PG_DEPLOY_CONTAINER_APPS=false`… **or** keep the placeholder image: set `PG_PLACEHOLDER_IMAGE` to an
   image already in a registry the environment may pull from. In a locked-down tenant use the first option.
2. Run `infra.yml` (manual dispatch → `prod`; a reviewer approves the `prod` environment). The job runs what-if, then deploys,
   and writes the outputs (names and endpoints, no secrets) to the job summary.
3. Import base images into the new ACR (needs a machine that can reach `mcr.microsoft.com` once):
   `infra/scripts/import-base-images.sh <acr-name>` → set `PG_BASE_IMAGE` and `PG_PLACEHOLDER_IMAGE` variables to the ACR copies.

### Step 5 — Build and push images

Run `apps.yml` (push to `main` or manual). It runs `az acr build` for `inference`, `console`, `rag`, `agents`, `mcp`
with `BASE_IMAGE=$PG_BASE_IMAGE`. With a private ACR set `PG_ACR_AGENT_POOL` (ACR Tasks agent pool in the VNet) first.

### Step 6 — Deploy the apps

`apps.yml` → `deploy-cloud` runs the **same Bicep deployment** with `PG_CONTAINER_IMAGES` set to the new tags, so ports
(8000), health probes, identities and environment variables stay declarative. Then set `PG_DEPLOY_CONTAINER_APPS=true` (if
you used step 4.1) and re-run. Later infrastructure-only runs keep the running images (`infra/scripts/current-images.sh`).

### Step 7 — Database roles (PostgreSQL, Entra-only)

From a machine inside the VNet (or a self-hosted runner), as a member of the Postgres admin group:

```bash
AZURE_RESOURCE_GROUP=rg-panelguard-prod infra/scripts/grant-postgres-roles.sh <server>.postgres.database.azure.com <admin-group-name> pg-prod
```

### Step 8 — Seed the search index

The knowledge package's ingestion command (`python -m pg_rag build-index`) builds the index from `data/world/corpus` (classroom) or the client's approved
documents (production) into `AZURE_SEARCH_INDEX` (default `panelguard-knowledge`). Run it as the CI/CD identity (it has
Search Service Contributor + Search Index Data Contributor) from a runner that reaches the search private endpoint, with
`AZURE_SEARCH_ENDPOINT` and `AZURE_OPENAI_*` from the deployment outputs. See `labs/day2` and `src/pg_rag/` for the exact
command (see `src/pg_rag/azure/README.md`).

### Step 9 — API Management (if `deployApim=true`)

Import the RAG and MCP APIs onto the created backends, then add inbound policies: `validate-azure-ad-token` (tenant, audience
`api://<panelguard-api|mcp>`), rate limit per caller, and a call to Azure AI Content Safety Prompt Shields for user text.
Register both APIs in Azure API Center if the client uses it.

### Step 10 — Smoke tests

| Check | Command | Expect |
|---|---|---|
| Container Apps revisions healthy | `az containerapp revision list -g <rg> -n pg-rag-api -o table` | `Healthy`, `Running` |
| RAG API health | `curl https://<fqdn>/healthz` (from a VNet machine in prod) | HTTP 200 |
| Keyless model call | `az containerapp exec -g <rg> -n pg-rag-api --command "python3 -c 'from pg_common.llm import get_llm; print(get_llm())'"` | `AzureOpenAILLM`, no key used |
| Telemetry arrives | Application Insights → Live metrics / `requests` table | requests from `pg-*` |
| APIs deny without token | `curl -i -X POST https://<rag fqdn>/v1/ask -H 'content-type: application/json' -d '{"question":"x"}'` | 401 from built-in auth |
| Dev header is ignored | same call with `-H 'X-PG-Principal: mp.vikram'` | 401 |
| MCP denies without token | `curl -i https://<mcp-host>/mcp` | 401 (Functions auth) or blocked by APIM |
| Edge | see `infra/edge/README.md` | `/readyz` 200 on the line box |

### Step 11 — ML and edge

* `ml-train.yml` submits `ml/pipelines/train_eval_register.yml`; a failed release gate fails the run, a pass registers the model.
* `ml-release.yml` moves a registered version through shadow → canary line → all lines with approvals
  ([release-and-rollback.md](release-and-rollback.md)).

## Outputs you will use

`AZURE_CONTAINER_REGISTRY_ENDPOINT`, `AZURE_OPENAI_ENDPOINT`, `AZURE_AI_PROJECT_ENDPOINT`, `AZURE_SEARCH_ENDPOINT`,
`AZURE_SEARCH_INDEX`, `AZURE_ML_WORKSPACE_NAME`, `PG_POSTGRES_HOST`, `AZURE_EVENTHUBS_NAMESPACE`,
`MANAGED_IDENTITY_CLIENT_IDS`, `MANAGED_IDENTITY_PRINCIPAL_IDS`, `SERVICE_APPS`. None of them is a secret.

## Known gaps to close before production (honest list)

* The `pg-rag-api` and `pg-agents-api` images start `pg_rag.api:app` / `pg_agents.api:app` (`APP_MODULE`); both expose
  `/healthz` and `/readyz` and are tested offline, but no image has been built or started in Azure yet.
* The full list of open items: [docs/KNOWN_LIMITATIONS.md](../KNOWN_LIMITATIONS.md).
* The apps trust the `X-MS-CLIENT-PRINCIPAL` header only because built-in authentication sits in front of them; never give
  a container another route in (extra TCP ports, a second ingress, port-forwarding). See
  [identity-and-auth.md](identity-and-auth.md).
* `pg-mcp` relies on the platform (Functions built-in auth or APIM) to validate Entra tokens; the server code resolves the
  caller from `PG_PRINCIPAL` unless started with `--easy-auth`. Do not expose it without that gateway.
* Cloud apps read the synthetic reference world baked into the image (`data/world`) unless the Postgres / Search adapters are
  configured; production data adapters are a follow-up.
* The edge `edge-sync` job is a stub (reports only).

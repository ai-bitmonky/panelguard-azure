# PanelGuard infrastructure (Bicep)

`main.bicep` deploys the PanelGuard cloud side into **one existing resource group** (resource-group scope, so the deployment
identity needs no subscription-wide rights). Native resource declarations only: no `br/public:` registry modules, so it
compiles in a locked-down network. Everything is keyless: managed identities and Entra ID roles; local / shared-key auth is
disabled wherever the service allows it.

**Validation status:** `bicep build` and `bicep lint` (Bicep CLI 0.49.2, all core linter rules on, see `bicepconfig.json`)
report **0 errors and 0 warnings** for `main.bicep`; both `.bicepparam` files build clean; `tests/infra` checks structure.
Nothing has been deployed from this repository's build environment: run `what-if` in your subscription first.

## Files

| Path | What it is |
|---|---|
| `main.bicep` | entry point: naming, toggles, module wiring, private endpoints, outputs (names/endpoints only) |
| `main.parameters.dev.bicepparam` | dev: public endpoints, small SKUs, scale-to-zero, values from environment variables |
| `main.parameters.prod.bicepparam` | prod: private endpoints, `publicNetworkAccess = Disabled`, zone redundancy, Premium ACR |
| `main.parameters.json` | the same dev settings in the JSON form that `azd` reads |
| `bicepconfig.json` | linter configuration (core rules, `use-recent-api-versions` on) |
| `modules/*.bicep` | one module per concern (table below) |
| `scripts/` | `bootstrap-github-oidc.sh`, `preflight.sh`, `deploy.sh`, `import-base-images.sh`, `grant-postgres-roles.sh`, `current-images.sh` |
| `edge/` | edge deployment: Kustomize + Flux for Arc-enabled Kubernetes, IoT Edge template ([edge/README.md](edge/README.md)) |

## What each module creates

| Module | Resources | Keyless / network notes |
|---|---|---|
| `monitoring` | Log Analytics workspace, workspace-based Application Insights | local auth disabled: apps send telemetry with their identity (Monitoring Metrics Publisher) |
| `identity` | 6 user-assigned identities `id-{inference,rag,agents,mcp,ml,console}-<prefix>-<env>` | apps get `AZURE_CLIENT_ID` |
| `keyvault` | Key Vault, RBAC mode, purge protection, soft delete 90 days | no access policies; PanelGuard stores no secrets (AML dependency) |
| `storage` | ADLS Gen2 account + containers `raw-images`, `curated`, `datasets`, `models`, `audit` | shared key off, anonymous access off, TLS 1.2; optional time-based retention on `audit` |
| `acr` | Container Registry, admin user off, anonymous pull off | Premium forced when private networking is on |
| `postgres` | PostgreSQL Flexible Server + database `panelguard` + optional Entra admin | password auth **disabled**, Entra only |
| `eventhubs` | Event Hubs namespace + hub `inspection-events` + consumer group `analytics` | SAS (local) auth disabled |
| `search` | Azure AI Search with semantic ranker plan | API keys disabled (RBAC only) |
| `foundry` | Microsoft Foundry resource (`Microsoft.CognitiveServices/accounts`, kind `AIServices`, `allowProjectManagement`) + project + model deployments from parameters | local auth disabled; **no model is hard-coded** |
| `ml` | Azure ML workspace (own non-HNS storage, identity-based datastores) + `gpu-cluster` and `cpu-cluster` (names match `ml/compute/*.yml`), min 0 nodes, identity `id-ml` | managed VNet isolation optional |
| `containerapps` | Container Apps environment (workload profiles) + `pg-console`, `pg-rag-api`, `pg-agents-api`, `pg-mcp` | each app has its own identity, pulls from ACR with it, logs via diagnostic setting (no workspace key); optional built-in Entra ID authentication per app (`authConfigs`, see [identity-and-auth](../docs/runbooks/identity-and-auth.md)) |
| `functions-mcp` | Flex Consumption function app for the MCP server (+ host storage, built-in Entra auth when `mcpAuthClientId` is set) | storage via identity; basic publishing credentials off |
| `apim` | API Management (v2 tier) + backends for the RAG API and MCP | policies are added after deployment (deploy guide step 9) |
| `network` | VNet, 3 subnets + NSGs, private DNS zones (only those the hub does not own) | used only with `enablePrivateNetworking` |
| `private-endpoint` | one private endpoint + DNS zone group (called per service from `main.bicep`) | |
| `rbac` | least-privilege role assignments (next table) | built-in role GUIDs, verified 2026-12-02 |
| `zones` | exported map of private DNS zone names | |

### Role assignments (`modules/rbac.bicep`, `modules/functions-mcp.bicep`)

| Identity | Role (GUID) | Scope |
|---|---|---|
| id-inference | Storage Blob Data Contributor (`ba92f5b4-…`) | containers `raw-images`, `audit` |
| id-inference | Storage Blob Data Reader (`2a2b9908-…`) | container `models` |
| id-inference | Azure Event Hubs Data Sender (`2b629674-…`) | hub `inspection-events` |
| id-console | Storage Blob Data Reader / Contributor | `raw-images` (read) / `audit` (write) |
| id-rag | Storage Blob Data Reader; Search Index Data Reader (`1407120a-…`); Cognitive Services OpenAI User (`5e0bd9bd-…`) | `curated`; search service; Foundry resource |
| id-agents | Cognitive Services OpenAI User; Foundry User, formerly Azure AI User (`53ca6127-…`); Event Hubs Data Receiver (`a638d3c7-…`) | Foundry resource; hub |
| id-ml | Storage Blob Data Contributor; AzureML Data Scientist (`f6c7c914-…`) | `datasets`, `models`; ML workspace |
| id-mcp | Storage Blob Data Owner, Queue Data Contributor, Table Data Contributor | function host storage only |
| all six | AcrPull (`7f951dda-…`); Monitoring Metrics Publisher (`3913510d-…`) | ACR; Application Insights |
| Search service identity | Cognitive Services OpenAI User | Foundry resource (integrated vectorisation) |
| CI/CD identity (`deploymentPrincipalId`) | AcrPush (`8311e382-…`), Search Service Contributor (`7ca78c08-…`), Search Index Data Contributor (`8ebe5a00-…`) | ACR; search service |

Not Azure RBAC, done after deployment (see `docs/runbooks/deploy-azure.md`): PostgreSQL roles for the identities
(`scripts/grant-postgres-roles.sh`), and the Entra **app role** that lets `id-agents` call the MCP API.

## Parameters

| Parameter | Default | Purpose |
|---|---|---|
| `environmentName` | (required) | `dev`, `test`, `prod`…; part of every name |
| `namePrefix` | `pg` | workload prefix |
| `location` / `foundryLocation` | RG location / `location` | region; Foundry may need another region for model availability |
| `tags` | (required) | merged with `workload=panelguard`, `azd-env-name`; applied to every taggable resource |
| `nameOverrides` | `{}` | explicit names per resource for a naming policy (keys listed in `main.bicep`) |
| `enablePrivateNetworking` | `false` | VNet + private endpoints + DNS for every PaaS service |
| `publicNetworkAccess` | `Disabled` | data-plane public access; dev sets `Enabled` |
| `deployFoundry`, `deploySearch`, `deployMl`, `deployPostgres`, `deployEventHubs`, `deployContainerApps` | `true` | toggles |
| `deployApim`, `deployFunctionsMcp` | `false` | toggles |
| `modelDeployments` | `[]` | `{ name, modelName, modelVersion, modelFormat?, skuName, capacity }` per deployment — client decision |
| `chatDeploymentName`, `embeddingDeploymentName` | `''` | which deployments the apps use; empty = apps use the offline stub |
| `searchSkuName` / `searchSemanticTier` / `searchReplicaCount` | `basic` / `free` / 1 | search size |
| `storageSkuName` / `auditImmutabilityDays` | `Standard_LRS` / 0 | data-lake redundancy; audit retention (unlocked policy) |
| `acrSkuName` | `Standard` | forced to `Premium` with private networking |
| `mlComputeVmSize` / `mlComputeVmPriority` / `mlComputeMaxNodes` / `deployMlCompute` | `Standard_NC4as_T4_v3` / `Dedicated` / 1 / true | GPU cluster (min 0 nodes); `deployMlCompute` also creates `cpu-cluster` (`Standard_D4s_v5`, max 2) |
| `mlManagedNetworkIsolation` | `Disabled` | `AllowOnlyApprovedOutbound` in prod |
| `postgresSkuName` / `postgresSkuTier` / `postgresHighAvailability` | `Standard_B1ms` / `Burstable` / `Disabled` | database size |
| `postgresAdminObjectId` / `…PrincipalName` / `…PrincipalType` | `''` / `''` / `Group` | Entra admin of the server |
| `eventHubsSkuName` | `Standard` | |
| `apimSkuName` / `apimPublisherEmail` / `apimPublisherName` | `BasicV2` / `''` / `PanelGuard` | |
| `mcpAuthClientId` | `''` | app registration that protects the MCP function app |
| `enableBuiltInAuth` | `false` (prod param file: `true`) | Container Apps built-in authentication (`authConfigs`, Microsoft Entra ID, unauthenticated → 401, `/healthz` excluded, no client secret, no token store) on every app; sets `PG_AUTH_MODE=easy-auth` |
| `appAuthClientId` | `''` | client ID of the `panelguard-api` app registration (app roles = `Role` enum). Empty = auth off and `PG_AUTH_MODE=none` (every call 401) |
| `appAuthOpenIdIssuer` / `appAuthAllowedAudiences` | tenant v2.0 issuer / `api://<id>`, `<id>` | token issuer and audiences accepted by built-in auth |
| `containerImages` / `placeholderImage` | `{}` / MCR quickstart | real images per service; image used before the first build |
| `consoleMinReplicas` / `apiMinReplicas` | 1 / 0 | cold-start vs idle cost |
| `containerAppsZoneRedundant` | `false` | needs private networking (VNet) |
| `vnetAddressPrefix` + 3 subnet prefixes | `10.60.0.0/16` … | get real ranges from the network team |
| `existingPrivateDnsZoneIds` | `{}` | hub-owned zones, keyed `blob, dfs, file, queue, table, vault, acr, search, cognitive, openai, aiservices, postgres, servicebus, amlapi, amlnotebooks, sites` |
| `monitoringPublicNetworkAccess` / `logRetentionDays` | `Enabled` / 30 | private ingestion needs an AMPLS from the hub |
| `deploymentPrincipalId` / `deploymentPrincipalType` | `''` / `ServicePrincipal` | CI/CD identity data-plane roles |

The `.bicepparam` files read client-specific values from environment variables (`PG_*`, see the files) so the same
files work on a laptop, in `infra.yml` (GitHub environment variables) and in `apps.yml`.

## Toggle guide: deploying a subset in a constrained tenant

| Situation | Set |
|---|---|
| Only the RAG assistant | `deployMl=false`, `deployEventHubs=false`, `deployPostgres=false` (keep Foundry + Search + Container Apps) |
| No model quota yet | keep `deployFoundry=true` with `modelDeployments=[]`, or `deployFoundry=false`; apps run on the stub LLM |
| GPU quota pending | `deployMlCompute=false` (workspace only); train later or use a CPU cluster |
| Container Apps not allowed | `deployContainerApps=false`, `deployFunctionsMcp=true` for the MCP server; host the APIs elsewhere |
| Policy forbids public endpoints | `enablePrivateNetworking=true`, `publicNetworkAccess=Disabled`, hub zones in `existingPrivateDnsZoneIds`, self-hosted runners in the VNet |
| APIM is centrally owned | `deployApim=false`; register the RAG and MCP APIs in the central APIM / API Center |

## Cost-sensitive choices (no prices here: use the Azure pricing calculator for your region and agreement)

Billed while idle: Azure AI Search (per replica/partition hour), PostgreSQL compute (unless stopped), Event Hubs throughput
units, ACR (per day by tier; Premium highest), APIM (per unit), Container Apps replicas with `minReplicas >= 1`, private
endpoints (per hour), Log Analytics ingestion/retention, Foundry provisioned deployments (if you choose that SKU).
Near zero while idle: AML GPU cluster (min 0 nodes), Container Apps with `minReplicas = 0`, Flex Consumption, Standard
(pay-per-token) model deployments. See `docs/runbooks/cost-notes.md`.

## Known tenant-policy collisions and the parameter that resolves each

| Policy (typical Azure Policy / landing-zone rule) | What collides | Parameter / action |
|---|---|---|
| Allowed locations | any resource; Foundry models only in some regions | `location`, `foundryLocation` |
| Required tags (e.g. costCenter, owner) | every resource | `tags` (all modules apply it); add keys in the `.bicepparam` |
| Deny public network access | storage, KV, ACR, search, Foundry, Postgres, Event Hubs, AML, functions | `publicNetworkAccess=Disabled` + `enablePrivateNetworking=true` |
| Private DNS zones only in the hub (deny zone creation in spokes) | `network` module | `existingPrivateDnsZoneIds` with all 16 keys |
| Allowed SKUs | search, Postgres, ACR, APIM, GPU VM size | `searchSkuName`, `postgresSkuName`/`Tier`, `acrSkuName`, `apimSkuName`, `mlComputeVmSize` |
| Naming convention | all names | `namePrefix`, `environmentName`, `nameOverrides` |
| Deny local auth / keys | none expected: local auth is already disabled | — |
| Require diagnostic settings | most resources (only the Container Apps environment has one here) | usually remediated by a DeployIfNotExists policy; no change needed |
| Deny storage accounts with HNS / require HNS | data lake (HNS on), AML and Functions storage (HNS off, required by those services) | ask for an exemption on the two service storage accounts |
| Require customer-managed keys | storage, ACR, search, Foundry, Postgres | not implemented; needs a CMK key in Key Vault and per-service settings (raise as a change) |
| Deny role assignments by non-platform identities | `rbac` module | run the deployment as an identity with constrained RBAC Administrator (`scripts/bootstrap-github-oidc.sh`) |

## Commands

```bash
# compile and lint (no Azure needed)
az bicep build --file infra/main.bicep && az bicep lint --file infra/main.bicep
az bicep build-params --file infra/main.parameters.prod.bicepparam

# what-if / deploy (needs Azure)
infra/scripts/deploy.sh dev rg-panelguard-dev what-if
infra/scripts/deploy.sh dev rg-panelguard-dev deploy

# one command for a dev subscription
azd up
```

# Azure tenant pre-flight checklist (before the first PanelGuard deployment)

Purpose: find every blocker **before** deployment day. Each row says why it matters, how to verify it (exact command or portal
step), who at the client usually owns it, and a box to tick. Most checks are read-only and are also run by
`infra/scripts/preflight.sh <subscription-id> <region> [resource-group]`.

Legend for the owner column: **PLAT** = cloud platform / landing-zone team, **NET** = network team, **SEC** = security /
identity (Entra) team, **GH** = GitHub Enterprise admins, **OT** = OT / plant engineering, **DPO** = data protection /
compliance, **APP** = PanelGuard team.

## 1. Subscription, landing zone, resource groups

| # | Check | Why | How to verify | Owner | Pass |
|---|---|---|---|---|---|
| 1.1 | Target subscription(s) per environment (dev, prod) exist and sit in the right management group | policies and budgets are inherited from the management group | `az account show -s <sub> -o table`; Portal → Management groups | PLAT | ☐ |
| 1.2 | Resource-group strategy agreed: one RG per environment, created by the platform team or by the bootstrap script | `main.bicep` is resource-group scoped; the pipeline identity gets rights on that RG only | `az group show -n rg-panelguard-<env>` | PLAT | ☐ |
| 1.3 | Spoke VNet model agreed (we create the spoke VNet, or the platform team hands us one) | `network` module creates the spoke; peering to the hub is a platform step | Portal → Virtual networks; agree ranges in §6 | NET | ☐ |
| 1.4 | Budget and cost alerts on the RG | idle services cost money (see `cost-notes.md`) | `az consumption budget list -g <rg>` | PLAT | ☐ |

## 2. Regions, models and features

| # | Check | Why | How to verify | Owner | Pass |
|---|---|---|---|---|---|
| 2.1 | Allowed regions list includes the chosen `location` (and `foundryLocation` if different) | "allowed locations" policy denies the deployment otherwise | `az policy assignment list --disable-scope-strict-match --query "[?contains(displayName,'location')]" -o table` | PLAT | ☐ |
| 2.2 | The chosen **chat model + version + deployment type** is offered in `foundryLocation` for this subscription | model availability differs per region and changes over time; nothing is hard-coded in Bicep | `az cognitiveservices model list -l <region> --query "[?model.name=='<model>'].{v:model.version,skus:model.skus[].name}" -o table` | APP + PLAT | ☐ |
| 2.3 | Same for the **embeddings model** | the RAG index dimension depends on it | same command with the embeddings model name | APP | ☐ |
| 2.4 | Deployment type allowed by data-residency rules (Standard = in region, DataZoneStandard = inside the data zone, GlobalStandard = any region) | prompts and document text may be processed outside the region with Global types | decision recorded by DPO; set `PG_CHAT_DEPLOYMENT_TYPE` / `PG_EMBED_DEPLOYMENT_TYPE` | DPO | ☐ |
| 2.5 | Azure AI Search **semantic ranker** available in `location` | `searchSemanticTier` fails otherwise | Microsoft Learn "Azure AI Search regions" table (semantic ranker column); or a dev what-if | APP | ☐ |
| 2.6 | **Flex Consumption** available in `location` (only if `deployFunctionsMcp`) | plan creation fails otherwise | `az functionapp list-flexconsumption-locations -o table` | APP | ☐ |
| 2.7 | Container Apps workload-profile environments, zone redundancy (prod) available in `location` | `containerAppsZoneRedundant` needs zones | `az provider show -n Microsoft.App --query "resourceTypes[?resourceType=='managedEnvironments'].zoneMappings" -o json` | PLAT | ☐ |

## 3. Quotas

| # | Check | Why | How to verify | Owner | Pass |
|---|---|---|---|---|---|
| 3.1 | Foundry / Azure OpenAI **tokens-per-minute quota** for each model and deployment type in `foundryLocation` ≥ planned `capacity` | deployment fails or throttles; classroom needs 18 concurrent users | `az cognitiveservices usage list -l <region> -o table`; Foundry portal → Quotas | PLAT | ☐ |
| 3.2 | **GPU vCPU quota** for the VM family of `mlComputeVmSize` (dedicated or low-priority, matching `mlComputeVmPriority`) ≥ vCPUs per node × `mlComputeMaxNodes` | the AML cluster cannot scale up without it | `az vm list-usage -l <region> -o table`; AML studio → Quotas | PLAT | ☐ |
| 3.3 | Container Apps environment / core quota in the region | environment creation fails | Portal → Subscriptions → Usage + quotas → Container Apps | PLAT | ☐ |
| 3.4 | PostgreSQL Flexible Server vCore quota for the chosen SKU | server creation fails | Portal → Usage + quotas → Azure Database for PostgreSQL | PLAT | ☐ |
| 3.5 | Search services per subscription/tier | creation fails at the limit | Portal → Usage + quotas → Search | PLAT | ☐ |

## 4. Resource providers registered

| # | Check | Why | How to verify | Owner | Pass |
|---|---|---|---|---|---|
| 4.1 | Registered: `Microsoft.App`, `Microsoft.ContainerRegistry`, `Microsoft.CognitiveServices`, `Microsoft.Search`, `Microsoft.MachineLearningServices`, `Microsoft.DBforPostgreSQL`, `Microsoft.EventHub`, `Microsoft.KeyVault`, `Microsoft.Storage`, `Microsoft.OperationalInsights`, `Microsoft.Insights`, `Microsoft.ManagedIdentity`, `Microsoft.Network`, `Microsoft.Web`, `Microsoft.ApiManagement`, `Microsoft.AlertsManagement` | unregistered providers fail the deployment; the pipeline identity (RG-scoped) cannot register them | `az provider show -n <ns> --query registrationState -o tsv` for each (script step 1) | PLAT | ☐ |
| 4.2 | Edge: `Microsoft.Kubernetes`, `Microsoft.KubernetesConfiguration`, `Microsoft.ExtendedLocation`, `Microsoft.IoTOperations`, `Microsoft.DeviceRegistry`, `Microsoft.SecretSyncController` (Arc + IoT Operations) or `Microsoft.Devices` (IoT Edge) | Arc onboarding / IoT Hub creation | same command | PLAT | ☐ |

## 5. Identity and permissions

| # | Check | Why | How to verify | Owner | Pass |
|---|---|---|---|---|---|
| 5.1 | Someone can create **app registrations + federated credentials** (Application Developer / Application Administrator, or "users can register applications" allowed) — or SEC creates them for us | GitHub OIDC needs one app registration per environment | `az ad app create --display-name test-perm` in a sandbox, or ask SEC | SEC | ☐ |
| 5.2 | Someone with **Owner**, **User Access Administrator** or **Role Based Access Control Administrator** on the RG runs the bootstrap | the pipeline identity needs Contributor + *constrained* RBAC Administrator; `rbac.bicep` creates role assignments | `az role assignment list --assignee <you> --scope <rg-id> -o table` | PLAT | ☐ |
| 5.3 | Policy allows role assignments to service principals created by the workload (some tenants restrict this) | `rbac.bicep` assigns roles to 6 managed identities | trial what-if in dev; check for "deny roleAssignments" policies | SEC | ☐ |
| 5.4 | An Entra **group** to be PostgreSQL administrator (object ID + name) | Postgres is Entra-only; without an admin nobody can create the app roles | `az ad group show -g <name> --query id -o tsv` → `PG_POSTGRES_ADMIN_OBJECT_ID` | SEC | ☐ |
| 5.5 | App registrations for the APIs (`panelguard-api` for console, inference, RAG and agents APIs; `panelguard-mcp`) with **app roles** = the `Role` enum values exactly (`operator`, `quality_engineer`, `ml_engineer`, `maintenance_planner`, `auditor`, `admin` for users/groups; `service`, `agent` for applications), Application ID URI `api://<client-id>` (= the audience) | built-in authentication validates the token; authorisation in code reads roles from it; unknown role values are ignored | Entra admin center → App registrations → App roles / Expose an API | SEC | ☐ |
| 5.5a | Named owners who **assign groups to app roles** (identity team assigns, business owners request; quarterly review) | a user without a role gets 403 everywhere | Enterprise applications → panelguard-api → Users and groups | SEC + QE | ☐ |
| 5.5b | **groups claim** (security groups, as group IDs) on access tokens, and the object IDs of the four document groups (`all-employees`, `quality-engineering`, `maintenance`, `supplier-quality`) for `PG_GROUP_MAP`; check users stay below the group overage limit or use "groups assigned to the application" | document security trimming reads the groups claim; an overage token has no groups and shows no restricted documents | App registration → Token configuration | SEC | ☐ |
| 5.5c | Policy allows **Container Apps built-in authentication** (`authConfigs`) and no client secret is required by the security team; client ID of `panelguard-api` in `PG_APP_AUTH_CLIENT_ID` | prod sets `enableBuiltInAuth=true`; without the client ID every call is refused (401) | what-if in dev shows `Microsoft.App/containerApps/authConfigs` | PLAT | ☐ |
| 5.5d | Every container app is reachable **only** through its ingress (no extra TCP ports, no second route) | the apps trust `X-MS-CLIENT-PRINCIPAL` only because the platform sets it ([identity-and-auth.md](identity-and-auth.md)) | `az containerapp show … --query properties.configuration.ingress` | PLAT + SEC | ☐ |
| 5.6 | Conditional Access does not block the GitHub OIDC service principal (workload-identity CA policies) | `azure/login` fails with AADSTS errors | Entra → Conditional Access → policies targeting workload identities | SEC | ☐ |

## 6. Azure Policy collisions (map each to a parameter)

| # | Check | Why | How to verify | Owner | Pass |
|---|---|---|---|---|---|
| 6.1 | **Allowed locations** | deny | §2.1 → `location`, `foundryLocation` | PLAT | ☐ |
| 6.2 | **Required tags** (names and allowed values) | deny or modify | `az policy assignment list … --query "[?contains(displayName,'tag')]"` → add the keys to `tags` in the `.bicepparam` | PLAT | ☐ |
| 6.3 | **Deny public network access** on PaaS | deny | → prod parameters already set `publicNetworkAccess=Disabled`, `enablePrivateNetworking=true` | PLAT | ☐ |
| 6.4 | **Allowed SKUs** (search, Postgres, ACR, APIM, VM sizes) | deny | → `searchSkuName`, `postgresSkuName/Tier`, `acrSkuName`, `apimSkuName`, `mlComputeVmSize` | PLAT | ☐ |
| 6.5 | **Naming convention** | deny | → `namePrefix`, `environmentName`, `nameOverrides` | PLAT | ☐ |
| 6.6 | Private DNS zones only in the hub | deny zone creation | → `existingPrivateDnsZoneIds` (16 keys, see `infra/README.md`) | NET | ☐ |
| 6.7 | Customer-managed keys required | deny | not implemented in this template: raise a change before deployment | SEC | ☐ |
| 6.8 | HNS required / forbidden on storage | deny on 1–2 accounts | data lake uses HNS; AML and Functions storage must not: request exemptions | PLAT | ☐ |

## 7. Networking and DNS

| # | Check | Why | How to verify | Owner | Pass |
|---|---|---|---|---|---|
| 7.1 | VNet address space + subnet ranges (PE /24, Container Apps /23 or ≥ /27, Functions /26) that do not overlap hub / on-prem | `vnetAddressPrefix`, `*SubnetPrefix` parameters | IPAM / network team | NET | ☐ |
| 7.2 | **Private DNS zone ownership**: which `privatelink.*` zones exist in the hub, their resource IDs, and that the hub DNS resolver answers for the spoke | private endpoints resolve only if the zone is linked to the resolver's VNet | `az network private-dns zone list --subscription <hub-sub> -o table` → JSON for `PG_HUB_DNS_ZONE_IDS` | NET | ☐ |
| 7.3 | Spoke ↔ hub peering and routes (UDR to the firewall) created after the VNet exists | apps must reach on-prem / users must reach the console | Portal → VNet → Peerings | NET | ☐ |
| 7.4 | **Egress allow-list** (firewall/proxy) for: PyPI or the internal mirror; GitHub (`github.com`, `*.githubusercontent.com`, Actions endpoints) for runners; your ACR (`<acr>.azurecr.io`, data endpoints); `mcr.microsoft.com` only if base images are not imported; the **model-weight host** used by `timm` pretrained weights (Hugging Face Hub) — or pre-stage the weights | builds, training and pretrained downloads fail silently or hang otherwise | test from a VM in the spoke: `curl -I https://pypi.org/simple/` etc. | NET | ☐ |
| 7.5 | Offline alternative agreed if egress is closed: pre-staged wheels (`pip download -r … -d wheels/` → internal feed or ACR artifact), pretrained weights copied to the `models` container, base images imported to ACR | locked-down tenants | decision recorded | APP + NET | ☐ |
| 7.6 | AML managed VNet outbound rules for the package mirror and the weights host (prod uses `AllowOnlyApprovedOutbound`) | training jobs cannot install packages otherwise | AML studio → Workspace → Networking → Outbound rules | APP | ☐ |
| 7.7 | Azure Monitor Private Link Scope (AMPLS) available from the hub, or public ingestion allowed for Log Analytics / App Insights | prod keeps monitoring ingestion public until AMPLS exists (`PG_MONITORING_PNA`) | ask NET/PLAT | NET | ☐ |

## 8. Container images

| # | Check | Why | How to verify | Owner | Pass |
|---|---|---|---|---|---|
| 8.1 | Base images imported into ACR: `base/python:3.12`, `base/aca-quickstart:latest`, IoT Edge agent/hub if used | no public registry pull at build or deploy time | `infra/scripts/import-base-images.sh <acr>`; `az acr repository list -n <acr>` | PLAT | ☐ |
| 8.2 | The default base image tag exists (`mcr.microsoft.com/azurelinux/base/python:3.12` — **verify**, it was not pulled from the build sandbox) and contains `python3 -m pip` | Dockerfiles assume it | `az acr import` succeeds; `az acr run --cmd "python3 -m pip --version" /dev/null -r <acr>` with the imported image | APP | ☐ |
| 8.3 | Image scanning (Defender for Containers) and allowed-registry policy for Container Apps / Arc | policy may deny images from other registries | `az policy assignment list … 'registr'` | SEC | ☐ |
| 8.4 | With private ACR: an **ACR Tasks agent pool** in the VNet (`PG_ACR_AGENT_POOL`) or self-hosted runners that `docker build` + `docker push` | `az acr build` on the public build service cannot reach a private registry | `az acr agentpool list -r <acr>` | PLAT | ☐ |

## 9. GitHub organisation settings

| # | Check | Why | How to verify | Owner | Pass |
|---|---|---|---|---|---|
| 9.1 | Actions allowed for the repo, and the actions used are on the allow-list: `actions/checkout`, `actions/setup-python`, `actions/upload-artifact`, `azure/login`, `peter-evans/create-pull-request` | org policy blocks unlisted actions | GitHub → Org settings → Actions → General | GH | ☐ |
| 9.2 | OIDC: default subject claim format unchanged (or the federated credentials match a customised one) | subject mismatch = AADSTS700213 | `gh api /repos/<org>/<repo>/actions/oidc/customization/sub` | GH | ☐ |
| 9.3 | Environments `dev`, `prod`, `model-release` exist; `prod` and `model-release` have **required reviewers** and branch rule `main` | approvals for prod deploys and model promotion | Repo → Settings → Environments | GH | ☐ |
| 9.4 | "Allow GitHub Actions to create and approve pull requests" enabled (apps + ml-release open GitOps PRs) | `create-pull-request` fails otherwise | Org/Repo → Actions → General → Workflow permissions | GH | ☐ |
| 9.5 | **Runners that can reach private endpoints** (self-hosted in the VNet, or GitHub-hosted runners with Azure private networking) for data-plane steps: index seeding, Postgres grants, private ACR builds, smoke tests | GitHub-hosted runners reach ARM (control plane) but not private data planes | Org → Actions → Runner groups | GH + NET | ☐ |
| 9.6 | Branch protection on `main`: PR required, status checks `ci` required, CODEOWNERS teams replaced with real teams | change control | Repo → Settings → Rules | GH | ☐ |

## 10. GitHub Copilot policies

| # | Check | Why | How to verify | Owner | Pass |
|---|---|---|---|---|---|
| 10.1 | Copilot plan (Business / Enterprise) and seats for 17 participants + trainer | labs use Copilot Chat | GitHub → Org → Copilot → Access | GH | ☐ |
| 10.2 | Agent mode, prompt files, custom instructions, custom agents allowed in VS Code | Day 3–4 labs use agent mode | Org → Copilot → Policies | GH | ☐ |
| 10.3 | **MCP servers in Copilot** policy (enabled? allow-list / registry?) — PanelGuard runs a local stdio MCP server (`python -m pg_mcp`) | Day 3 MCP lab; fallback is the terminal MCP client (`python -m pg_mcp.client`) | Org → Copilot → Policies → MCP | GH + SEC | ☐ |
| 10.4 | Models enabled for Copilot Chat | prompt files do not pin a model | Org → Copilot → Models | GH | ☐ |
| 10.5 | Content exclusions (paths Copilot must not read) and public-code matching filter setting | policy compliance | Org → Copilot → Content exclusion | SEC | ☐ |
| 10.6 | Copilot cloud agent allowed (optional; uses `copilot-setup-steps.yml`) | optional | Org → Copilot → Policies | GH | ☐ |

## 11. Edge site

| # | Check | Why | How to verify | Owner | Pass |
|---|---|---|---|---|---|
| 11.1 | Edge hardware per station/line (CPU, RAM, disk for spool + models, optional GPU) sized by **benchmark** on the real model | takt-time budget | run `python -m pg_inference.bench` on the candidate box | OT + APP | ☐ |
| 11.2 | OS supported by K3s / AKS Edge Essentials (or IoT Edge 1.5), patched, NTP | Arc + certificate validity | vendor matrix on Microsoft Learn | OT | ☐ |
| 11.3 | Arc onboarding rights (Kubernetes Cluster - Azure Arc Onboarding on the RG) and outbound 443 to Arc endpoints via the site proxy | onboarding fails otherwise | `az connectedk8s connect` in a test cell | PLAT + OT | ☐ |
| 11.4 | OT network segmentation: which zone hosts the edge box (e.g. IEC 62443 zone/conduit), allowed flows camera PC → edge, edge → PLC (OPC UA), edge → cloud (443 via proxy) | NetworkPolicies and firewall rules depend on it | OT network drawing | OT | ☐ |
| 11.5 | PLC protocol and tags (OPC UA server endpoint, security mode, certificates; tags for part present / decision) | Azure IoT Operations OPC UA connector config | PLC vendor docs | OT | ☐ |
| 11.6 | Camera SDK / image hand-off (file share, GigE Vision SDK, MQTT) and image format | inference input path | camera vendor docs | OT | ☐ |

## 12. Data protection and licences

| # | Check | Why | How to verify | Owner | Pass |
|---|---|---|---|---|---|
| 12.1 | Data classification of EL images, inspection records, operator names (review decisions) and documents | tags `dataClassification`, access groups, retention | classification decision recorded | DPO | ☐ |
| 12.2 | Retention per data type (images, audit, logs) → `auditImmutabilityDays`, `logRetentionDays`, lifecycle rules | legal / quality-record requirements | decision recorded | DPO | ☐ |
| 12.3 | DPIA (or equivalent) completed for operator data and LLM processing (including deployment type from §2.4) | GDPR / works-council requirements | DPIA reference | DPO | ☐ |
| 12.4 | **Licence check on every dataset**: ELPV is CC BY-NC-SA 4.0 (non-commercial) and must not be used for a production model or shipped in images; production uses the client's own labelled images | licence breach | data inventory reviewed | DPO + APP | ☐ |
| 12.5 | Licence check on pretrained weights (timm model card licence) and on Python packages | commercial-use terms | model card + `pip-licenses` report | APP | ☐ |

Sign-off: all rows ticked or an accepted workaround recorded → proceed with `deploy-azure.md`.

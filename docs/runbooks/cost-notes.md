# Cost notes

No prices in this document on purpose: prices depend on region, agreement and date. Use the **Azure pricing calculator**
(and the client's EA/MCA price sheet) with the SKUs from `infra/main.parameters.<env>.bicepparam`, and set a **budget alert**
on each resource group (pre-flight 1.4).

## What costs money while idle

| Resource | Idle cost driver | Setting that controls it |
|---|---|---|
| Azure AI Search | every replica × partition hour, from creation | `searchSkuName`, `searchReplicaCount`; `deploySearch=false` when not needed |
| Semantic ranker | `free` plan: none (limited queries); `standard`: per query | `searchSemanticTier` |
| PostgreSQL Flexible Server | compute hours + storage; HA doubles compute | `postgresSkuName/Tier`, `postgresHighAvailability`; `az postgres flexible-server stop` for dev (it restarts automatically after a period) |
| Event Hubs Standard | throughput units per hour | `eventHubsSkuName`, `capacity` in the module |
| Container Registry | per day by tier (Premium highest) + storage | `acrSkuName` (Premium only with private networking) |
| API Management | per unit hour | `deployApim`, `apimSkuName` |
| Container Apps | replicas kept warm (`minReplicas ≥ 1`) | `consoleMinReplicas`, `apiMinReplicas` (dev: 0) |
| Private endpoints | per endpoint hour + data processed | `enablePrivateNetworking` (11 endpoints with the default toggles, 15 with every toggle on) |
| Log Analytics / App Insights | data ingested + retention beyond the included period | `logRetentionDays`; sampling in the OpenTelemetry exporter |
| Foundry model deployments | Standard / DataZone / Global: per token (no idle cost); **Provisioned**: per hour | `modelDeployments[].skuName` |
| Key Vault, managed identities, VNet, NSGs, DNS zones | negligible / per operation | — |

## Scale-to-zero settings in this template

* AML clusters: `minNodeCount: 0`; scale down after 15 min idle (GPU) / 10 min (CPU), matching `ml/compute/*.yml`; dev uses LowPriority GPU VMs.
* Container Apps APIs: `apiMinReplicas = 0` (dev and default). Cold start applies to the first request.
* Functions MCP (optional): Flex Consumption, no always-ready instances configured.
* Model deployments: pay-per-token types by default (no provisioned throughput).

## Classroom cost (optional Azure part)

The bootcamp runs fully offline at zero cloud cost. If the client wants the Azure OpenAI path for 18 users: one Foundry
resource, one chat + one embeddings deployment with enough TPM quota for 18 concurrent users (pre-flight 3.1), no Search /
Postgres / ML needed (`deploySearch=false`, `deployPostgres=false`, `deployMl=false`, `deployEventHubs=false`,
`deployContainerApps=false`). Delete the resource group after the course (`azd down` / `az group delete`).

## Cleanup

`azd down --purge` (dev) or `az group delete -n <rg>`; Key Vault has purge protection, so its name is reserved for the
soft-delete period (90 days). Private DNS zones in the hub and app registrations are not deleted by either command.

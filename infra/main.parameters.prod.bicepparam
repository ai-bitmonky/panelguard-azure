// PROD: private endpoints for every PaaS data plane, public network access disabled, zone-redundant where offered.
// Prerequisites (docs/runbooks/azure-preflight-checklist.md): VNet range from the network team, hub private DNS
// zone IDs (PG_HUB_DNS_ZONE_IDS), runners that can reach the private endpoints, base images imported into ACR.
using './main.bicep'

param environmentName = readEnvironmentVariable('AZURE_ENV_NAME', 'prod')
param namePrefix = readEnvironmentVariable('PG_NAME_PREFIX', 'pg')

param tags = {
  environment: 'prod'
  owner: readEnvironmentVariable('PG_TAG_OWNER', 'platform-team')
  costCenter: readEnvironmentVariable('PG_TAG_COST_CENTER', 'unset')
  dataClassification: readEnvironmentVariable('PG_TAG_DATA_CLASSIFICATION', 'confidential')
}

// Networking: private only
param enablePrivateNetworking = true
param publicNetworkAccess = 'Disabled'
// Log Analytics / App Insights stay reachable for ingestion until the hub provides an Azure Monitor Private Link
// Scope (AMPLS); set PG_MONITORING_PNA=Disabled once it exists.
param monitoringPublicNetworkAccess = readEnvironmentVariable('PG_MONITORING_PNA', 'Enabled')
param vnetAddressPrefix = readEnvironmentVariable('PG_VNET_PREFIX', '10.60.0.0/16')
param privateEndpointSubnetPrefix = readEnvironmentVariable('PG_SUBNET_PE_PREFIX', '10.60.0.0/24')
param containerAppsSubnetPrefix = readEnvironmentVariable('PG_SUBNET_ACA_PREFIX', '10.60.2.0/23')
param functionsSubnetPrefix = readEnvironmentVariable('PG_SUBNET_FUNC_PREFIX', '10.60.4.0/26')
param existingPrivateDnsZoneIds = json(readEnvironmentVariable('PG_HUB_DNS_ZONE_IDS', '{}'))

// Feature toggles
param deployFoundry = bool(readEnvironmentVariable('PG_DEPLOY_FOUNDRY', 'true'))
param deploySearch = bool(readEnvironmentVariable('PG_DEPLOY_SEARCH', 'true'))
param deployMl = bool(readEnvironmentVariable('PG_DEPLOY_ML', 'true'))
param deployPostgres = bool(readEnvironmentVariable('PG_DEPLOY_POSTGRES', 'true'))
param deployEventHubs = bool(readEnvironmentVariable('PG_DEPLOY_EVENTHUBS', 'true'))
param deployApim = bool(readEnvironmentVariable('PG_DEPLOY_APIM', 'false'))
param deployFunctionsMcp = bool(readEnvironmentVariable('PG_DEPLOY_FUNCTIONS_MCP', 'false'))
param deployContainerApps = bool(readEnvironmentVariable('PG_DEPLOY_CONTAINER_APPS', 'true'))

// Data
param storageSkuName = readEnvironmentVariable('PG_STORAGE_SKU', 'Standard_ZRS')
param auditImmutabilityDays = int(readEnvironmentVariable('PG_AUDIT_RETENTION_DAYS', '0'))
param logRetentionDays = int(readEnvironmentVariable('PG_LOG_RETENTION_DAYS', '90'))

// Models (client decision). DataZoneStandard keeps processing inside the data zone (e.g. EU) of the resource.
var chatModel = readEnvironmentVariable('PG_CHAT_MODEL_NAME', '')
var embedModel = readEnvironmentVariable('PG_EMBED_MODEL_NAME', '')
param foundryLocation = readEnvironmentVariable('PG_FOUNDRY_LOCATION', readEnvironmentVariable('AZURE_LOCATION', 'westeurope'))
param modelDeployments = concat(
  empty(chatModel)
    ? []
    : [
        {
          name: 'chat'
          modelName: chatModel
          modelVersion: readEnvironmentVariable('PG_CHAT_MODEL_VERSION', '')
          skuName: readEnvironmentVariable('PG_CHAT_DEPLOYMENT_TYPE', 'DataZoneStandard')
          capacity: int(readEnvironmentVariable('PG_CHAT_CAPACITY', '10'))
        }
      ],
  empty(embedModel)
    ? []
    : [
        {
          name: 'embeddings'
          modelName: embedModel
          modelVersion: readEnvironmentVariable('PG_EMBED_MODEL_VERSION', '')
          skuName: readEnvironmentVariable('PG_EMBED_DEPLOYMENT_TYPE', 'DataZoneStandard')
          capacity: int(readEnvironmentVariable('PG_EMBED_CAPACITY', '10'))
        }
      ]
)
param chatDeploymentName = empty(chatModel) ? '' : 'chat'
param embeddingDeploymentName = empty(embedModel) ? '' : 'embeddings'

// Search: standard tier, 2 replicas (read SLA), semantic ranker billed per query
param searchSkuName = readEnvironmentVariable('PG_SEARCH_SKU', 'standard')
param searchSemanticTier = 'standard'
param searchReplicaCount = 2

// ACR: Premium is forced by enablePrivateNetworking
param acrSkuName = 'Premium'

// Azure ML: managed VNet, approved outbound only (add outbound rules for your package mirror)
param deployMlCompute = true
param mlComputeVmSize = readEnvironmentVariable('PG_ML_VM_SIZE', 'Standard_NC4as_T4_v3')
param mlComputeVmPriority = 'Dedicated'
param mlComputeMaxNodes = int(readEnvironmentVariable('PG_ML_MAX_NODES', '2'))
param mlManagedNetworkIsolation = 'AllowOnlyApprovedOutbound'

// PostgreSQL: General Purpose, zone-redundant HA
param postgresSkuName = readEnvironmentVariable('PG_POSTGRES_SKU', 'Standard_D2ds_v5')
param postgresSkuTier = 'GeneralPurpose'
param postgresHighAvailability = readEnvironmentVariable('PG_POSTGRES_HA', 'ZoneRedundant')
param postgresAdminObjectId = readEnvironmentVariable('PG_POSTGRES_ADMIN_OBJECT_ID', '')
param postgresAdminPrincipalName = readEnvironmentVariable('PG_POSTGRES_ADMIN_NAME', '')
param postgresAdminPrincipalType = readEnvironmentVariable('PG_POSTGRES_ADMIN_TYPE', 'Group')

// APIM (when enabled)
param apimSkuName = readEnvironmentVariable('PG_APIM_SKU', 'StandardV2')
param apimPublisherEmail = readEnvironmentVariable('PG_APIM_PUBLISHER_EMAIL', '')
param mcpAuthClientId = readEnvironmentVariable('PG_MCP_AUTH_CLIENT_ID', '')

// Identity: built-in authentication (Easy Auth, Microsoft Entra ID) in front of every container app; no client secret.
// PG_APP_AUTH_CLIENT_ID = the app registration whose app roles are the Role enum values (docs/runbooks/identity-and-auth.md).
// Without a client id the apps run with PG_AUTH_MODE=none and refuse every caller (fail safe).
param enableBuiltInAuth = bool(readEnvironmentVariable('PG_ENABLE_BUILT_IN_AUTH', 'true'))
param appAuthClientId = readEnvironmentVariable('PG_APP_AUTH_CLIENT_ID', '')
param appAuthOpenIdIssuer = readEnvironmentVariable('PG_APP_AUTH_ISSUER', '')

// Container Apps: real images come from the apps pipeline; the placeholder must be an ACR copy in prod
param containerImages = json(readEnvironmentVariable('PG_CONTAINER_IMAGES', '{}'))
param placeholderImage = readEnvironmentVariable('PG_PLACEHOLDER_IMAGE', 'mcr.microsoft.com/k8se/quickstart:latest')
param consoleMinReplicas = 1
param apiMinReplicas = int(readEnvironmentVariable('PG_API_MIN_REPLICAS', '1'))
param containerAppsZoneRedundant = bool(readEnvironmentVariable('PG_ACA_ZONE_REDUNDANT', 'true'))

// CI/CD identity
param deploymentPrincipalId = readEnvironmentVariable('PG_DEPLOY_PRINCIPAL_ID', '')

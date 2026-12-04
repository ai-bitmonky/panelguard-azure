// PanelGuard Inspection Platform on Azure - resource-group-scoped entry point.
//
// * Native resource declarations only (no public-registry modules), so it builds in a locked-down network.
// * Keyless: managed identities + Entra ID roles everywhere; local/shared-key auth disabled where the service allows.
// * Feature toggles let a constrained tenant deploy a subset (see infra/README.md).
// * Parameters: main.parameters.dev.bicepparam / main.parameters.prod.bicepparam (CLI, pipelines),
//   main.parameters.json (azd).
targetScope = 'resourceGroup'

import { privateDnsZoneNames } from 'modules/zones.bicep'

// ---------------------------------------------------------------------------------------------------------------
// Naming, location, tags
// ---------------------------------------------------------------------------------------------------------------

@description('Environment name, e.g. dev, test, prod. Part of every resource name.')
@minLength(2)
@maxLength(8)
param environmentName string

@description('Short workload prefix. Part of every resource name.')
@minLength(2)
@maxLength(6)
param namePrefix string = 'pg'

@description('Region for all resources (the allowed-locations policy must permit it).')
param location string = resourceGroup().location

@description('Region for the Foundry resource and model deployments. Models are not offered everywhere: may differ from location.')
param foundryLocation string = location

@description('Mandatory tags applied to every resource (the client\'s required-tags policy usually names them, e.g. costCenter, owner, dataClassification).')
param tags object

@description('Optional explicit resource names, to satisfy a naming policy. Keys: logAnalytics, appInsights, keyVault, storage, acr, postgres, eventHubs, containerAppsEnv, search, foundry, foundryProject, mlWorkspace, mlStorage, functionApp, functionPlan, functionStorage, apim, vnet.')
param nameOverrides object = {}

// ---------------------------------------------------------------------------------------------------------------
// Feature toggles
// ---------------------------------------------------------------------------------------------------------------

@description('Create a spoke VNet, private endpoints and private DNS registrations for every PaaS service.')
param enablePrivateNetworking bool = false

@description('Public network access for PaaS data planes. Secure default: Disabled. Set Enabled only for a dev subscription without private networking.')
@allowed([
  'Enabled'
  'Disabled'
])
param publicNetworkAccess string = 'Disabled'

@description('Deploy the Foundry resource, project and model deployments.')
param deployFoundry bool = true

@description('Deploy Azure AI Search.')
param deploySearch bool = true

@description('Deploy the Azure Machine Learning workspace (and GPU cluster when deployMlCompute).')
param deployMl bool = true

@description('Deploy PostgreSQL Flexible Server.')
param deployPostgres bool = true

@description('Deploy Event Hubs.')
param deployEventHubs bool = true

@description('Deploy API Management (AI gateway).')
param deployApim bool = false

@description('Deploy the Flex Consumption function app for the MCP server (alternative to the pg-mcp container app).')
param deployFunctionsMcp bool = false

@description('Deploy the Container Apps environment and apps.')
param deployContainerApps bool = true

// ---------------------------------------------------------------------------------------------------------------
// Service settings
// ---------------------------------------------------------------------------------------------------------------

@description('Log Analytics retention in days.')
@minValue(30)
param logRetentionDays int = 30

@description('Public access for Log Analytics / App Insights ingestion and query (private needs an AMPLS owned by the hub).')
@allowed([
  'Enabled'
  'Disabled'
])
param monitoringPublicNetworkAccess string = 'Enabled'

@description('Data-lake replication SKU.')
param storageSkuName string = 'Standard_LRS'

@description('Days of time-based retention on the audit container (0 = none; a client records-management decision).')
@minValue(0)
param auditImmutabilityDays int = 0

@description('ACR SKU. Forced to Premium when enablePrivateNetworking (private endpoints need Premium).')
@allowed([
  'Basic'
  'Standard'
  'Premium'
])
param acrSkuName string = 'Standard'

@description('Azure AI Search tier.')
param searchSkuName string = 'basic'

@description('Semantic ranker plan: disabled | free | standard.')
param searchSemanticTier string = 'free'

@description('Search replicas.')
@minValue(1)
param searchReplicaCount int = 1

@description('Search index name the RAG API uses.')
param searchIndexName string = 'panelguard-knowledge'

@description('Model deployments on the Foundry resource (client decision; empty = none). See modules/foundry.bicep for the item shape.')
param modelDeployments array = []

@description('Name of the chat deployment the apps use (must be one of modelDeployments[].name, or empty).')
param chatDeploymentName string = ''

@description('Name of the embeddings deployment the apps use (must be one of modelDeployments[].name, or empty).')
param embeddingDeploymentName string = ''

@description('Create the Azure ML GPU and CPU compute clusters (min 0 nodes).')
param deployMlCompute bool = true

@description('Azure ML compute cluster name (must match ml/compute/gpu-cluster.yml).')
param mlComputeName string = 'gpu-cluster'

@description('GPU VM size for the cluster (check GPU family quota in the region).')
param mlComputeVmSize string = 'Standard_NC4as_T4_v3'

@description('Dedicated or LowPriority.')
param mlComputeVmPriority string = 'Dedicated'

@description('Maximum nodes of the cluster.')
@minValue(1)
param mlComputeMaxNodes int = 1

@description('Azure ML managed VNet isolation mode.')
param mlManagedNetworkIsolation string = 'Disabled'

@description('PostgreSQL compute SKU.')
param postgresSkuName string = 'Standard_B1ms'

@description('PostgreSQL compute tier.')
param postgresSkuTier string = 'Burstable'

@description('PostgreSQL high availability: Disabled | ZoneRedundant | SameZone.')
param postgresHighAvailability string = 'Disabled'

@description('Object ID of the Entra group/user/app that becomes PostgreSQL administrator ("" = set later).')
param postgresAdminObjectId string = ''

@description('Display name of that principal.')
param postgresAdminPrincipalName string = ''

@description('Group | User | ServicePrincipal.')
param postgresAdminPrincipalType string = 'Group'

@description('Event Hubs SKU.')
param eventHubsSkuName string = 'Standard'

@description('APIM SKU.')
param apimSkuName string = 'BasicV2'

@description('APIM publisher e-mail (required when deployApim).')
param apimPublisherEmail string = ''

@description('APIM publisher organisation name.')
param apimPublisherName string = 'PanelGuard'

@description('Client ID of the Entra app registration that protects the MCP API (built-in auth on the function app). "" = auth off (dev only).')
param mcpAuthClientId string = ''

@description('Built-in authentication (Easy Auth, Microsoft Entra ID) on the Container Apps. Needs appAuthClientId; without it auth stays off and the apps refuse every caller (PG_AUTH_MODE=none).')
param enableBuiltInAuth bool = false

@description('Application (client) ID of the Entra app registration for the PanelGuard APIs (app roles = Role enum values, groups claim on). No client secret is used.')
param appAuthClientId string = ''

@description('Token issuer. Empty = the v2.0 issuer of this deployment\'s tenant.')
param appAuthOpenIdIssuer string = ''

@description('Accepted token audiences. Empty = [ "api://<appAuthClientId>", "<appAuthClientId>" ].')
param appAuthAllowedAudiences array = []

@description('service key -> image in ACR, e.g. { console: "<acr>.azurecr.io/panelguard/console:1.0.0" }. Missing = placeholderImage.')
param containerImages object = {}

@description('Image run before the first real deployment. In a locked-down tenant import it into ACR first and point this at the ACR copy.')
param placeholderImage string = 'mcr.microsoft.com/k8se/quickstart:latest'

@description('Minimum replicas of the operator console (1 = no cold start on the shop floor).')
@minValue(0)
param consoleMinReplicas int = 1

@description('Minimum replicas of the API apps (0 = scale to zero when idle).')
@minValue(0)
param apiMinReplicas int = 0

@description('Zone-redundant Container Apps environment (needs private networking and a region with zones).')
param containerAppsZoneRedundant bool = false

@description('VNet address space (from the network team; must not overlap the hub).')
param vnetAddressPrefix string = '10.60.0.0/16'

@description('Private-endpoint subnet prefix.')
param privateEndpointSubnetPrefix string = '10.60.0.0/24'

@description('Container Apps subnet prefix (/27 minimum).')
param containerAppsSubnetPrefix string = '10.60.2.0/23'

@description('Functions VNet-integration subnet prefix.')
param functionsSubnetPrefix string = '10.60.4.0/26'

@description('Hub-owned private DNS zone IDs, keyed like modules/zones.bicep (blob, dfs, file, queue, table, vault, acr, search, cognitive, openai, aiservices, postgres, servicebus, amlapi, amlnotebooks, sites).')
param existingPrivateDnsZoneIds object = {}

@description('Principal ID of the CI/CD (GitHub OIDC) identity. "" = skip its data-plane roles (AcrPush, Search index management).')
param deploymentPrincipalId string = ''

@description('Principal type of the CI/CD identity.')
param deploymentPrincipalType string = 'ServicePrincipal'

// ---------------------------------------------------------------------------------------------------------------
// Names
// ---------------------------------------------------------------------------------------------------------------

var baseName = toLower('${namePrefix}-${environmentName}')
var compactName = replace(baseName, '-', '')
var suffix = take(uniqueString(subscription().id, resourceGroup().id, baseName), 5)
var allTags = union(tags, {
  workload: 'panelguard'
  'azd-env-name': environmentName
})

var names = {
  logAnalytics: nameOverrides.?logAnalytics ?? 'log-${baseName}'
  appInsights: nameOverrides.?appInsights ?? 'appi-${baseName}'
  keyVault: nameOverrides.?keyVault ?? take('kv-${baseName}-${suffix}', 24)
  storage: nameOverrides.?storage ?? take('st${compactName}${suffix}', 24)
  acr: nameOverrides.?acr ?? take('cr${compactName}${suffix}', 50)
  postgres: nameOverrides.?postgres ?? 'psql-${baseName}-${suffix}'
  eventHubs: nameOverrides.?eventHubs ?? 'evhns-${baseName}-${suffix}'
  containerAppsEnv: nameOverrides.?containerAppsEnv ?? 'cae-${baseName}'
  search: nameOverrides.?search ?? 'srch-${baseName}-${suffix}'
  foundry: nameOverrides.?foundry ?? 'aif-${baseName}-${suffix}'
  foundryProject: nameOverrides.?foundryProject ?? 'proj-panelguard'
  mlWorkspace: nameOverrides.?mlWorkspace ?? 'mlw-${baseName}'
  mlStorage: nameOverrides.?mlStorage ?? take('stml${compactName}${suffix}', 24)
  functionApp: nameOverrides.?functionApp ?? 'func-mcp-${baseName}-${suffix}'
  functionPlan: nameOverrides.?functionPlan ?? 'asp-mcp-${baseName}'
  functionStorage: nameOverrides.?functionStorage ?? take('stfn${compactName}${suffix}', 24)
  apim: nameOverrides.?apim ?? 'apim-${baseName}-${suffix}'
  vnet: nameOverrides.?vnet ?? 'vnet-${baseName}'
}

var acrSku = enablePrivateNetworking ? 'Premium' : acrSkuName

// ---------------------------------------------------------------------------------------------------------------
// Core (always deployed)
// ---------------------------------------------------------------------------------------------------------------

module monitoring 'modules/monitoring.bicep' = {
  name: 'monitoring'
  params: {
    location: location
    tags: allTags
    logAnalyticsName: names.logAnalytics
    appInsightsName: names.appInsights
    retentionInDays: logRetentionDays
    monitoringPublicNetworkAccess: monitoringPublicNetworkAccess
  }
}

module identity 'modules/identity.bicep' = {
  name: 'identity'
  params: {
    location: location
    tags: allTags
    baseName: baseName
  }
}

var ids = toObject(identity.outputs.list, x => x.key)
var principalIds = toObject(identity.outputs.list, x => x.key, x => x.principalId)

module keyVault 'modules/keyvault.bicep' = {
  name: 'keyvault'
  params: {
    location: location
    tags: allTags
    name: names.keyVault
    publicNetworkAccess: publicNetworkAccess
  }
}

module storage 'modules/storage.bicep' = {
  name: 'storage'
  params: {
    location: location
    tags: allTags
    name: names.storage
    skuName: storageSkuName
    publicNetworkAccess: publicNetworkAccess
    auditImmutabilityDays: auditImmutabilityDays
  }
}

module acr 'modules/acr.bicep' = {
  name: 'acr'
  params: {
    location: location
    tags: allTags
    name: names.acr
    skuName: acrSku
    publicNetworkAccess: publicNetworkAccess
  }
}

// ---------------------------------------------------------------------------------------------------------------
// Optional services
// ---------------------------------------------------------------------------------------------------------------

module network 'modules/network.bicep' = if (enablePrivateNetworking) {
  name: 'network'
  params: {
    location: location
    tags: allTags
    vnetName: names.vnet
    vnetAddressPrefix: vnetAddressPrefix
    privateEndpointSubnetPrefix: privateEndpointSubnetPrefix
    containerAppsSubnetPrefix: containerAppsSubnetPrefix
    functionsSubnetPrefix: functionsSubnetPrefix
    existingPrivateDnsZoneIds: existingPrivateDnsZoneIds
  }
}

module postgres 'modules/postgres.bicep' = if (deployPostgres) {
  name: 'postgres'
  params: {
    location: location
    tags: allTags
    name: names.postgres
    skuName: postgresSkuName
    skuTier: postgresSkuTier
    highAvailability: postgresHighAvailability
    publicNetworkAccess: publicNetworkAccess
    adminObjectId: postgresAdminObjectId
    adminPrincipalName: postgresAdminPrincipalName
    adminPrincipalType: postgresAdminPrincipalType
  }
}

module eventHubs 'modules/eventhubs.bicep' = if (deployEventHubs) {
  name: 'eventhubs'
  params: {
    location: location
    tags: allTags
    name: names.eventHubs
    skuName: eventHubsSkuName
    publicNetworkAccess: publicNetworkAccess
  }
}

module search 'modules/search.bicep' = if (deploySearch) {
  name: 'search'
  params: {
    location: location
    tags: allTags
    name: names.search
    skuName: searchSkuName
    semanticSearch: searchSemanticTier
    replicaCount: searchReplicaCount
    publicNetworkAccess: publicNetworkAccess
  }
}

module foundry 'modules/foundry.bicep' = if (deployFoundry) {
  name: 'foundry'
  params: {
    location: foundryLocation
    tags: allTags
    name: names.foundry
    projectName: names.foundryProject
    publicNetworkAccess: publicNetworkAccess
    modelDeployments: modelDeployments
  }
}

module ml 'modules/ml.bicep' = if (deployMl) {
  name: 'ml'
  params: {
    location: location
    tags: allTags
    name: names.mlWorkspace
    storageName: names.mlStorage
    keyVaultId: keyVault.outputs.id
    appInsightsId: monitoring.outputs.appInsightsId
    containerRegistryId: acr.outputs.id
    publicNetworkAccess: publicNetworkAccess
    managedNetworkIsolation: mlManagedNetworkIsolation
    deployComputeCluster: deployMlCompute
    computeName: mlComputeName
    computeVmSize: mlComputeVmSize
    computeVmPriority: mlComputeVmPriority
    computeMaxNodes: mlComputeMaxNodes
    computeIdentityId: ids.ml.id
    deployCpuCluster: deployMlCompute
  }
}

var useAzureLlm = deployFoundry && !empty(chatDeploymentName)

var builtInAuthOn = enableBuiltInAuth && !empty(appAuthClientId)
var appAuthIssuer = empty(appAuthOpenIdIssuer)
  ? '${environment().authentication.loginEndpoint}${tenant().tenantId}/v2.0'
  : appAuthOpenIdIssuer
var appAuthAudiences = empty(appAuthAllowedAudiences)
  ? (empty(appAuthClientId) ? [] : ['api://${appAuthClientId}', appAuthClientId])
  : appAuthAllowedAudiences

var commonEnv = [
  // Never 'dev' in Azure: PG_ENV=dev switches on dev-only shortcuts such as the X-PG-Principal header.
  { name: 'PG_ENV', value: environmentName == 'dev' ? 'azure-dev' : environmentName }
  // easy-auth only when the platform really validates tokens in front of the app; otherwise refuse every caller.
  { name: 'PG_AUTH_MODE', value: builtInAuthOn ? 'easy-auth' : 'none' }
  { name: 'PG_LLM', value: useAzureLlm ? 'azure' : 'stub' }
  { name: 'AZURE_OPENAI_ENDPOINT', value: deployFoundry ? foundry!.outputs.openAiEndpoint : '' }
  { name: 'AZURE_OPENAI_CHAT_DEPLOYMENT', value: chatDeploymentName }
  { name: 'AZURE_OPENAI_EMBED_DEPLOYMENT', value: embeddingDeploymentName }
  { name: 'AZURE_AI_PROJECT_ENDPOINT', value: deployFoundry ? foundry!.outputs.projectEndpoint : '' }
  { name: 'AZURE_SEARCH_ENDPOINT', value: deploySearch ? search!.outputs.endpoint : '' }
  { name: 'AZURE_SEARCH_INDEX', value: searchIndexName }
  { name: 'AZURE_STORAGE_ACCOUNT', value: storage.outputs.name }
  { name: 'AZURE_EVENTHUBS_NAMESPACE', value: deployEventHubs ? eventHubs!.outputs.fqdn : '' }
  { name: 'PG_POSTGRES_HOST', value: deployPostgres ? postgres!.outputs.fqdn : '' }
  { name: 'PG_MCP_URL', value: 'http://pg-mcp/mcp' }
]

var appDefinitions = [
  {
    name: 'pg-console'
    service: 'console'
    identityKey: 'console'
    port: 8000
    probe: 'tcp' // pg_console has no /healthz yet (2026-12-02); switch to http when it does
    external: true
    minReplicas: consoleMinReplicas
    maxReplicas: 3
    cpu: '0.5'
    memory: '1Gi'
  }
  {
    name: 'pg-rag-api'
    service: 'rag'
    identityKey: 'rag'
    port: 8000
    probe: 'http'
    external: true
    minReplicas: apiMinReplicas
    maxReplicas: 5
    cpu: '1.0'
    memory: '2Gi'
  }
  {
    name: 'pg-agents-api'
    service: 'agents'
    identityKey: 'agents'
    port: 8000
    probe: 'http'
    external: false
    minReplicas: apiMinReplicas
    maxReplicas: 3
    cpu: '0.5'
    memory: '1Gi'
  }
  {
    name: 'pg-mcp'
    service: 'mcp'
    identityKey: 'mcp'
    port: 8000
    probe: 'tcp'
    external: false
    minReplicas: apiMinReplicas
    maxReplicas: 3
    cpu: '0.5'
    memory: '1Gi'
  }
]

module containerApps 'modules/containerapps.bicep' = if (deployContainerApps) {
  name: 'containerapps'
  params: {
    location: location
    tags: allTags
    environmentName: names.containerAppsEnv
    logAnalyticsId: monitoring.outputs.logAnalyticsId
    appInsightsName: names.appInsights
    infrastructureSubnetId: enablePrivateNetworking ? network!.outputs.containerAppsSubnetId : ''
    vnetId: enablePrivateNetworking ? resourceId('Microsoft.Network/virtualNetworks', names.vnet) : ''
    internalOnly: enablePrivateNetworking
    zoneRedundant: enablePrivateNetworking && containerAppsZoneRedundant
    acrLoginServer: acr.outputs.loginServer
    apps: appDefinitions
    identities: ids
    images: containerImages
    placeholderImage: placeholderImage
    commonEnv: commonEnv
    enableBuiltInAuth: builtInAuthOn
    authClientId: appAuthClientId
    authOpenIdIssuer: appAuthIssuer
    authAllowedAudiences: appAuthAudiences
  }
  dependsOn: [
    rbac // AcrPull must exist before the first revision pulls from ACR
  ]
}

module functionsMcp 'modules/functions-mcp.bicep' = if (deployFunctionsMcp) {
  name: 'functions-mcp'
  params: {
    location: location
    tags: allTags
    name: names.functionApp
    planName: names.functionPlan
    storageName: names.functionStorage
    identityId: resourceId('Microsoft.ManagedIdentity/userAssignedIdentities', 'id-mcp-${baseName}')
    identityClientId: ids.mcp.clientId
    identityPrincipalId: ids.mcp.principalId
    appInsightsName: names.appInsights
    publicNetworkAccess: publicNetworkAccess
    vnetSubnetId: enablePrivateNetworking ? network!.outputs.functionsSubnetId : ''
    mcpAuthClientId: mcpAuthClientId
    extraAppSettings: commonEnv
  }
  dependsOn: [
    monitoring
  ]
}

var ragUpstream = deployContainerApps ? 'https://pg-rag-api.${containerApps!.outputs.defaultDomain}' : ''
var mcpUpstream = deployFunctionsMcp ? 'https://${functionsMcp!.outputs.hostName}' : ''

module apim 'modules/apim.bicep' = if (deployApim) {
  name: 'apim'
  params: {
    location: location
    tags: allTags
    name: names.apim
    skuName: apimSkuName
    publisherEmail: apimPublisherEmail
    publisherName: apimPublisherName
    backends: concat(
      empty(ragUpstream) ? [] : [{ name: 'pg-rag-api', url: ragUpstream }],
      empty(mcpUpstream) ? [] : [{ name: 'pg-mcp', url: mcpUpstream }]
    )
  }
}

module rbac 'modules/rbac.bicep' = {
  name: 'rbac'
  params: {
    principals: principalIds
    storageName: names.storage
    acrName: names.acr
    appInsightsName: names.appInsights
    searchName: deploySearch ? names.search : ''
    searchPrincipalId: deploySearch ? search!.outputs.principalId : ''
    foundryName: deployFoundry ? names.foundry : ''
    eventHubsNamespaceName: deployEventHubs ? names.eventHubs : ''
    mlWorkspaceName: deployMl ? names.mlWorkspace : ''
    deploymentPrincipalId: deploymentPrincipalId
    deploymentPrincipalType: deploymentPrincipalType
  }
  dependsOn: [
    monitoring
    storage
    acr
    foundry
    eventHubs
    ml
  ]
}

// ---------------------------------------------------------------------------------------------------------------
// Private endpoints (only with enablePrivateNetworking). IDs are computed, not read, so the list is known at
// the start of the deployment; dependsOn guarantees the targets and zones exist first.
// ---------------------------------------------------------------------------------------------------------------

var zoneId = toObject(
  objectKeys(privateDnsZoneNames),
  k => k,
  k => existingPrivateDnsZoneIds[?k] ?? resourceId('Microsoft.Network/privateDnsZones', privateDnsZoneNames[k])
)
var peSubnetId = resourceId('Microsoft.Network/virtualNetworks/subnets', names.vnet, 'snet-private-endpoints')
var storageId = resourceId('Microsoft.Storage/storageAccounts', names.storage)
var mlStorageId = resourceId('Microsoft.Storage/storageAccounts', names.mlStorage)
var funcStorageId = resourceId('Microsoft.Storage/storageAccounts', names.functionStorage)

var privateEndpointDefs = concat(
  [
    { key: 'st-blob', target: storageId, group: 'blob', zones: [zoneId.blob] }
    { key: 'st-dfs', target: storageId, group: 'dfs', zones: [zoneId.dfs] }
    { key: 'kv', target: resourceId('Microsoft.KeyVault/vaults', names.keyVault), group: 'vault', zones: [zoneId.vault] }
    { key: 'acr', target: resourceId('Microsoft.ContainerRegistry/registries', names.acr), group: 'registry', zones: [zoneId.acr] }
  ],
  deploySearch
    ? [{ key: 'srch', target: resourceId('Microsoft.Search/searchServices', names.search), group: 'searchService', zones: [zoneId.search] }]
    : [],
  deployFoundry
    ? [
        {
          key: 'aif'
          target: resourceId('Microsoft.CognitiveServices/accounts', names.foundry)
          group: 'account'
          zones: [zoneId.cognitive, zoneId.openai, zoneId.aiservices]
        }
      ]
    : [],
  deployPostgres
    ? [{ key: 'psql', target: resourceId('Microsoft.DBforPostgreSQL/flexibleServers', names.postgres), group: 'postgresqlServer', zones: [zoneId.postgres] }]
    : [],
  deployEventHubs
    ? [{ key: 'evhns', target: resourceId('Microsoft.EventHub/namespaces', names.eventHubs), group: 'namespace', zones: [zoneId.servicebus] }]
    : [],
  deployMl
    ? [
        {
          key: 'mlw'
          target: resourceId('Microsoft.MachineLearningServices/workspaces', names.mlWorkspace)
          group: 'amlworkspace'
          zones: [zoneId.amlapi, zoneId.amlnotebooks]
        }
        { key: 'stml-blob', target: mlStorageId, group: 'blob', zones: [zoneId.blob] }
        { key: 'stml-file', target: mlStorageId, group: 'file', zones: [zoneId.file] }
      ]
    : [],
  deployFunctionsMcp
    ? [
        { key: 'func', target: resourceId('Microsoft.Web/sites', names.functionApp), group: 'sites', zones: [zoneId.sites] }
        { key: 'stfn-blob', target: funcStorageId, group: 'blob', zones: [zoneId.blob] }
        { key: 'stfn-queue', target: funcStorageId, group: 'queue', zones: [zoneId.queue] }
        { key: 'stfn-table', target: funcStorageId, group: 'table', zones: [zoneId.table] }
      ]
    : []
)

module privateEndpoints 'modules/private-endpoint.bicep' = [
  for pe in privateEndpointDefs: if (enablePrivateNetworking) {
    name: 'pe-${pe.key}'
    params: {
      location: location
      tags: allTags
      name: 'pe-${pe.key}-${baseName}'
      subnetId: peSubnetId
      targetResourceId: pe.target
      groupId: pe.group
      privateDnsZoneIds: pe.zones
    }
    dependsOn: [
      network
      storage
      keyVault
      acr
      search
      foundry
      postgres
      eventHubs
      ml
      functionsMcp
    ]
  }
]

// ---------------------------------------------------------------------------------------------------------------
// Outputs: names and endpoints only (no keys, no connection strings). azd writes them to .azure/<env>/.env.
// ---------------------------------------------------------------------------------------------------------------

output AZURE_LOCATION string = location
output AZURE_TENANT_ID string = tenant().tenantId
output AZURE_RESOURCE_GROUP string = resourceGroup().name
output AZURE_CONTAINER_REGISTRY_ENDPOINT string = acr.outputs.loginServer
output AZURE_CONTAINER_REGISTRY_NAME string = acr.outputs.name
output AZURE_KEY_VAULT_NAME string = keyVault.outputs.name
output AZURE_STORAGE_ACCOUNT string = storage.outputs.name
output AZURE_STORAGE_DFS_ENDPOINT string = storage.outputs.dfsEndpoint
output AZURE_LOG_ANALYTICS_NAME string = monitoring.outputs.logAnalyticsName
output APPLICATIONINSIGHTS_NAME string = monitoring.outputs.appInsightsName
output AZURE_CONTAINER_APPS_ENVIRONMENT_NAME string = deployContainerApps ? containerApps!.outputs.environmentName : ''
output AZURE_CONTAINER_APPS_DEFAULT_DOMAIN string = deployContainerApps ? containerApps!.outputs.defaultDomain : ''
output AZURE_OPENAI_ENDPOINT string = deployFoundry ? foundry!.outputs.openAiEndpoint : ''
output AZURE_AI_PROJECT_ENDPOINT string = deployFoundry ? foundry!.outputs.projectEndpoint : ''
output AZURE_AI_FOUNDRY_NAME string = deployFoundry ? foundry!.outputs.name : ''
output AZURE_OPENAI_CHAT_DEPLOYMENT string = chatDeploymentName
output AZURE_OPENAI_EMBED_DEPLOYMENT string = embeddingDeploymentName
output AZURE_SEARCH_ENDPOINT string = deploySearch ? search!.outputs.endpoint : ''
output AZURE_SEARCH_NAME string = deploySearch ? search!.outputs.name : ''
output AZURE_SEARCH_INDEX string = searchIndexName
output AZURE_ML_WORKSPACE_NAME string = deployMl ? ml!.outputs.name : ''
output AZURE_ML_COMPUTE_NAME string = deployMl ? ml!.outputs.computeName : ''
output AZURE_ML_CPU_COMPUTE_NAME string = deployMl ? ml!.outputs.cpuComputeName : ''
output PG_POSTGRES_HOST string = deployPostgres ? postgres!.outputs.fqdn : ''
output PG_POSTGRES_SERVER_NAME string = deployPostgres ? postgres!.outputs.name : ''
output AZURE_EVENTHUBS_NAMESPACE string = deployEventHubs ? eventHubs!.outputs.fqdn : ''
output AZURE_EVENTHUB_NAME string = deployEventHubs ? eventHubs!.outputs.hubName : ''
output MCP_FUNCTION_APP_NAME string = deployFunctionsMcp ? functionsMcp!.outputs.name : ''
output MCP_FUNCTION_HOST string = deployFunctionsMcp ? functionsMcp!.outputs.hostName : ''
output PG_AUTH_MODE string = builtInAuthOn ? 'easy-auth' : 'none'
output APIM_GATEWAY_URL string = deployApim ? apim!.outputs.gatewayUrl : ''
output AZURE_VNET_NAME string = enablePrivateNetworking ? network!.outputs.vnetName : ''
@description('workload key -> client ID of its user-assigned managed identity (not a secret).')
output MANAGED_IDENTITY_CLIENT_IDS object = toObject(identity.outputs.list, x => x.key, x => x.clientId)
@description('workload key -> principal (object) ID, needed for PostgreSQL role creation and app-role assignments.')
output MANAGED_IDENTITY_PRINCIPAL_IDS object = principalIds
output SERVICE_APPS array = deployContainerApps ? containerApps!.outputs.appFqdns : []

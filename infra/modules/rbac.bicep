// Least-privilege role assignments for the workload identities (built-in roles only).
// Role definition GUIDs verified against Microsoft Learn "Azure built-in roles" on 2026-12-02.
// Data-plane access that is NOT an Azure RBAC role is done after deployment (deploy-azure.md):
//   * PostgreSQL database roles for the identities (SQL: pgaadauth_create_principal)
//   * the Entra app role that lets id-agents call the MCP API (app registration, not ARM)

@description('Workload key -> principal (object) ID of its user-assigned identity.')
param principals object

@description('Data-lake storage account name.')
param storageName string

@description('Search service name ("" = not deployed).')
param searchName string = ''

@description('Search service system-assigned identity principal ID (for integrated vectorization). Used only when both searchName and foundryName are set.')
param searchPrincipalId string = ''

@description('Foundry resource name ("" = not deployed).')
param foundryName string = ''

@description('Container registry name.')
param acrName string

@description('Event Hubs namespace name ("" = not deployed).')
param eventHubsNamespaceName string = ''

@description('Application Insights component name.')
param appInsightsName string

@description('Azure ML workspace name ("" = not deployed).')
param mlWorkspaceName string = ''

@description('Principal ID of the CI/CD deployment identity (GitHub OIDC app). "" = skip. Gets AcrPush and Search index-management roles so the pipeline can push images and seed the index.')
param deploymentPrincipalId string = ''

@description('Principal type of the deployment identity.')
@allowed([
  'ServicePrincipal'
  'User'
  'Group'
])
param deploymentPrincipalType string = 'ServicePrincipal'

var role = {
  storageBlobDataContributor: 'ba92f5b4-2d11-453d-a403-e96b0029c9fe'
  storageBlobDataReader: '2a2b9908-6ea1-4ae2-8e65-a410df84e7d1'
  searchIndexDataReader: '1407120a-92aa-4202-b7e9-c0e197c71c8f'
  searchIndexDataContributor: '8ebe5a00-799e-43f5-93ac-243d3dce84a7'
  searchServiceContributor: '7ca78c08-252a-4471-8644-bb5ff32d4ba0'
  cognitiveServicesOpenAIUser: '5e0bd9bd-7b93-4f28-af87-19fc36ad61bd'
  foundryUser: '53ca6127-db72-4b80-b1b0-d745d6d5456d' // formerly "Azure AI User"
  acrPull: '7f951dda-4ed3-4680-a7ca-43fe172d538d'
  acrPush: '8311e382-0749-4cb8-b61a-304f252e45ec'
  eventHubsDataSender: '2b629674-e913-4c01-ae53-ef4638d8f975'
  eventHubsDataReceiver: 'a638d3c7-ab3a-418d-83e6-5f17a39d4fde'
  monitoringMetricsPublisher: '3913510d-42f4-4e42-8a64-420c390055eb'
  azureMLDataScientist: 'f6c7c914-8db3-469d-8ca1-694a8f32e121'
}

var containerNames = [
  'raw-images'
  'curated'
  'datasets'
  'models'
  'audit'
]

// Container-scoped storage access: each identity sees only the containers it needs.
var storageAssignments = [
  { container: 'raw-images', who: 'inference', roleId: role.storageBlobDataContributor }
  { container: 'audit', who: 'inference', roleId: role.storageBlobDataContributor }
  { container: 'models', who: 'inference', roleId: role.storageBlobDataReader }
  { container: 'raw-images', who: 'console', roleId: role.storageBlobDataReader }
  { container: 'audit', who: 'console', roleId: role.storageBlobDataContributor }
  { container: 'curated', who: 'rag', roleId: role.storageBlobDataReader }
  { container: 'datasets', who: 'ml', roleId: role.storageBlobDataContributor }
  { container: 'models', who: 'ml', roleId: role.storageBlobDataContributor }
]

var acrPullers = [
  'inference'
  'rag'
  'agents'
  'mcp'
  'console'
  'ml'
]

var telemetryWriters = [
  'inference'
  'rag'
  'agents'
  'mcp'
  'console'
  'ml'
]

var foundryAssignments = [
  { who: 'rag', roleId: role.cognitiveServicesOpenAIUser }
  { who: 'agents', roleId: role.cognitiveServicesOpenAIUser }
  { who: 'agents', roleId: role.foundryUser }
]

var eventHubAssignments = [
  { who: 'inference', roleId: role.eventHubsDataSender }
  { who: 'agents', roleId: role.eventHubsDataReceiver }
]

resource sa 'Microsoft.Storage/storageAccounts@2025-06-01' existing = {
  name: storageName
}

resource blob 'Microsoft.Storage/storageAccounts/blobServices@2025-06-01' existing = {
  parent: sa
  name: 'default'
}

resource containerRefs 'Microsoft.Storage/storageAccounts/blobServices/containers@2025-06-01' existing = [
  for c in containerNames: {
    parent: blob
    name: c
  }
]

resource storageRoles 'Microsoft.Authorization/roleAssignments@2022-04-01' = [
  for a in storageAssignments: {
    name: guid(sa.id, a.container, a.who, a.roleId)
    scope: containerRefs[indexOf(containerNames, a.container)]
    properties: {
      principalId: principals[a.who]
      principalType: 'ServicePrincipal'
      roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', a.roleId)
    }
  }
]

resource acr 'Microsoft.ContainerRegistry/registries@2025-04-01' existing = {
  name: acrName
}

resource acrPullRoles 'Microsoft.Authorization/roleAssignments@2022-04-01' = [
  for who in acrPullers: {
    name: guid(acr.id, who, role.acrPull)
    scope: acr
    properties: {
      principalId: principals[who]
      principalType: 'ServicePrincipal'
      roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', role.acrPull)
    }
  }
]

resource acrPushDeployer 'Microsoft.Authorization/roleAssignments@2022-04-01' = if (!empty(deploymentPrincipalId)) {
  name: guid(acr.id, deploymentPrincipalId, role.acrPush)
  scope: acr
  properties: {
    principalId: deploymentPrincipalId
    principalType: deploymentPrincipalType
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', role.acrPush)
  }
}

resource appInsights 'Microsoft.Insights/components@2020-02-02' existing = {
  name: appInsightsName
}

resource telemetryRoles 'Microsoft.Authorization/roleAssignments@2022-04-01' = [
  for who in telemetryWriters: {
    name: guid(appInsights.id, who, role.monitoringMetricsPublisher)
    scope: appInsights
    properties: {
      principalId: principals[who]
      principalType: 'ServicePrincipal'
      roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', role.monitoringMetricsPublisher)
    }
  }
]

resource search 'Microsoft.Search/searchServices@2025-05-01' existing = if (!empty(searchName)) {
  name: empty(searchName) ? 'none' : searchName
}

resource searchReader 'Microsoft.Authorization/roleAssignments@2022-04-01' = if (!empty(searchName)) {
  name: guid(search.id, 'rag', role.searchIndexDataReader)
  scope: search
  properties: {
    principalId: principals.rag
    principalType: 'ServicePrincipal'
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', role.searchIndexDataReader)
  }
}

resource searchDeployerRoles 'Microsoft.Authorization/roleAssignments@2022-04-01' = [
  for roleId in [
    role.searchServiceContributor
    role.searchIndexDataContributor
  ]: if (!empty(searchName) && !empty(deploymentPrincipalId)) {
    name: guid(search.id, deploymentPrincipalId, roleId)
    scope: search
    properties: {
      principalId: deploymentPrincipalId
      principalType: deploymentPrincipalType
      roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', roleId)
    }
  }
]

resource foundry 'Microsoft.CognitiveServices/accounts@2025-12-01' existing = if (!empty(foundryName)) {
  name: empty(foundryName) ? 'none' : foundryName
}

resource foundryRoles 'Microsoft.Authorization/roleAssignments@2022-04-01' = [
  for a in foundryAssignments: if (!empty(foundryName)) {
    name: guid(foundry.id, a.who, a.roleId)
    scope: foundry
    properties: {
      principalId: principals[a.who]
      principalType: 'ServicePrincipal'
      roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', a.roleId)
    }
  }
]

// Lets Azure AI Search call the embedding deployment for integrated vectorization (optional feature).
resource searchToFoundry 'Microsoft.Authorization/roleAssignments@2022-04-01' = if (!empty(foundryName) && !empty(searchName)) {
  name: guid(foundry.id, 'search-service', role.cognitiveServicesOpenAIUser)
  scope: foundry
  properties: {
    principalId: searchPrincipalId
    principalType: 'ServicePrincipal'
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', role.cognitiveServicesOpenAIUser)
  }
}

resource ehNamespace 'Microsoft.EventHub/namespaces@2026-01-01' existing = if (!empty(eventHubsNamespaceName)) {
  name: empty(eventHubsNamespaceName) ? 'none-ns' : eventHubsNamespaceName
}

resource hub 'Microsoft.EventHub/namespaces/eventhubs@2026-01-01' existing = if (!empty(eventHubsNamespaceName)) {
  parent: ehNamespace
  name: 'inspection-events'
}

resource eventHubRoles 'Microsoft.Authorization/roleAssignments@2022-04-01' = [
  for a in eventHubAssignments: if (!empty(eventHubsNamespaceName)) {
    name: guid(hub.id, a.who, a.roleId)
    scope: hub
    properties: {
      principalId: principals[a.who]
      principalType: 'ServicePrincipal'
      roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', a.roleId)
    }
  }
]

resource mlWorkspace 'Microsoft.MachineLearningServices/workspaces@2025-12-01' existing = if (!empty(mlWorkspaceName)) {
  name: empty(mlWorkspaceName) ? 'none' : mlWorkspaceName
}

resource mlRole 'Microsoft.Authorization/roleAssignments@2022-04-01' = if (!empty(mlWorkspaceName)) {
  name: guid(mlWorkspace.id, 'ml', role.azureMLDataScientist)
  scope: mlWorkspace
  properties: {
    principalId: principals.ml
    principalType: 'ServicePrincipal'
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', role.azureMLDataScientist)
  }
}

@description('Number of role assignments declared for workload identities (for review).')
output workloadAssignmentCount int = length(storageAssignments) + length(acrPullers) + length(telemetryWriters) + (empty(searchName) ? 0 : 1) + (empty(foundryName) ? 0 : length(foundryAssignments)) + (empty(eventHubsNamespaceName) ? 0 : length(eventHubAssignments)) + (empty(mlWorkspaceName) ? 0 : 1)

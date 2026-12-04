// Microsoft Foundry resource (Microsoft.CognitiveServices/accounts, kind AIServices, project management on)
// + one Foundry project + model deployments. Model name, version, deployment SKU and capacity are CLIENT
// DECISIONS passed as parameters: nothing is hard-coded, because model availability differs per region and
// changes over time (see the pre-flight checklist: "model/region availability" and "quota").

@description('Azure region for the resources.')
param location string

@description('Tags applied to every resource.')
param tags object

@description('Foundry resource name; also used as the custom subdomain (globally unique).')
param name string

@description('Foundry project name.')
param projectName string

@description('"Enabled" or "Disabled".')
@allowed([
  'Enabled'
  'Disabled'
])
param publicNetworkAccess string

@description('Model deployments. Each item: { name, modelName, modelVersion, modelFormat (default OpenAI), skuName (e.g. GlobalStandard, DataZoneStandard, Standard), capacity (thousands of tokens per minute for OpenAI models) }. Empty = no deployments (apps then fall back to the offline stub).')
param modelDeployments modelDeploymentType[] = []

type modelDeploymentType = {
  @description('Deployment name that the apps use (AZURE_OPENAI_CHAT_DEPLOYMENT / AZURE_OPENAI_EMBED_DEPLOYMENT).')
  name: string
  @description('Model name as listed by "az cognitiveservices model list".')
  modelName: string
  @description('Model version as listed for your region.')
  modelVersion: string
  @description('Model format, normally OpenAI.')
  modelFormat: string?
  @description('Deployment type SKU, e.g. GlobalStandard, DataZoneStandard, Standard, ProvisionedManaged.')
  skuName: string
  @description('Capacity units (for Standard-type OpenAI deployments: 1 unit = 1,000 tokens per minute).')
  capacity: int
}

resource account 'Microsoft.CognitiveServices/accounts@2025-12-01' = {
  name: name
  location: location
  tags: tags
  kind: 'AIServices'
  sku: {
    name: 'S0'
  }
  identity: {
    type: 'SystemAssigned'
  }
  properties: {
    customSubDomainName: name
    allowProjectManagement: true
    disableLocalAuth: true
    publicNetworkAccess: publicNetworkAccess
    networkAcls: {
      defaultAction: publicNetworkAccess == 'Disabled' ? 'Deny' : 'Allow'
      bypass: 'AzureServices'
    }
  }
}

resource project 'Microsoft.CognitiveServices/accounts/projects@2025-12-01' = {
  parent: account
  name: projectName
  location: location
  tags: tags
  identity: {
    type: 'SystemAssigned'
  }
  properties: {
    displayName: 'PanelGuard'
    description: 'PanelGuard inspection platform: RAG + investigation agents.'
  }
}

// Deployments on one account must be created one at a time.
@batchSize(1)
resource deployments 'Microsoft.CognitiveServices/accounts/deployments@2025-12-01' = [
  for d in modelDeployments: {
    parent: account
    name: d.name
    sku: {
      name: d.skuName
      capacity: d.capacity
    }
    properties: {
      model: {
        format: d.?modelFormat ?? 'OpenAI'
        name: d.modelName
        version: d.modelVersion
      }
      versionUpgradeOption: 'NoAutoUpgrade'
    }
  }
]

output id string = account.id
output name string = account.name
output projectName string = project.name
output endpoint string = account.properties.endpoint
output openAiEndpoint string = 'https://${account.properties.customSubDomainName}.openai.azure.com/'
output projectEndpoint string = 'https://${account.properties.customSubDomainName}.services.ai.azure.com/api/projects/${project.name}'
output deploymentNames array = [for d in modelDeployments: d.name]

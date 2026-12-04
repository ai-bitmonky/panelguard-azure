// Azure AI Search with semantic ranker. Key-based auth disabled: callers use Entra ID roles
// (Search Index Data Reader for the RAG API; Search Index Data Contributor + Search Service Contributor
// for the identity that creates and seeds the index).

@description('Azure region for the resources. Semantic ranker is not offered in every region: check the pre-flight list.')
param location string

@description('Tags applied to every resource.')
param tags object

@description('Search service name (2-60 lowercase letters, digits, dashes; globally unique).')
param name string

@description('Pricing tier. Semantic ranker needs basic or higher; private endpoints need basic or higher.')
@allowed([
  'basic'
  'standard'
  'standard2'
  'standard3'
])
param skuName string = 'basic'

@description('Semantic ranker plan: free (limited queries per month), standard (billed per query), or disabled.')
@allowed([
  'disabled'
  'free'
  'standard'
])
param semanticSearch string = 'free'

@minValue(1)
@maxValue(12)
@description('Replicas (2+ for read SLA, 3+ for read/write SLA).')
param replicaCount int = 1

@minValue(1)
@maxValue(12)
@description('Partitions.')
param partitionCount int = 1

@description('"Enabled" or "Disabled".')
@allowed([
  'Enabled'
  'Disabled'
])
param publicNetworkAccess string

resource search 'Microsoft.Search/searchServices@2025-05-01' = {
  name: name
  location: location
  tags: tags
  sku: {
    name: skuName
  }
  identity: {
    type: 'SystemAssigned'
  }
  properties: {
    replicaCount: replicaCount
    partitionCount: partitionCount
    hostingMode: 'Default'
    disableLocalAuth: true
    semanticSearch: semanticSearch
    publicNetworkAccess: toLower(publicNetworkAccess)
    networkRuleSet: {
      bypass: 'AzureServices'
    }
  }
}

output id string = search.id
output name string = search.name
output endpoint string = 'https://${search.name}.search.windows.net'
output principalId string = search.identity.principalId

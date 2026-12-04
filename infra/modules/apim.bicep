// Optional Azure API Management as the AI gateway in front of the RAG API and the MCP server.
// The template creates the service and one backend per upstream URL. API definitions and policies
// (validate-jwt / validate-azure-ad-token, rate limits, content-safety calls) are applied after deployment
// from docs/runbooks/deploy-azure.md, step 9, because they depend on the client's Entra app registrations.

@description('Azure region for the resources.')
param location string

@description('Tags applied to every resource.')
param tags object

@description('APIM service name (globally unique).')
param name string

@description('SKU. v2 tiers deploy in minutes; classic Developer has no SLA. Check the allowed-SKU policy.')
@allowed([
  'BasicV2'
  'StandardV2'
  'PremiumV2'
  'Developer'
  'Premium'
])
param skuName string = 'BasicV2'

@description('Capacity units.')
@minValue(1)
param capacity int = 1

@description('Publisher e-mail (APIM sends system notifications here).')
param publisherEmail string

@description('Publisher organisation name.')
param publisherName string

@description('Backends: [{ name, url }]. Empty = service only.')
param backends array = []

resource apim 'Microsoft.ApiManagement/service@2024-05-01' = {
  name: name
  location: location
  tags: tags
  sku: {
    name: skuName
    capacity: capacity
  }
  identity: {
    type: 'SystemAssigned'
  }
  properties: {
    publisherEmail: publisherEmail
    publisherName: publisherName
  }
}

resource apimBackends 'Microsoft.ApiManagement/service/backends@2024-05-01' = [
  for b in backends: {
    parent: apim
    name: b.name
    properties: {
      protocol: 'http'
      url: b.url
      tls: {
        validateCertificateChain: true
        validateCertificateName: true
      }
    }
  }
]

output id string = apim.id
output name string = apim.name
output gatewayUrl string = apim.properties.gatewayUrl
output principalId string = apim.identity.principalId

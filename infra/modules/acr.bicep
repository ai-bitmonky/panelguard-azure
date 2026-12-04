// Azure Container Registry. Admin user disabled; pulls use managed identity (AcrPull).
// Enterprises usually block Docker Hub / mcr.microsoft.com at runtime: import the base images once with
//   az acr import --name <acr> --source mcr.microsoft.com/<image>:<tag> --image base/<image>:<tag>
// and point the Dockerfiles' BASE_IMAGE build argument at <acr>.azurecr.io/base/... (docs/runbooks/deploy-azure.md).

@description('Azure region for the resources.')
param location string

@description('Tags applied to every resource.')
param tags object

@description('Registry name (5-50 alphanumerics, globally unique).')
@minLength(5)
@maxLength(50)
param name string

@description('SKU. Private endpoints need Premium.')
@allowed([
  'Basic'
  'Standard'
  'Premium'
])
param skuName string = 'Standard'

@description('"Enabled" or "Disabled". Disabled requires Premium and a private endpoint; then "az acr build" needs a dedicated agent pool or a self-hosted runner in the VNet.')
@allowed([
  'Enabled'
  'Disabled'
])
param publicNetworkAccess string

resource acr 'Microsoft.ContainerRegistry/registries@2025-04-01' = {
  name: name
  location: location
  tags: tags
  sku: {
    name: skuName
  }
  properties: {
    adminUserEnabled: false
    anonymousPullEnabled: false
    publicNetworkAccess: publicNetworkAccess
    networkRuleBypassOptions: 'AzureServices'
    dataEndpointEnabled: false
    zoneRedundancy: 'Disabled'
  }
}

output id string = acr.id
output name string = acr.name
output loginServer string = acr.properties.loginServer

// Key Vault in RBAC mode (no access policies), purge protection on. PanelGuard itself stores no secrets:
// the vault exists for Azure ML (required dependency) and for certificates the client may add later.

@description('Azure region for the resources.')
param location string

@description('Tags applied to every resource.')
param tags object

@description('Key Vault name (3-24 chars, globally unique).')
@maxLength(24)
param name string

@description('"Enabled" or "Disabled". Disabled = reachable only through a private endpoint.')
@allowed([
  'Enabled'
  'Disabled'
])
param publicNetworkAccess string

@description('Soft-delete retention in days.')
@minValue(7)
@maxValue(90)
param softDeleteRetentionInDays int = 90

resource kv 'Microsoft.KeyVault/vaults@2025-05-01' = {
  name: name
  location: location
  tags: tags
  properties: {
    tenantId: tenant().tenantId
    sku: {
      family: 'A'
      name: 'standard'
    }
    enableRbacAuthorization: true
    enablePurgeProtection: true
    enableSoftDelete: true
    softDeleteRetentionInDays: softDeleteRetentionInDays
    enabledForDeployment: false
    enabledForDiskEncryption: false
    enabledForTemplateDeployment: false
    publicNetworkAccess: publicNetworkAccess
    networkAcls: {
      bypass: 'AzureServices'
      defaultAction: publicNetworkAccess == 'Disabled' ? 'Deny' : 'Allow'
    }
  }
}

output id string = kv.id
output name string = kv.name
output uri string = kv.properties.vaultUri

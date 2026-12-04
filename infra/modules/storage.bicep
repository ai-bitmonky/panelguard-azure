// ADLS Gen2 data lake for images, datasets, models and audit evidence.
// Shared-key access is disabled (Entra ID only), anonymous blob access is off, TLS 1.2 minimum.
// Immutability: blob versioning is not available on hierarchical-namespace accounts, so the "audit" container
// gets an optional container-level time-based retention policy (auditImmutabilityDays > 0). It is created
// UNLOCKED: the client's records owner decides whether and when to lock it (locking is irreversible).

@description('Azure region for the resources.')
param location string

@description('Tags applied to every resource.')
param tags object

@description('Storage account name (3-24 lowercase letters and digits, globally unique).')
@minLength(3)
@maxLength(24)
param name string

@description('Replication SKU. ZRS is recommended for production where the region supports it.')
@allowed([
  'Standard_LRS'
  'Standard_ZRS'
  'Standard_GRS'
  'Standard_GZRS'
  'Standard_RAGRS'
  'Standard_RAGZRS'
])
param skuName string = 'Standard_LRS'

@description('"Enabled" or "Disabled". Disabled = reachable only through private endpoints.')
@allowed([
  'Enabled'
  'Disabled'
])
param publicNetworkAccess string

@description('Days of container-level time-based retention on the "audit" container. 0 = no policy. Value is a client records-management decision.')
@minValue(0)
param auditImmutabilityDays int = 0

@description('Soft-delete retention for blobs and containers, in days.')
@minValue(1)
@maxValue(365)
param deleteRetentionDays int = 14

@description('Container names. Do not rename: apps and the Azure ML jobs refer to them.')
param containerNames array = [
  'raw-images'
  'curated'
  'datasets'
  'models'
  'audit'
]

resource sa 'Microsoft.Storage/storageAccounts@2025-06-01' = {
  name: name
  location: location
  tags: tags
  kind: 'StorageV2'
  sku: {
    name: skuName
  }
  properties: {
    isHnsEnabled: true
    accessTier: 'Hot'
    allowSharedKeyAccess: false
    defaultToOAuthAuthentication: true
    allowBlobPublicAccess: false
    allowCrossTenantReplication: false
    minimumTlsVersion: 'TLS1_2'
    supportsHttpsTrafficOnly: true
    publicNetworkAccess: publicNetworkAccess
    networkAcls: {
      bypass: 'AzureServices'
      defaultAction: publicNetworkAccess == 'Disabled' ? 'Deny' : 'Allow'
    }
    encryption: {
      keySource: 'Microsoft.Storage'
      requireInfrastructureEncryption: false
      services: {
        blob: {
          enabled: true
          keyType: 'Account'
        }
        file: {
          enabled: true
          keyType: 'Account'
        }
      }
    }
  }
}

resource blob 'Microsoft.Storage/storageAccounts/blobServices@2025-06-01' = {
  parent: sa
  name: 'default'
  properties: {
    deleteRetentionPolicy: {
      enabled: true
      days: deleteRetentionDays
    }
    containerDeleteRetentionPolicy: {
      enabled: true
      days: deleteRetentionDays
    }
  }
}

resource containers 'Microsoft.Storage/storageAccounts/blobServices/containers@2025-06-01' = [
  for c in containerNames: {
    parent: blob
    name: c
    properties: {
      publicAccess: 'None'
    }
  }
]

resource auditContainer 'Microsoft.Storage/storageAccounts/blobServices/containers@2025-06-01' existing = {
  parent: blob
  name: 'audit'
}

resource auditRetention 'Microsoft.Storage/storageAccounts/blobServices/containers/immutabilityPolicies@2025-06-01' = if (auditImmutabilityDays > 0) {
  parent: auditContainer
  name: 'default'
  properties: {
    immutabilityPeriodSinceCreationInDays: auditImmutabilityDays
    allowProtectedAppendWrites: true
  }
  dependsOn: [
    containers
  ]
}

output id string = sa.id
output name string = sa.name
output blobEndpoint string = sa.properties.primaryEndpoints.blob
output dfsEndpoint string = sa.properties.primaryEndpoints.dfs
output containers array = containerNames

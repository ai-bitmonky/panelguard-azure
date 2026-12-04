// Azure Database for PostgreSQL Flexible Server: Entra-only authentication (password auth disabled).
// Network: public access off when publicNetworkAccess = Disabled; the private endpoint is created by main.bicep.
// App identities are added as database roles with SQL after deployment (see docs/runbooks/deploy-azure.md, step 7).

@description('Azure region for the resources.')
param location string

@description('Tags applied to every resource.')
param tags object

@description('Server name (globally unique, lowercase).')
param name string

@description('Compute SKU name, e.g. Standard_B1ms (Burstable) or Standard_D2ds_v5 (GeneralPurpose). Check the allowed-SKU policy.')
param skuName string = 'Standard_B1ms'

@description('Compute tier matching skuName.')
@allowed([
  'Burstable'
  'GeneralPurpose'
  'MemoryOptimized'
])
param skuTier string = 'Burstable'

@description('PostgreSQL major version.')
param postgresVersion string = '16'

@description('Storage size in GB.')
param storageSizeGB int = 32

@description('High availability mode. ZoneRedundant needs a GeneralPurpose/MemoryOptimized SKU and a region with zones.')
@allowed([
  'Disabled'
  'ZoneRedundant'
  'SameZone'
])
param highAvailability string = 'Disabled'

@description('Backup retention in days.')
@minValue(7)
@maxValue(35)
param backupRetentionDays int = 7

@description('"Enabled" or "Disabled".')
@allowed([
  'Enabled'
  'Disabled'
])
param publicNetworkAccess string

@description('Object ID of the Entra principal (group recommended) that becomes PostgreSQL administrator. Empty = set it later in the portal.')
param adminObjectId string = ''

@description('Display name of that principal (group name, UPN or app name).')
param adminPrincipalName string = ''

@description('Type of that principal.')
@allowed([
  'Group'
  'User'
  'ServicePrincipal'
])
param adminPrincipalType string = 'Group'

@description('Application database name.')
param databaseName string = 'panelguard'

resource pg 'Microsoft.DBforPostgreSQL/flexibleServers@2025-08-01' = {
  name: name
  location: location
  tags: tags
  sku: {
    name: skuName
    tier: skuTier
  }
  properties: {
    version: postgresVersion
    storage: {
      storageSizeGB: storageSizeGB
      autoGrow: 'Enabled'
    }
    authConfig: {
      activeDirectoryAuth: 'Enabled'
      passwordAuth: 'Disabled'
      tenantId: tenant().tenantId
    }
    network: {
      publicNetworkAccess: publicNetworkAccess
    }
    highAvailability: {
      mode: highAvailability
    }
    backup: {
      backupRetentionDays: backupRetentionDays
      geoRedundantBackup: 'Disabled'
    }
  }
}

resource admin 'Microsoft.DBforPostgreSQL/flexibleServers/administrators@2025-08-01' = if (!empty(adminObjectId)) {
  parent: pg
  name: empty(adminObjectId) ? 'unset' : adminObjectId
  properties: {
    principalType: adminPrincipalType
    principalName: adminPrincipalName
    tenantId: tenant().tenantId
  }
}

resource db 'Microsoft.DBforPostgreSQL/flexibleServers/databases@2025-08-01' = {
  parent: pg
  name: databaseName
  properties: {
    charset: 'UTF8'
    collation: 'en_US.utf8'
  }
  dependsOn: [
    admin
  ]
}

output id string = pg.id
output name string = pg.name
output fqdn string = pg.properties.fullyQualifiedDomainName
output databaseName string = db.name

// Log Analytics workspace + workspace-based Application Insights.
// Keyless: local (instrumentation-key) auth is disabled by default, so the apps send telemetry with their
// managed identity (role "Monitoring Metrics Publisher", assigned in rbac.bicep).

@description('Azure region for the resources.')
param location string

@description('Tags applied to every resource.')
param tags object

@description('Log Analytics workspace name.')
param logAnalyticsName string

@description('Application Insights component name.')
param appInsightsName string

@description('Log retention in days (30 is the free-retention floor; raise it per the client retention policy).')
@minValue(30)
@maxValue(730)
param retentionInDays int = 30

@description('Disable instrumentation-key / shared-key ingestion and query. Apps must then authenticate with Entra ID.')
param disableLocalAuth bool = true

@description('Public network access for ingestion and query. Private ingestion needs an Azure Monitor Private Link Scope (AMPLS), which is owned by the hub team in most landing zones and is out of scope here.')
@allowed([
  'Enabled'
  'Disabled'
])
param monitoringPublicNetworkAccess string = 'Enabled'

resource law 'Microsoft.OperationalInsights/workspaces@2025-07-01' = {
  name: logAnalyticsName
  location: location
  tags: tags
  properties: {
    sku: {
      name: 'PerGB2018'
    }
    retentionInDays: retentionInDays
    features: {
      disableLocalAuth: disableLocalAuth
      enableLogAccessUsingOnlyResourcePermissions: true
    }
    publicNetworkAccessForIngestion: monitoringPublicNetworkAccess
    publicNetworkAccessForQuery: monitoringPublicNetworkAccess
  }
}

resource appInsights 'Microsoft.Insights/components@2020-02-02' = {
  name: appInsightsName
  location: location
  tags: tags
  kind: 'web'
  properties: {
    Application_Type: 'web'
    WorkspaceResourceId: law.id
    DisableLocalAuth: disableLocalAuth
    publicNetworkAccessForIngestion: monitoringPublicNetworkAccess
    publicNetworkAccessForQuery: monitoringPublicNetworkAccess
    IngestionMode: 'LogAnalytics'
  }
}

output logAnalyticsId string = law.id
output logAnalyticsName string = law.name
output appInsightsId string = appInsights.id
output appInsightsName string = appInsights.name

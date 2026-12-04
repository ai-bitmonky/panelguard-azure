// Event Hubs namespace + hub "inspection-events". Local (SAS key) auth is disabled: senders and receivers
// use Entra ID roles (Azure Event Hubs Data Sender / Receiver, assigned in rbac.bicep).

@description('Azure region for the resources.')
param location string

@description('Tags applied to every resource.')
param tags object

@description('Namespace name (6-50 chars, globally unique).')
param name string

@description('Namespace SKU. Standard supports private endpoints, consumer groups and capture.')
@allowed([
  'Standard'
  'Premium'
])
param skuName string = 'Standard'

@description('Throughput / processing units.')
@minValue(1)
param capacity int = 1

@description('"Enabled" or "Disabled".')
@allowed([
  'Enabled'
  'Disabled'
])
param publicNetworkAccess string

@description('Partitions for the inspection-events hub (cannot be reduced later on Standard).')
@minValue(1)
param partitionCount int = 2

@description('Retention in hours for inspection events (Standard tier maximum applies).')
@minValue(1)
param retentionHours int = 24

resource ns 'Microsoft.EventHub/namespaces@2026-01-01' = {
  name: name
  location: location
  tags: tags
  sku: {
    name: skuName
    tier: skuName
    capacity: capacity
  }
  properties: {
    disableLocalAuth: true
    publicNetworkAccess: publicNetworkAccess
    minimumTlsVersion: '1.2'
  }
}

resource hub 'Microsoft.EventHub/namespaces/eventhubs@2026-01-01' = {
  parent: ns
  name: 'inspection-events'
  properties: {
    partitionCount: partitionCount
    retentionDescription: {
      cleanupPolicy: 'Delete'
      retentionTimeInHours: retentionHours
    }
  }
}

resource cgAnalytics 'Microsoft.EventHub/namespaces/eventhubs/consumergroups@2026-01-01' = {
  parent: hub
  name: 'analytics'
}

output id string = ns.id
output name string = ns.name
output hubName string = hub.name
@description('Fully qualified namespace host name, e.g. <name>.servicebus.windows.net (what the SDK wants).')
output fqdn string = replace(replace(ns.properties.serviceBusEndpoint, 'https://', ''), ':443/', '')

// User-assigned managed identities, one per workload. Apps use DefaultAzureCredential with AZURE_CLIENT_ID set
// to the matching client ID: no keys, no connection strings with secrets.

@description('Azure region for the resources.')
param location string

@description('Tags applied to every resource.')
param tags object

@description('Prefix for identity names, e.g. "pg-dev".')
param baseName string

@description('Workload keys. One identity "id-<key>-<baseName>" is created per key.')
param workloads array = [
  'inference'
  'rag'
  'agents'
  'mcp'
  'ml'
  'console'
]

resource ids 'Microsoft.ManagedIdentity/userAssignedIdentities@2024-11-30' = [
  for w in workloads: {
    name: 'id-${w}-${baseName}'
    location: location
    tags: tags
  }
]

@description('One entry per workload: key, resource id, name, principalId (object id) and clientId.')
output list array = [
  for (w, i) in workloads: {
    key: w
    id: ids[i].id
    name: ids[i].name
    principalId: ids[i].properties.principalId
    clientId: ids[i].properties.clientId
  }
]

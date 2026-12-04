// One private endpoint + DNS zone group. Used by main.bicep for every PaaS service when enablePrivateNetworking = true.

@description('Azure region for the resources.')
param location string

@description('Tags applied to every resource.')
param tags object

@description('Private endpoint name.')
param name string

@description('Subnet that hosts the private endpoint NIC.')
param subnetId string

@description('Resource ID of the target PaaS resource.')
param targetResourceId string

@description('Private-link sub-resource (group id), e.g. blob, dfs, vault, registry, searchService, account, postgresqlServer, namespace, amlworkspace, sites.')
param groupId string

@description('Private DNS zone resource IDs to register the endpoint in (hub-owned zones are fine).')
param privateDnsZoneIds array

resource pe 'Microsoft.Network/privateEndpoints@2025-05-01' = {
  name: name
  location: location
  tags: tags
  properties: {
    subnet: {
      id: subnetId
    }
    customNetworkInterfaceName: 'nic-${name}'
    privateLinkServiceConnections: [
      {
        name: name
        properties: {
          privateLinkServiceId: targetResourceId
          groupIds: [
            groupId
          ]
        }
      }
    ]
  }
}

resource zoneGroup 'Microsoft.Network/privateEndpoints/privateDnsZoneGroups@2025-05-01' = if (!empty(privateDnsZoneIds)) {
  parent: pe
  name: 'default'
  properties: {
    privateDnsZoneConfigs: [
      for (z, i) in privateDnsZoneIds: {
        name: 'zone-${i}'
        properties: {
          privateDnsZoneId: z
        }
      }
    ]
  }
}

output id string = pe.id

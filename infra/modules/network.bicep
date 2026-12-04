// Spoke VNet, subnets and private DNS zones for the private-networking option (enablePrivateNetworking = true).
// In a hub-and-spoke landing zone the hub usually owns the privatelink.* zones: pass their resource IDs in
// existingPrivateDnsZoneIds and this module creates none of those zones (and no VNet links for them; the
// hub's DNS resolver answers for the spoke). Peering to the hub is a platform-team step (see the pre-flight checklist).

@description('Azure region for the resources.')
param location string

@description('Tags applied to every resource.')
param tags object

@description('VNet name.')
param vnetName string

@description('VNet address space. Must not overlap the hub or on-premises ranges: get it from the network team.')
param vnetAddressPrefix string = '10.60.0.0/16'

@description('Subnet for private endpoints.')
param privateEndpointSubnetPrefix string = '10.60.0.0/24'

@description('Subnet for the Container Apps environment (delegated to Microsoft.App/environments; /27 minimum, /23 gives room to scale).')
param containerAppsSubnetPrefix string = '10.60.2.0/23'

@description('Subnet for Flex Consumption VNet integration (delegated to Microsoft.App/environments).')
param functionsSubnetPrefix string = '10.60.4.0/26'

@description('Map of zone key -> existing private DNS zone resource ID (hub-owned). Keys: blob, dfs, file, queue, table, vault, acr, search, cognitive, openai, aiservices, postgres, servicebus, amlapi, amlnotebooks, sites.')
param existingPrivateDnsZoneIds object = {}

import { privateDnsZoneNames } from 'zones.bicep'

// Public-cloud zone names (zones.bicep). Sovereign clouds use different suffixes: override via existingPrivateDnsZoneIds.
var zoneNames = privateDnsZoneNames
var zoneKeys = objectKeys(zoneNames)

resource nsgPe 'Microsoft.Network/networkSecurityGroups@2025-05-01' = {
  name: 'nsg-pe-${vnetName}'
  location: location
  tags: tags
  properties: {
    securityRules: []
  }
}

resource nsgAca 'Microsoft.Network/networkSecurityGroups@2025-05-01' = {
  name: 'nsg-aca-${vnetName}'
  location: location
  tags: tags
  properties: {
    securityRules: []
  }
}

resource nsgFunc 'Microsoft.Network/networkSecurityGroups@2025-05-01' = {
  name: 'nsg-func-${vnetName}'
  location: location
  tags: tags
  properties: {
    securityRules: []
  }
}

resource vnet 'Microsoft.Network/virtualNetworks@2025-05-01' = {
  name: vnetName
  location: location
  tags: tags
  properties: {
    addressSpace: {
      addressPrefixes: [
        vnetAddressPrefix
      ]
    }
    subnets: [
      {
        name: 'snet-private-endpoints'
        properties: {
          addressPrefix: privateEndpointSubnetPrefix
          privateEndpointNetworkPolicies: 'Enabled'
          networkSecurityGroup: {
            id: nsgPe.id
          }
        }
      }
      {
        name: 'snet-container-apps'
        properties: {
          addressPrefix: containerAppsSubnetPrefix
          networkSecurityGroup: {
            id: nsgAca.id
          }
          delegations: [
            {
              name: 'aca'
              properties: {
                serviceName: 'Microsoft.App/environments'
              }
            }
          ]
        }
      }
      {
        name: 'snet-functions'
        properties: {
          addressPrefix: functionsSubnetPrefix
          networkSecurityGroup: {
            id: nsgFunc.id
          }
          delegations: [
            {
              name: 'flex'
              properties: {
                serviceName: 'Microsoft.App/environments'
              }
            }
          ]
        }
      }
    ]
  }
}

resource zones 'Microsoft.Network/privateDnsZones@2024-06-01' = [
  for k in zoneKeys: if (!contains(existingPrivateDnsZoneIds, k)) {
    name: zoneNames[k]
    location: 'global'
    tags: tags
  }
]

resource links 'Microsoft.Network/privateDnsZones/virtualNetworkLinks@2024-06-01' = [
  for (k, i) in zoneKeys: if (!contains(existingPrivateDnsZoneIds, k)) {
    parent: zones[i]
    name: 'link-${vnetName}'
    location: 'global'
    tags: tags
    properties: {
      registrationEnabled: false
      virtualNetwork: {
        id: vnet.id
      }
    }
  }
]

output vnetId string = vnet.id
output vnetName string = vnet.name
output privateEndpointSubnetId string = vnet.properties.subnets[0].id
output containerAppsSubnetId string = vnet.properties.subnets[1].id
output functionsSubnetId string = vnet.properties.subnets[2].id

@description('zone key -> private DNS zone resource ID (existing hub zone if supplied, else the zone created here).')
output zoneIds object = toObject(
  zoneKeys,
  k => k,
  k => existingPrivateDnsZoneIds[?k] ?? resourceId('Microsoft.Network/privateDnsZones', zoneNames[k])
)

// Azure Machine Learning workspace + GPU and CPU compute clusters (min 0 nodes = no idle compute cost).
// The workspace needs its own storage account without hierarchical namespace (an AML requirement); the ADLS Gen2
// data lake is attached as a datastore after deployment (see ml/README.md).
// System datastores use identity-based access, so shared-key access stays disabled on the workspace storage.

@description('Azure region for the resources.')
param location string

@description('Tags applied to every resource.')
param tags object

@description('Workspace name.')
param name string

@description('Name of the workspace default storage account (3-24 lowercase alphanumerics).')
@maxLength(24)
param storageName string

@description('Key Vault resource ID (RBAC mode).')
param keyVaultId string

@description('Application Insights resource ID.')
param appInsightsId string

@description('Container registry resource ID (for training/inference environments).')
param containerRegistryId string

@description('"Enabled" or "Disabled".')
@allowed([
  'Enabled'
  'Disabled'
])
param publicNetworkAccess string

@description('Managed virtual network isolation. AllowOnlyApprovedOutbound blocks PyPI etc. unless outbound rules are added.')
@allowed([
  'Disabled'
  'AllowInternetOutbound'
  'AllowOnlyApprovedOutbound'
])
param managedNetworkIsolation string = 'Disabled'

@description('Create the GPU compute cluster.')
param deployComputeCluster bool = true

@description('Compute cluster name. Must match ml/compute/gpu-cluster.yml.')
param computeName string = 'gpu-cluster'

@description('VM size for the cluster. A client decision: check GPU family quota in the region first (pre-flight).')
param computeVmSize string = 'Standard_NC4as_T4_v3'

@description('Dedicated or LowPriority (cheaper, can be pre-empted).')
@allowed([
  'Dedicated'
  'LowPriority'
])
param computeVmPriority string = 'Dedicated'

@description('Maximum nodes.')
@minValue(1)
param computeMaxNodes int = 1

@description('User-assigned identity resource ID attached to the clusters (id-ml): jobs read datasets and write models with it.')
param computeIdentityId string

@description('Create the CPU cluster used by the evaluate / export / gate / register pipeline steps (ml/compute/cpu-cluster.yml).')
param deployCpuCluster bool = true

@description('CPU cluster name. Must match ml/compute/cpu-cluster.yml.')
param cpuComputeName string = 'cpu-cluster'

@description('CPU cluster VM size.')
param cpuComputeVmSize string = 'Standard_D4s_v5'

@description('CPU cluster maximum nodes.')
@minValue(1)
param cpuComputeMaxNodes int = 2

resource mlStorage 'Microsoft.Storage/storageAccounts@2025-06-01' = {
  name: storageName
  location: location
  tags: tags
  kind: 'StorageV2'
  sku: {
    name: 'Standard_LRS'
  }
  properties: {
    isHnsEnabled: false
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
  }
}

resource ws 'Microsoft.MachineLearningServices/workspaces@2025-12-01' = {
  name: name
  location: location
  tags: tags
  kind: 'Default'
  sku: {
    name: 'Basic'
    tier: 'Basic'
  }
  identity: {
    type: 'SystemAssigned'
  }
  properties: {
    friendlyName: 'PanelGuard ML'
    description: 'PanelGuard vision models: training, evaluation, registry.'
    storageAccount: mlStorage.id
    keyVault: keyVaultId
    applicationInsights: appInsightsId
    containerRegistry: empty(containerRegistryId) ? null : containerRegistryId
    publicNetworkAccess: publicNetworkAccess
    systemDatastoresAuthMode: 'identity'
    managedNetwork: {
      isolationMode: managedNetworkIsolation
    }
    v1LegacyMode: false
  }
}

resource cluster 'Microsoft.MachineLearningServices/workspaces/computes@2025-12-01' = if (deployComputeCluster) {
  parent: ws
  name: computeName
  location: location
  tags: tags
  identity: {
    type: 'UserAssigned'
    userAssignedIdentities: {
      '${computeIdentityId}': {}
    }
  }
  properties: {
    computeType: 'AmlCompute'
    disableLocalAuth: true
    properties: {
      vmSize: computeVmSize
      vmPriority: computeVmPriority
      osType: 'Linux'
      remoteLoginPortPublicAccess: 'Disabled'
      enableNodePublicIp: managedNetworkIsolation == 'Disabled'
      scaleSettings: {
        minNodeCount: 0
        maxNodeCount: computeMaxNodes
        nodeIdleTimeBeforeScaleDown: 'PT15M'
      }
    }
  }
}

resource cpuCluster 'Microsoft.MachineLearningServices/workspaces/computes@2025-12-01' = if (deployCpuCluster) {
  parent: ws
  name: cpuComputeName
  location: location
  tags: tags
  identity: {
    type: 'UserAssigned'
    userAssignedIdentities: {
      '${computeIdentityId}': {}
    }
  }
  properties: {
    computeType: 'AmlCompute'
    disableLocalAuth: true
    properties: {
      vmSize: cpuComputeVmSize
      vmPriority: 'Dedicated'
      osType: 'Linux'
      remoteLoginPortPublicAccess: 'Disabled'
      enableNodePublicIp: managedNetworkIsolation == 'Disabled'
      scaleSettings: {
        minNodeCount: 0
        maxNodeCount: cpuComputeMaxNodes
        nodeIdleTimeBeforeScaleDown: 'PT10M'
      }
    }
  }
}

output id string = ws.id
output name string = ws.name
output principalId string = ws.identity.principalId
output storageId string = mlStorage.id
output computeName string = deployComputeCluster ? computeName : ''
output cpuComputeName string = deployCpuCluster ? cpuComputeName : ''

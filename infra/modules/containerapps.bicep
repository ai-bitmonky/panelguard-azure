// Container Apps environment (workload-profiles, Consumption profile) + the PanelGuard cloud apps.
// Each app runs under its own user-assigned managed identity, pulls from ACR with that identity (AcrPull)
// and gets AZURE_CLIENT_ID so DefaultAzureCredential picks the right identity. No secrets are configured.
// Logs go to Log Analytics through a diagnostic setting (destination "azure-monitor"), so no workspace
// shared key is ever read by this template.
// Until real images exist, apps run "placeholderImage" on port 80 with no health probes; "azd deploy" or
// the apps.yml workflow then rolls out the real image (port 8000; /healthz + /readyz probes, TCP probes for MCP).

@description('Azure region for the resources.')
param location string

@description('Tags applied to every resource.')
param tags object

@description('Container Apps environment name.')
param environmentName string

@description('Log Analytics workspace resource ID (diagnostic-setting target).')
param logAnalyticsId string

@description('Application Insights component name (for the telemetry connection string; never output).')
param appInsightsName string

@description('Delegated subnet for the environment. Empty = Azure-managed network (public).')
param infrastructureSubnetId string = ''

@description('VNet resource ID used to link the environment private DNS zone (internal environments only).')
param vnetId string = ''

@description('true = the environment gets only a private (VNet) IP; apps are not reachable from the internet.')
param internalOnly bool = false

@description('Zone redundancy (needs a VNet and a region with zones).')
param zoneRedundant bool = false

@description('ACR login server, e.g. myacr.azurecr.io.')
param acrLoginServer string

@description('App definitions: { name, service, identityKey, port, probe (http = /healthz + /readyz, tcp = port check), external, minReplicas, maxReplicas, cpu, memory }.')
param apps array

@description('identity key -> { id, clientId } for the user-assigned identities.')
param identities object

@description('service -> full image reference in ACR. Missing or empty = placeholderImage.')
param images object = {}

@description('Image used before the first real deployment. Enterprises: import it into ACR first (no public-registry pulls at deploy time).')
param placeholderImage string

@description('Extra environment variables for every app: [{ name, value }]. Values must not be secrets.')
param commonEnv array = []

@description('Built-in authentication ("Easy Auth") with Microsoft Entra ID on every app: unauthenticated requests get 401. The apps then read the caller from X-MS-CLIENT-PRINCIPAL (PG_AUTH_MODE=easy-auth).')
param enableBuiltInAuth bool = false

@description('Application (client) ID of the Entra app registration that represents the PanelGuard APIs (app roles = the Role enum values). Required when enableBuiltInAuth.')
param authClientId string = ''

@description('Token issuer of the tenant, e.g. https://login.microsoftonline.com/<tenant-id>/v2.0 (case-sensitive).')
param authOpenIdIssuer string = ''

@description('Accepted token audiences, e.g. [ "api://<client-id>", "<client-id>" ].')
param authAllowedAudiences array = []

resource appInsights 'Microsoft.Insights/components@2020-02-02' existing = {
  name: appInsightsName
}

resource env 'Microsoft.App/managedEnvironments@2025-07-01' = {
  name: environmentName
  location: location
  tags: tags
  properties: {
    appLogsConfiguration: {
      destination: 'azure-monitor'
    }
    workloadProfiles: [
      {
        name: 'Consumption'
        workloadProfileType: 'Consumption'
      }
    ]
    vnetConfiguration: empty(infrastructureSubnetId)
      ? null
      : {
          infrastructureSubnetId: infrastructureSubnetId
          internal: internalOnly
        }
    zoneRedundant: zoneRedundant
  }
}

// 2021-05-01-preview is the newest diagnosticSettings version and the first with categoryGroup (GA 2016-09-01 lacks it).
#disable-next-line use-recent-api-versions
resource envDiag 'Microsoft.Insights/diagnosticSettings@2021-05-01-preview' = {
  name: 'to-log-analytics'
  scope: env
  properties: {
    workspaceId: logAnalyticsId
    logs: [
      {
        categoryGroup: 'allLogs'
        enabled: true
      }
    ]
    metrics: [
      {
        category: 'AllMetrics'
        enabled: true
      }
    ]
  }
}

// The default domain is only known after the environment exists; What-If shows this module as "unknown" (expected).
module envDns 'aca-dns.bicep' = if (internalOnly && !empty(vnetId)) {
  name: 'aca-dns-${uniqueString(environmentName)}'
  params: {
    tags: tags
    #disable-next-line what-if-short-circuiting
    defaultDomain: env.properties.defaultDomain
    staticIp: env.properties.staticIp
    vnetId: vnetId
  }
}

resource containerApps 'Microsoft.App/containerApps@2025-07-01' = [
  for app in apps: {
    name: app.name
    location: location
    tags: union(tags, {
      'azd-service-name': app.service
    })
    identity: {
      type: 'UserAssigned'
      userAssignedIdentities: {
        '${identities[app.identityKey].id}': {}
      }
    }
    properties: {
      environmentId: env.id
      workloadProfileName: 'Consumption'
      configuration: {
        activeRevisionsMode: 'Single'
        ingress: {
          external: app.external
          targetPort: empty(images[?app.service] ?? '') ? 80 : app.port
          transport: 'auto'
          allowInsecure: false
        }
        registries: [
          {
            server: acrLoginServer
            identity: identities[app.identityKey].id
          }
        ]
      }
      template: {
        containers: [
          {
            name: app.service
            image: empty(images[?app.service] ?? '') ? placeholderImage : images[app.service]
            resources: {
              cpu: json(app.cpu)
              memory: app.memory
            }
            env: concat(
              [
                {
                  name: 'AZURE_CLIENT_ID'
                  value: identities[app.identityKey].clientId
                }
                {
                  name: 'PG_SERVICE_NAME'
                  value: app.name
                }
                {
                  name: 'APPLICATIONINSIGHTS_CONNECTION_STRING'
                  value: appInsights.properties.ConnectionString
                }
                {
                  name: 'APPLICATIONINSIGHTS_AUTHENTICATION_STRING'
                  value: 'Authorization=AAD;ClientId=${identities[app.identityKey].clientId}'
                }
              ],
              commonEnv
            )
            probes: empty(images[?app.service] ?? '')
              ? []
              : (app.probe == 'http'
                  ? [
                      {
                        type: 'Liveness'
                        httpGet: {
                          path: '/healthz'
                          port: app.port
                        }
                        periodSeconds: 15
                      }
                      {
                        type: 'Readiness'
                        httpGet: {
                          path: '/readyz'
                          port: app.port
                        }
                        periodSeconds: 10
                      }
                    ]
                  : [
                      {
                        type: 'Liveness'
                        tcpSocket: {
                          port: app.port
                        }
                        periodSeconds: 15
                      }
                      {
                        type: 'Readiness'
                        tcpSocket: {
                          port: app.port
                        }
                        periodSeconds: 10
                      }
                    ])
          }
        ]
        scale: {
          minReplicas: app.minReplicas
          maxReplicas: app.maxReplicas
        }
      }
    }
  }
]

// Built-in authentication: the platform validates the Entra ID token (issuer, audience, signature, expiry) in a
// sidecar before the request reaches the container and injects X-MS-CLIENT-PRINCIPAL. No client secret: the apps only
// accept bearer tokens (no interactive login flow), and the token store stays off.
resource authConfigs 'Microsoft.App/containerApps/authConfigs@2025-07-01' = [
  for (app, i) in apps: if (enableBuiltInAuth) {
    parent: containerApps[i]
    name: 'current'
    properties: {
      platform: {
        enabled: true
      }
      globalValidation: {
        unauthenticatedClientAction: 'Return401'
        excludedPaths: [
          '/healthz' // liveness only ({"status": "ok"}); smoke tests call it without a token
        ]
      }
      httpSettings: {
        requireHttps: true
      }
      identityProviders: {
        azureActiveDirectory: {
          enabled: true
          registration: {
            clientId: authClientId
            openIdIssuer: authOpenIdIssuer
          }
          validation: {
            allowedAudiences: authAllowedAudiences
          }
        }
      }
      login: {
        tokenStore: {
          enabled: false
        }
      }
    }
  }
]

output environmentId string = env.id
output environmentName string = env.name
output defaultDomain string = env.properties.defaultDomain
output builtInAuthEnabled bool = enableBuiltInAuth
output appFqdns array = [for (app, i) in apps: {
  service: app.service
  name: containerApps[i].name
  fqdn: containerApps[i].properties.configuration.ingress.fqdn
}]

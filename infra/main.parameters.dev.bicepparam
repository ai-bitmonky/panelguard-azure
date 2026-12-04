// DEV: public endpoints (no VNet), smallest SKUs, scale-to-zero where possible.
// Every value that is a client decision is read from an environment variable with a safe default.
// Model deployments are created only when PG_CHAT_MODEL_NAME / PG_EMBED_MODEL_NAME are set: pick models and
// versions that are available in your region and covered by your quota (see docs/runbooks/azure-preflight-checklist.md).
using './main.bicep'

param environmentName = readEnvironmentVariable('AZURE_ENV_NAME', 'dev')
param namePrefix = readEnvironmentVariable('PG_NAME_PREFIX', 'pg')

param tags = {
  environment: 'dev'
  owner: readEnvironmentVariable('PG_TAG_OWNER', 'platform-team')
  costCenter: readEnvironmentVariable('PG_TAG_COST_CENTER', 'unset')
  dataClassification: 'internal'
}

// Networking: public endpoints are acceptable only in an isolated dev subscription.
param enablePrivateNetworking = false
param publicNetworkAccess = 'Enabled'

// Feature toggles
param deployFoundry = bool(readEnvironmentVariable('PG_DEPLOY_FOUNDRY', 'true'))
param deploySearch = bool(readEnvironmentVariable('PG_DEPLOY_SEARCH', 'true'))
param deployMl = bool(readEnvironmentVariable('PG_DEPLOY_ML', 'true'))
param deployPostgres = bool(readEnvironmentVariable('PG_DEPLOY_POSTGRES', 'true'))
param deployEventHubs = bool(readEnvironmentVariable('PG_DEPLOY_EVENTHUBS', 'true'))
param deployApim = false
param deployFunctionsMcp = false
param deployContainerApps = bool(readEnvironmentVariable('PG_DEPLOY_CONTAINER_APPS', 'true'))

// Models (client decision; empty = no deployment, the apps then use the offline stub LLM)
var chatModel = readEnvironmentVariable('PG_CHAT_MODEL_NAME', '')
var embedModel = readEnvironmentVariable('PG_EMBED_MODEL_NAME', '')
param modelDeployments = concat(
  empty(chatModel)
    ? []
    : [
        {
          name: 'chat'
          modelName: chatModel
          modelVersion: readEnvironmentVariable('PG_CHAT_MODEL_VERSION', '')
          skuName: readEnvironmentVariable('PG_CHAT_DEPLOYMENT_TYPE', 'GlobalStandard')
          capacity: int(readEnvironmentVariable('PG_CHAT_CAPACITY', '10'))
        }
      ],
  empty(embedModel)
    ? []
    : [
        {
          name: 'embeddings'
          modelName: embedModel
          modelVersion: readEnvironmentVariable('PG_EMBED_MODEL_VERSION', '')
          skuName: readEnvironmentVariable('PG_EMBED_DEPLOYMENT_TYPE', 'GlobalStandard')
          capacity: int(readEnvironmentVariable('PG_EMBED_CAPACITY', '10'))
        }
      ]
)
param chatDeploymentName = empty(chatModel) ? '' : 'chat'
param embeddingDeploymentName = empty(embedModel) ? '' : 'embeddings'

// Search: basic tier, free semantic ranker plan
param searchSkuName = 'basic'
param searchSemanticTier = 'free'

// Azure ML: GPU cluster scales to zero; VM size must match your GPU quota
param deployMlCompute = true
param mlComputeVmSize = readEnvironmentVariable('PG_ML_VM_SIZE', 'Standard_NC4as_T4_v3')
param mlComputeVmPriority = 'LowPriority'
param mlComputeMaxNodes = 1

// PostgreSQL: Burstable, Entra-only
param postgresSkuName = 'Standard_B1ms'
param postgresSkuTier = 'Burstable'
param postgresAdminObjectId = readEnvironmentVariable('PG_POSTGRES_ADMIN_OBJECT_ID', '')
param postgresAdminPrincipalName = readEnvironmentVariable('PG_POSTGRES_ADMIN_NAME', '')
param postgresAdminPrincipalType = readEnvironmentVariable('PG_POSTGRES_ADMIN_TYPE', 'Group')

// Identity: built-in authentication (Easy Auth, Microsoft Entra ID) in front of every container app; no client secret.
// PG_APP_AUTH_CLIENT_ID = the app registration whose app roles are the Role enum values (docs/runbooks/identity-and-auth.md).
// Without a client id the apps run with PG_AUTH_MODE=none and refuse every caller (fail safe).
param enableBuiltInAuth = bool(readEnvironmentVariable('PG_ENABLE_BUILT_IN_AUTH', 'false'))
param appAuthClientId = readEnvironmentVariable('PG_APP_AUTH_CLIENT_ID', '')
param appAuthOpenIdIssuer = readEnvironmentVariable('PG_APP_AUTH_ISSUER', '')

// Container Apps
param containerImages = json(readEnvironmentVariable('PG_CONTAINER_IMAGES', '{}'))
param placeholderImage = readEnvironmentVariable('PG_PLACEHOLDER_IMAGE', 'mcr.microsoft.com/k8se/quickstart:latest')
param consoleMinReplicas = 0
param apiMinReplicas = 0

// CI/CD identity (GitHub OIDC app): AcrPush + Search index management
param deploymentPrincipalId = readEnvironmentVariable('PG_DEPLOY_PRINCIPAL_ID', '')

#!/usr/bin/env bash
# Create the GitHub Actions deployment identity for ONE environment (dev or prod) with OIDC workload identity
# federation: an Entra app registration + service principal + federated credentials. No client secret is created.
#
# Run once per environment by someone who can (a) create app registrations (or has one created for them) and
# (b) create role assignments on the target resource group (Owner, User Access Administrator or
# Role Based Access Control Administrator). Review before running: it changes Entra ID and Azure RBAC.
#
# Usage:
#   infra/scripts/bootstrap-github-oidc.sh <github-org> <github-repo> <environment> <subscription-id> <resource-group> [location]
# Example:
#   infra/scripts/bootstrap-github-oidc.sh contoso panelguard-azure dev 00000000-0000-0000-0000-000000000000 rg-panelguard-dev westeurope
set -euo pipefail

ORG="${1:?github org}"; REPO="${2:?github repo}"; ENV_NAME="${3:?environment (dev|prod)}"
SUB="${4:?subscription id}"; RG="${5:?resource group}"; LOCATION="${6:-}"
APP_NAME="gh-${REPO}-${ENV_NAME}-deploy"

az account set --subscription "$SUB"
TENANT_ID="$(az account show --query tenantId -o tsv)"

if ! az group show --name "$RG" >/dev/null 2>&1; then
  if [[ -z "$LOCATION" ]]; then echo "Resource group $RG does not exist: pass a location to create it, or ask the platform team." >&2; exit 1; fi
  az group create --name "$RG" --location "$LOCATION" --output none
fi
RG_ID="$(az group show --name "$RG" --query id -o tsv)"

APP_ID="$(az ad app list --display-name "$APP_NAME" --query '[0].appId' -o tsv)"
if [[ -z "$APP_ID" ]]; then
  APP_ID="$(az ad app create --display-name "$APP_NAME" --sign-in-audience AzureADMyOrg --query appId -o tsv)"
fi
SP_ID="$(az ad sp list --filter "appId eq '$APP_ID'" --query '[0].id' -o tsv)"
if [[ -z "$SP_ID" ]]; then
  SP_ID="$(az ad sp create --id "$APP_ID" --query id -o tsv)"
fi

# Federated credentials. Subjects must match exactly what GitHub puts in the token:
#   environment jobs:   repo:<org>/<repo>:environment:<env>
#   pull_request jobs:  repo:<org>/<repo>:pull_request          (dev identity only: what-if on PRs)
add_fic() {
  local name="$1" subject="$2"
  if az ad app federated-credential list --id "$APP_ID" --query "[?name=='$name'] | length(@)" -o tsv | grep -q '^1$'; then
    echo "federated credential $name exists"; return
  fi
  az ad app federated-credential create --id "$APP_ID" --parameters "{
    \"name\": \"$name\",
    \"issuer\": \"https://token.actions.githubusercontent.com\",
    \"subject\": \"$subject\",
    \"audiences\": [\"api://AzureADTokenExchange\"],
    \"description\": \"GitHub Actions OIDC for $ORG/$REPO ($ENV_NAME)\"
  }" --output none
}
add_fic "gh-env-${ENV_NAME}" "repo:${ORG}/${REPO}:environment:${ENV_NAME}"
if [[ "$ENV_NAME" == "dev" ]]; then
  add_fic "gh-pull-request" "repo:${ORG}/${REPO}:pull_request"
fi

# Azure RBAC on the resource group only:
#  * Contributor: create/update resources.
#  * Role Based Access Control Administrator, CONSTRAINED to the built-in roles that infra/modules/rbac.bicep and
#    functions-mcp.bicep assign. The pipeline cannot grant Owner/Contributor/UAA to anyone.
az role assignment create --assignee-object-id "$SP_ID" --assignee-principal-type ServicePrincipal \
  --role "b24988ac-6180-42a0-ab88-20f7382dd24c" --scope "$RG_ID" --output none

ALLOWED="ba92f5b4-2d11-453d-a403-e96b0029c9fe, 2a2b9908-6ea1-4ae2-8e65-a410df84e7d1, b7e6dc6d-f1e8-4753-8033-0f276bb0955b, 974c5e8b-45b9-4653-ba55-5f855dd0fb88, 0a9a7e1f-b9d0-4cc4-a60d-0319b160aaa3, 1407120a-92aa-4202-b7e9-c0e197c71c8f, 8ebe5a00-799e-43f5-93ac-243d3dce84a7, 7ca78c08-252a-4471-8644-bb5ff32d4ba0, 5e0bd9bd-7b93-4f28-af87-19fc36ad61bd, 53ca6127-db72-4b80-b1b0-d745d6d5456d, 7f951dda-4ed3-4680-a7ca-43fe172d538d, 8311e382-0749-4cb8-b61a-304f252e45ec, 2b629674-e913-4c01-ae53-ef4638d8f975, a638d3c7-ab3a-418d-83e6-5f17a39d4fde, 3913510d-42f4-4e42-8a64-420c390055eb, f6c7c914-8db3-469d-8ca1-694a8f32e121"
CONDITION="((!(ActionMatches{'Microsoft.Authorization/roleAssignments/write'})) OR (@Request[Microsoft.Authorization/roleAssignments:RoleDefinitionId] ForAnyOfAnyValues:GuidEquals {${ALLOWED}})) AND ((!(ActionMatches{'Microsoft.Authorization/roleAssignments/delete'})) OR (@Resource[Microsoft.Authorization/roleAssignments:RoleDefinitionId] ForAnyOfAnyValues:GuidEquals {${ALLOWED}}))"
az role assignment create --assignee-object-id "$SP_ID" --assignee-principal-type ServicePrincipal \
  --role "f58310d9-a9f6-439a-9e8d-f62e7b41a168" --scope "$RG_ID" \
  --condition "$CONDITION" --condition-version "2.0" --output none

cat <<OUT

Done. Store these as GitHub *environment variables* (not secrets; they are identifiers) in environment "${ENV_NAME}":
  AZURE_CLIENT_ID=${APP_ID}
  AZURE_TENANT_ID=${TENANT_ID}
  AZURE_SUBSCRIPTION_ID=${SUB}
  AZURE_RESOURCE_GROUP=${RG}
  PG_DEPLOY_PRINCIPAL_ID=${SP_ID}
With the GitHub CLI:
  gh variable set AZURE_CLIENT_ID --env ${ENV_NAME} --body ${APP_ID} --repo ${ORG}/${REPO}
  (repeat for the others)
OUT

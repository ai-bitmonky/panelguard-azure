#!/usr/bin/env bash
# Read-only pre-flight probe for a target subscription/region. Changes nothing. Prints what to compare against
# docs/runbooks/azure-preflight-checklist.md. Needs Azure CLI logged in with Reader on the subscription.
#
# Usage: infra/scripts/preflight.sh <subscription-id> <location> [resource-group]
set -uo pipefail
SUB="${1:?subscription id}"; LOC="${2:?location, e.g. westeurope}"; RG="${3:-}"
az account set --subscription "$SUB" || exit 1

echo "== 1. Resource providers (must be Registered)"
for p in Microsoft.App Microsoft.ContainerRegistry Microsoft.CognitiveServices Microsoft.Search \
         Microsoft.MachineLearningServices Microsoft.DBforPostgreSQL Microsoft.EventHub Microsoft.KeyVault \
         Microsoft.Storage Microsoft.OperationalInsights Microsoft.Insights Microsoft.ManagedIdentity \
         Microsoft.Network Microsoft.Web Microsoft.ApiManagement Microsoft.AlertsManagement \
         Microsoft.Kubernetes Microsoft.KubernetesConfiguration Microsoft.ExtendedLocation \
         Microsoft.IoTOperations Microsoft.DeviceRegistry Microsoft.SecretSyncController Microsoft.Devices; do
  printf '  %-40s %s\n' "$p" "$(az provider show --namespace "$p" --query registrationState -o tsv 2>/dev/null || echo unknown)"
done

echo "== 2. Region $LOC: models offered to this subscription (name, version, deployment types)"
az cognitiveservices model list --location "$LOC" \
  --query "[?kind=='OpenAI'].{model:model.name, version:model.version, skus:join(',', model.skus[].name)}" -o table 2>/dev/null | head -60

echo "== 3. Region $LOC: Foundry / OpenAI quota usage"
az cognitiveservices usage list --location "$LOC" -o table 2>/dev/null | head -40

echo "== 4. Region $LOC: GPU vCPU quota (families with NC/ND/NV in the name)"
az vm list-usage --location "$LOC" --query "[?contains(name.value, 'NC') || contains(name.value, 'ND') || contains(name.value, 'NV')].{family:name.localizedValue, used:currentValue, limit:limit}" -o table

echo "== 5. Policy assignments that apply here (look for allowed locations / SKUs, required tags, deny public network access)"
SCOPE="/subscriptions/$SUB${RG:+/resourceGroups/$RG}"
az policy assignment list --scope "$SCOPE" --disable-scope-strict-match \
  --query "[].{name:displayName, effect:parameters.effect.value, scope:scope}" -o table 2>/dev/null | head -60

echo "== 6. Your role assignments (need Owner, User Access Administrator or Role Based Access Control Administrator to deploy rbac.bicep)"
ME="$(az ad signed-in-user show --query id -o tsv 2>/dev/null || true)"
[[ -n "$ME" ]] && az role assignment list --assignee "$ME" --all --query "[].{role:roleDefinitionName, scope:scope}" -o table

echo "== 7. Bicep compiles locally"
az bicep build --file "$(dirname "$0")/../main.bicep" --stdout >/dev/null && echo "  main.bicep OK"

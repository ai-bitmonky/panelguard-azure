#!/usr/bin/env bash
# What-if or deploy infra/main.bicep into an existing resource group with the CLI (what the pipeline does).
# Requires Azure CLI with Bicep (az bicep install) because the parameters are a .bicepparam file.
#
# Usage: infra/scripts/deploy.sh <dev|prod> <resource-group> [what-if|deploy]
set -euo pipefail
ENV_NAME="${1:?dev|prod}"; RG="${2:?resource group}"; MODE="${3:-what-if}"
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PARAMS="$HERE/main.parameters.${ENV_NAME}.bicepparam"
[[ -f "$PARAMS" ]] || { echo "no parameter file $PARAMS" >&2; exit 1; }
export AZURE_ENV_NAME="${AZURE_ENV_NAME:-$ENV_NAME}"
NAME="panelguard-${ENV_NAME}-$(date -u +%Y%m%d%H%M%S)"

case "$MODE" in
  what-if)
    az deployment group what-if --resource-group "$RG" --name "$NAME" \
      --template-file "$HERE/main.bicep" --parameters "$PARAMS" --result-format FullResourcePayloads ;;
  deploy)
    az deployment group create --resource-group "$RG" --name "$NAME" \
      --template-file "$HERE/main.bicep" --parameters "$PARAMS" --query properties.outputs -o json ;;
  *) echo "mode must be what-if or deploy" >&2; exit 1 ;;
esac

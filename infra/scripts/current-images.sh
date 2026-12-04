#!/usr/bin/env bash
# Print a JSON object  service -> image  for the PanelGuard container apps that already run a real image (not the
# placeholder). infra.yml passes it as PG_CONTAINER_IMAGES so an infrastructure-only deployment never resets the apps
# to the placeholder. apps.yml merges the newly built images over it.
# Usage: infra/scripts/current-images.sh <resource-group> [placeholder-substring]
set -euo pipefail
RG="${1:?resource group}"; PLACEHOLDER="${2:-quickstart}"
declare -A APPS=( [console]=pg-console [rag]=pg-rag-api [agents]=pg-agents-api [mcp]=pg-mcp )
out="{"
sep=""
for svc in "${!APPS[@]}"; do
  img="$(az containerapp show --resource-group "$RG" --name "${APPS[$svc]}" \
         --query 'properties.template.containers[0].image' -o tsv 2>/dev/null || true)"
  if [[ -n "$img" && "$img" != *"$PLACEHOLDER"* ]]; then
    out+="${sep}\"${svc}\":\"${img}\""; sep=","
  fi
done
echo "${out}}"

#!/usr/bin/env bash
# Copy the public base images the Dockerfiles and the Container Apps placeholder need into your ACR, once, so
# that no build or deployment pulls from a public registry afterwards. Run from a machine/runner that can reach
# mcr.microsoft.com (or ask the platform team to run it). Tags are pinned here on purpose: review and bump them
# deliberately, then update BASE_IMAGE in the workflows.
#
# Usage: infra/scripts/import-base-images.sh <acr-name>
set -euo pipefail
ACR="${1:?acr name}"

# source image (public)                                   -> target repository:tag in your ACR
IMAGES=(
  "mcr.microsoft.com/azurelinux/base/python:3.12         base/python:3.12"
  "mcr.microsoft.com/k8se/quickstart:latest               base/aca-quickstart:latest"
  "mcr.microsoft.com/azureiotedge-agent:1.5               base/azureiotedge-agent:1.5"
  "mcr.microsoft.com/azureiotedge-hub:1.5                 base/azureiotedge-hub:1.5"
)

for line in "${IMAGES[@]}"; do
  read -r src dst <<<"$line"
  echo "import $src -> $ACR/$dst"
  az acr import --name "$ACR" --source "$src" --image "$dst" --force
done

LOGIN="$(az acr show --name "$ACR" --query loginServer -o tsv)"
cat <<OUT
Imported. Use:
  BASE_IMAGE=${LOGIN}/base/python:3.12            (docker build --build-arg, apps.yml variable PG_BASE_IMAGE)
  PG_PLACEHOLDER_IMAGE=${LOGIN}/base/aca-quickstart:latest   (infra parameters)
OUT

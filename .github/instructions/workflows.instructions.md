---
applyTo: ".github/workflows/**/*.yml"
description: "GitHub Actions rules for PanelGuard: OIDC to Azure, least privilege, pinned actions"
---
# GitHub Actions in PanelGuard
* Azure access only with OIDC: `azure/login@v3` with `client-id`, `tenant-id`, `subscription-id` from **variables**
  (`vars.*`), and `permissions: id-token: write` on that job. No `creds:` input, no client secret, no stored cloud key.
* Set `permissions:` at workflow level to `contents: read` and widen per job only as needed.
* Every deploying job uses a GitHub `environment` (dev, prod, model-release); prod and model-release have required reviewers.
* Use `concurrency` groups so two deployments to the same environment never overlap.
* Pin actions to a major version that exists (checkout@v6, setup-python@v6, upload-artifact@v6, azure/login@v3,
  peter-evans/create-pull-request@v8). Dependabot keeps them current; enterprises may pin to a commit SHA.
* Build images with `az acr build` (no Docker Hub pulls on the runner). Pass `BASE_IMAGE` from `vars.PG_BASE_IMAGE`.
* Never echo tokens; never write secrets to `$GITHUB_STEP_SUMMARY` or artifacts.
* Validate with `actionlint` and `yamllint -c .github/linters/.yamllint.yaml`, then `pytest tests/infra -q`.

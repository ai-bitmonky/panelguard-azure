# GitHub Actions → Azure with OIDC (workload identity federation)

No client secrets and no stored cloud credentials. Each workflow job asks GitHub for a short-lived OIDC token
(`permissions: id-token: write`), and `azure/login@v3` exchanges it for an Entra token of the environment's app registration.

## 1. Identities (one per environment)

| Environment | App registration (created by `infra/scripts/bootstrap-github-oidc.sh`) | Azure roles (scope = that environment's resource group) |
|---|---|---|
| dev | `gh-<repo>-dev-deploy` | Contributor; Role Based Access Control Administrator **with a condition** that allows assigning only the PanelGuard built-in roles |
| prod | `gh-<repo>-prod-deploy` | same, on the prod RG |
| model-release (optional) | reuse the prod identity, or a separate one with **AzureML Data Scientist** on the workspace only (it only tags model versions) | |

The constrained RBAC Administrator condition is in the bootstrap script. It lists these role definition IDs
(verified on Microsoft Learn, 2026-12-02): Storage Blob Data Contributor `ba92f5b4-2d11-453d-a403-e96b0029c9fe`, Storage Blob
Data Reader `2a2b9908-6ea1-4ae2-8e65-a410df84e7d1`, Storage Blob Data Owner `b7e6dc6d-f1e8-4753-8033-0f276bb0955b`, Storage Queue
Data Contributor `974c5e8b-45b9-4653-ba55-5f855dd0fb88`, Storage Table Data Contributor `0a9a7e1f-b9d0-4cc4-a60d-0319b160aaa3`,
Search Index Data Reader `1407120a-92aa-4202-b7e9-c0e197c71c8f`, Search Index Data Contributor
`8ebe5a00-799e-43f5-93ac-243d3dce84a7`, Search Service Contributor `7ca78c08-252a-4471-8644-bb5ff32d4ba0`, Cognitive Services
OpenAI User `5e0bd9bd-7b93-4f28-af87-19fc36ad61bd`, Foundry User (formerly Azure AI User) `53ca6127-db72-4b80-b1b0-d745d6d5456d`,
AcrPull `7f951dda-4ed3-4680-a7ca-43fe172d538d`, AcrPush `8311e382-0749-4cb8-b61a-304f252e45ec`, Azure Event Hubs Data Sender
`2b629674-e913-4c01-ae53-ef4638d8f975`, Azure Event Hubs Data Receiver `a638d3c7-ab3a-418d-83e6-5f17a39d4fde`, Monitoring Metrics
Publisher `3913510d-42f4-4e42-8a64-420c390055eb`, AzureML Data Scientist `f6c7c914-8db3-469d-8ca1-694a8f32e121`.

## 2. Federated credentials (exact subjects)

Issuer `https://token.actions.githubusercontent.com`, audience `api://AzureADTokenExchange`.

| Workflow / job | GitHub context | Subject that must exist on the app |
|---|---|---|
| `infra.yml` what-if (pull request, no environment) | PR from a branch of the same repo | `repo:<org>/<repo>:pull_request` (dev app) |
| `infra.yml` deploy, `apps.yml`, `ml-train.yml` | `environment: dev` | `repo:<org>/<repo>:environment:dev` |
| same, prod | `environment: prod` | `repo:<org>/<repo>:environment:prod` |
| `ml-release.yml` | `environment: model-release` | `repo:<org>/<repo>:environment:model-release` (add it to the app you choose) |
| (not used) branch-based | `ref:refs/heads/main` | `repo:<org>/<repo>:ref:refs/heads/main` — avoid: an environment gives approvals |

Add the model-release subject to the prod app if you reuse it:

```bash
az ad app federated-credential create --id <prod-app-id> --parameters '{
  "name": "gh-env-model-release", "issuer": "https://token.actions.githubusercontent.com",
  "subject": "repo:<org>/<repo>:environment:model-release", "audiences": ["api://AzureADTokenExchange"] }'
```

If the organisation **customised the OIDC subject claim** (`gh api /repos/<org>/<repo>/actions/oidc/customization/sub`),
the subjects above change accordingly; a mismatch shows up as `AADSTS700213` / `AADSTS70021` in the login step.

## 3. GitHub configuration

Environments: `dev` (no reviewers), `prod` (required reviewers: platform + product owner; deployment branch `main`),
`model-release` (required reviewers: quality engineering + ML lead).

Variables (Settings → Environments → *env* → Variables). They are identifiers, not secrets.

| Variable | dev | prod | Used by |
|---|---|---|---|
| `AZURE_CLIENT_ID`, `AZURE_TENANT_ID`, `AZURE_SUBSCRIPTION_ID`, `AZURE_RESOURCE_GROUP` | ✔ | ✔ | all deploy jobs |
| `PG_DEPLOY_PRINCIPAL_ID` (object ID of the deploy SP) | ✔ | ✔ | AcrPush + search seeding roles |
| `PG_BASE_IMAGE`, `PG_PLACEHOLDER_IMAGE` (ACR copies) | ✔ | ✔ | apps, infra |
| `PG_ACR_AGENT_POOL` | – | if ACR is private | apps |
| `PG_HUB_DNS_ZONE_IDS` (JSON) | – | ✔ | infra |
| `PG_CHAT_MODEL_NAME`, `PG_CHAT_MODEL_VERSION`, `PG_EMBED_MODEL_NAME`, `PG_EMBED_MODEL_VERSION` (+ `*_DEPLOYMENT_TYPE`, `*_CAPACITY`) | ✔ | ✔ | infra (model deployments) |
| `PG_POSTGRES_ADMIN_OBJECT_ID`, `PG_POSTGRES_ADMIN_NAME` | ✔ | ✔ | infra |
| `PG_DEPLOY_*` toggles, `PG_MCP_AUTH_CLIENT_ID`, `PG_APIM_PUBLISHER_EMAIL`, `PG_MONITORING_PNA`, `PG_TAG_*` | optional | optional | infra |
| `AZURE_ML_WORKSPACE_NAME` | ✔ | ✔ | ml-train, ml-release |
| `PIP_INDEX_URL` (repository variable) | optional | optional | ci |

Repository-level variables `AZURE_CLIENT_ID` etc. = the **dev** identity (used by the PR what-if job, which has no environment).
Fork pull requests never get an OIDC token: the what-if job is skipped for them.

## 4. Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| `AADSTS700213: No matching federated identity record found` | subject mismatch (environment name, repo rename, customised claim) | compare the subject in the error with §2 |
| `Error: Unable to get ACTIONS_ID_TOKEN_REQUEST_URL` | job lacks `id-token: write` | add it to that job's `permissions` |
| `AuthorizationFailed … roleAssignments/write` | RBAC Administrator condition does not include a role the template assigns | add the GUID to the condition (only built-in data roles) |
| `RequestDisallowedByPolicy` | Azure Policy | see the pre-flight checklist §6 and the parameter for that policy |
| PR comment step fails with 403 | workflow permissions read-only for `GITHUB_TOKEN` | the job sets `pull-requests: write`; check the org setting |

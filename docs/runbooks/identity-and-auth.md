# Identity and authentication of the PanelGuard services

Who is calling, and how each service finds out. Read this before the first deployment and before you change ingress,
networking or the app registration.

## One hook for every service

The four HTTP services — inference (`pg_inference.app`), review console (`pg_console.app`), knowledge API
(`pg_rag.api`) and investigation API (`pg_agents.api`) — all resolve the caller with one function:
`pg_common.entra.resolve_principal(headers)`. It returns a `Principal` (id, roles, groups, site, kind) or nothing. Nothing
means HTTP 401. What the caller may do is then decided in code by `pg_common.authz` (audited), never by the hook.

The mode comes from the environment variable `PG_AUTH_MODE`:

| Mode | Where | Who the caller is |
|---|---|---|
| `dev-header` | laptop, classroom (`PG_ENV=dev`) | header `X-PG-Principal: <id>` looked up in the reference people (`op.asha`, `mp.vikram`, …). Anyone can type a header, so it is honoured only when `PG_ENV=dev`. The Easy Auth headers are ignored in this mode. |
| `easy-auth` | Azure Container Apps, App Service, Functions with built-in authentication | the `X-MS-CLIENT-PRINCIPAL` header that the platform injects after it validated the Microsoft Entra ID token. The dev header is ignored in this mode. (`entra` is accepted as an older name.) |
| `service` | edge cluster / IoT Edge (`pg-inference`) | always the service identity named in `PG_SERVICE_PRINCIPAL` (must be of kind `service`, e.g. `svc.inference`) |
| `none` | anywhere authentication is not set up | nobody: every protected call gets 401 |

Default when `PG_AUTH_MODE` is not set: `dev-header` if `PG_ENV=dev`, otherwise `easy-auth`. An unknown value behaves
like `none`. The Bicep templates and edge manifests always set `PG_AUTH_MODE` explicitly, so the default never decides
anything in a deployment, and `PG_ENV` is never `dev` in Azure (the dev environment uses `azure-dev`).

## How Easy Auth claims become a Principal

Built-in authentication passes the token's claims as base64-encoded JSON: `{"auth_typ", "name_typ", "role_typ",
"claims": [{"typ", "val"}, …]}`, plus `X-MS-CLIENT-PRINCIPAL-ID` and `X-MS-CLIENT-PRINCIPAL-NAME`. The mapping:

| Principal field | Taken from | Notes |
|---|---|---|
| `id` | object id claim (`http://schemas.microsoft.com/identity/claims/objectidentifier` or `oid`), else `X-MS-CLIENT-PRINCIPAL-ID` | no id → no principal (401) |
| `roles` | claims of type `role_typ` (Entra: `roles`) | only exact `Role` values count: `operator`, `quality_engineer`, `ml_engineer`, `maintenance_planner`, `auditor`, `admin`, `service`, `agent`. Unknown role strings are dropped, never guessed. No role → a principal with no roles, and authz denies everything. |
| `groups` | `groups` claims (group object ids) | mapped to the ACL group names used by the documents (`all-employees`, `quality-engineering`, `maintenance`, `supplier-quality`) with `PG_GROUP_MAP`, a JSON object `{"<group object id>": "<group name>"}`. Ids without a mapping are kept as they are; they match no document ACL. A broken map grants nothing. |
| `kind` | `idtyp` = `app`, or no delegated scope (`scp`) and no user claims → `service`; role `agent` → `agent`; else `user` | an agent identity can never hold more than read + propose (`authz.AGENT_ALLOWED`) |
| `site` | claim `site` / `pg_site` / directory extension `extension_<appid>_site` (or the claim named in `PG_SITE_CLAIM`), else `PG_DEFAULT_SITE` | no site at all = no site restriction. For a single-site deployment set `PG_DEFAULT_SITE=PUNE-01`. |

A malformed header (bad base64, bad JSON, wrong shape, larger than 32 KB) gives no principal and therefore 401. It never
raises an exception.

## The trust assumption (read this twice)

`easy-auth` does not validate a token in the application. The headers are trustworthy only because:

1. the platform sets them and does not let external requests set them, and
2. **every request reaches the container through the platform's authentication layer.**

So the container must not be reachable by any other route: no additional exposed TCP ports (built-in authentication
protects only the main HTTP ingress port), no second ingress, no public IP on a node or VM, no port-forwarding, no
sidecar that listens on another port. Anyone who can reach the container directly can forge `X-MS-CLIENT-PRINCIPAL` and
become any identity. Keep `allowInsecure: false` on the ingress (the templates do).

Calls between apps inside the Container Apps environment reach the target through its ingress, so expect them to need
a token too (a managed identity token for the target's audience). Verify this in the dev environment before you rely
on it.

## Where there is no built-in authentication

* **Edge cluster (Azure Arc-enabled Kubernetes / AKS Edge Essentials) and IoT Edge.** `pg-inference` (and its shadow) run
  with `PG_AUTH_MODE=service` and `PG_SERVICE_PRINCIPAL=svc.inference`. Kubernetes NetworkPolicy
  (`infra/edge/k8s/base/networkpolicy.yaml`) admits only the line integration (Azure IoT Operations namespace) and the
  local console, and there is no external ingress to inference. Every call gets only the `service` role: submit and
  read inspections. Model activation and rollback through the HTTP admin endpoints are refused there; model changes go
  through GitOps (a reviewed pull request), see `infra/edge/README.md`. Where the site's OT security rules ask for it,
  add mutual TLS between the line integration and inference (service mesh).
* **Edge console.** It has no authentication layer yet, so the line overlays run it with `PG_AUTH_MODE=none` (every call
  401). Before operators use it on the line, put an Entra-validating reverse proxy in front of it, or validate the JWT
  in-process and install the resolver with `pg_inference.auth.set_principal_resolver()`.
* **Any other host** (plain VM, Kubernetes in the cloud): validate the JWT in-process against the tenant's signing keys
  (JWKS: issuer, audience, signature, expiry, then the same claim mapping with
  `pg_common.entra.principal_from_client_principal` or `pg_mcp.server.principal_from_claims`), or put Azure API
  Management in front with `validate-azure-ad-token` and keep the backend private. Never run `easy-auth` there.

## What the Azure deployment sets up

`infra/modules/containerapps.bicep` adds a `Microsoft.App/containerApps/authConfigs` resource (`current`) to every
container app when `enableBuiltInAuth` is true and `appAuthClientId` is given:

* Microsoft Entra ID provider, `clientId` = `appAuthClientId`, `openIdIssuer` = the tenant's v2.0 issuer
  (`appAuthOpenIdIssuer` overrides it), `allowedAudiences` = `api://<client id>` and `<client id>`
  (`appAuthAllowedAudiences` overrides it).
* Unauthenticated requests → **401** (`Return401`). Only `/healthz` (liveness, no data) is excluded.
* No client secret, no token store: the APIs accept bearer tokens only. Interactive browser sign-in to the console needs
  an additional decision (see `docs/KNOWN_LIMITATIONS.md`).
* The apps get `PG_AUTH_MODE=easy-auth`. Without a client id, or with `enableBuiltInAuth=false`, they get
  `PG_AUTH_MODE=none` and refuse every caller (fail safe) — they never fall back to the dev header.

The prod parameter file turns it on by default (`PG_ENABLE_BUILT_IN_AUTH`, default `true`); the dev parameter file turns
it off by default. Set `PG_APP_AUTH_CLIENT_ID` (and optionally `PG_APP_AUTH_ISSUER`) as GitHub environment variables.

The MCP function app (`deployFunctionsMcp`) has its own built-in authentication (`mcpAuthClientId`). The MCP server can
read the same header when started with `python -m pg_mcp --http :8000 --easy-auth`.

## App registration (security team)

1. Register one application, e.g. `panelguard-api`. Expose an API: Application ID URI `api://<client id>`.
2. App roles (allowed member types as shown):

   | Value | Member types | Who |
   |---|---|---|
   | `operator` | Users/Groups | station operators |
   | `quality_engineer` | Users/Groups | quality engineers (criteria, labels, release sign-off) |
   | `ml_engineer` | Users/Groups | ML engineers |
   | `maintenance_planner` | Users/Groups | planners who approve work orders |
   | `auditor` | Users/Groups | read-only audit |
   | `admin` | Users/Groups | platform admins (keep this group tiny) |
   | `service` | Applications | workload identities (e.g. the line integration) |
   | `agent` | Applications | the investigation agent's managed identity |

   The values must match `pg_common.schemas.Role` exactly (lower case, underscores). Anything else is ignored.
3. **Who assigns:** the application owner in the business (for example the quality manager for `quality_engineer`) asks;
   the identity team assigns **groups** (not single users) to roles in Enterprise applications → the app → Users and
   groups. Application roles for managed identities are assigned with Microsoft Graph (`appRoleAssignments`), see
   `docs/runbooks/deploy-azure.md` step 2. Review the assignments every quarter.
4. Token configuration → add the **groups** claim (security groups, emit as group IDs) for access tokens. If users are in
   many groups, prefer "groups assigned to the application" so the token does not overflow (overage tokens carry no
   `groups` claim, and the user then sees no restricted documents). Fill `PG_GROUP_MAP` with the object ids of the four
   document groups.
5. Optional: a directory extension or claim for the site (`extension_<appid>_site`), or set `PG_DEFAULT_SITE`.
6. Audience: clients request tokens for `api://<client id>/.default` (applications) or a delegated scope you define
   (users). The audience in the token must be one of `allowedAudiences`.

## Checks after deployment

| Check | Expect |
|---|---|
| `curl -i https://<app fqdn>/v1/ask -d '{}'` without a token | 401 from the platform |
| `curl -i -H "X-PG-Principal: mp.vikram" https://<app fqdn>/v1/ask …` | 401 (the dev header is ignored) |
| a token for a user with no app role | 403 from the app (authz), audit record `deny` |
| an operator calling `POST /v1/investigations/<id>:approve` | 403 (`workorder.approve` denied) |
| `az containerapp show -n pg-rag-api -g <rg> --query "properties.template.containers[0].env[?name=='PG_AUTH_MODE']"` | `easy-auth` |

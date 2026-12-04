---
applyTo: "infra/**/*.bicep,infra/**/*.bicepparam,infra/**/*.json"
description: "Bicep rules for PanelGuard: native resources, keyless, private-ready, tagged, lint-clean"
---
# Bicep in PanelGuard
* Native resource declarations only. Do **not** use `br/public:` or any registry module: the template must build in a
  locked-down network.
* Every resource that supports tags gets `tags: tags` (the mandatory `tags` parameter, merged in `main.bicep`).
* Keyless: set `disableLocalAuth: true` / `allowSharedKeyAccess: false` / `adminUserEnabled: false` where the service supports it.
  Never output keys, connection strings or SAS tokens; never call `listKeys()` / `listSecrets()`.
* Network: every data-plane service takes `publicNetworkAccess` (default `Disabled`) and gets a private endpoint in
  `main.bicep` when `enablePrivateNetworking` is true. Private DNS zones can be hub-owned (`existingPrivateDnsZoneIds`).
* Role assignments: built-in role GUIDs via `subscriptionResourceId('Microsoft.Authorization/roleDefinitions', '<guid>')`,
  narrowest scope (container, hub, service), `principalType: 'ServicePrincipal'`, name = `guid(scope, stable key, role)`.
  Comment the role name next to each GUID.
* Model names, versions, SKUs and capacities are parameters (client decisions); never hard-code a model.
* Use recent stable API versions; the `use-recent-api-versions` linter rule is on.
* Before you finish: `az bicep build --file infra/main.bicep`, `az bicep lint --file infra/main.bicep`, and
  `az bicep build-params` for both parameter files must show no errors and no warnings. Then `pytest tests/infra -q`.

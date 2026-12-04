"""Bicep: compiles, lints clean, keyless, tagged, private by default in prod."""
from __future__ import annotations

import json
import re
import subprocess

import pytest
from infra_testutil import INFRA, ROOT, load_yaml, tool

BICEP = tool("bicep")
needs_bicep = pytest.mark.skipif(BICEP is None, reason="bicep CLI not on PATH (set BICEP_PATH or run `az bicep install`)")

# Built-in role definition IDs, verified on Microsoft Learn (Azure built-in roles) on 2026-12-02.
VERIFIED_ROLE_IDS = {
    "ba92f5b4-2d11-453d-a403-e96b0029c9fe": "Storage Blob Data Contributor",
    "2a2b9908-6ea1-4ae2-8e65-a410df84e7d1": "Storage Blob Data Reader",
    "b7e6dc6d-f1e8-4753-8033-0f276bb0955b": "Storage Blob Data Owner",
    "974c5e8b-45b9-4653-ba55-5f855dd0fb88": "Storage Queue Data Contributor",
    "0a9a7e1f-b9d0-4cc4-a60d-0319b160aaa3": "Storage Table Data Contributor",
    "1407120a-92aa-4202-b7e9-c0e197c71c8f": "Search Index Data Reader",
    "8ebe5a00-799e-43f5-93ac-243d3dce84a7": "Search Index Data Contributor",
    "7ca78c08-252a-4471-8644-bb5ff32d4ba0": "Search Service Contributor",
    "5e0bd9bd-7b93-4f28-af87-19fc36ad61bd": "Cognitive Services OpenAI User",
    "53ca6127-db72-4b80-b1b0-d745d6d5456d": "Foundry User (formerly Azure AI User)",
    "7f951dda-4ed3-4680-a7ca-43fe172d538d": "AcrPull",
    "8311e382-0749-4cb8-b61a-304f252e45ec": "AcrPush",
    "2b629674-e913-4c01-ae53-ef4638d8f975": "Azure Event Hubs Data Sender",
    "a638d3c7-ab3a-418d-83e6-5f17a39d4fde": "Azure Event Hubs Data Receiver",
    "3913510d-42f4-4e42-8a64-420c390055eb": "Monitoring Metrics Publisher",
    "f6c7c914-8db3-469d-8ca1-694a8f32e121": "AzureML Data Scientist",
}
GUID = re.compile(r"'([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})'")

# Resource types that cannot carry tags (or are not real resources).
UNTAGGABLE_PREFIXES = ("Microsoft.Authorization/", "Microsoft.Resources/deployments", "Microsoft.Insights/diagnosticSettings")


def _run(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run([BICEP, *args], cwd=INFRA, capture_output=True, text=True, timeout=180)


@pytest.fixture(scope="module")
def main_build(tmp_path_factory):
    out = tmp_path_factory.mktemp("bicep") / "main.json"
    proc = _run("build", "main.bicep", "--outfile", str(out))
    return proc, (json.loads(out.read_text()) if out.exists() else None)


def _param_values(name: str) -> dict:
    proc = _run("build-params", name, "--stdout")
    assert proc.returncode == 0, proc.stderr
    payload = json.loads(proc.stdout)
    return {k: v.get("value") for k, v in json.loads(payload["parametersJson"])["parameters"].items()}


def _walk_resources(template: dict, path: str = "main"):
    """Yield (path, symbolic name, resource) for every resource, recursing into nested module templates."""
    res = template.get("resources", {})
    items = res.items() if isinstance(res, dict) else enumerate(res)
    for name, r in items:
        yield path, name, r
        nested = r.get("properties", {}).get("template")
        if r.get("type") == "Microsoft.Resources/deployments" and nested:
            yield from _walk_resources(nested, f"{path}/{name}")


def _walk_outputs(template: dict, path: str = "main"):
    for name, o in (template.get("outputs") or {}).items():
        yield path, name, o
    for p, n, r in _walk_resources(template, path):
        nested = r.get("properties", {}).get("template")
        if r.get("type") == "Microsoft.Resources/deployments" and nested:
            for oname, o in (nested.get("outputs") or {}).items():
                yield f"{p}/{n}", oname, o


# ---------------------------------------------------------------- static checks (no bicep binary needed)

def test_no_registry_modules():
    for f in INFRA.rglob("*.bicep"):
        text = f.read_text()
        assert "br/public:" not in text and "br:" not in text, f"{f}: registry modules are not allowed (offline build)"


def test_role_guids_are_verified():
    for f in [INFRA / "modules" / "rbac.bicep", INFRA / "modules" / "functions-mcp.bicep"]:
        text = f.read_text()
        role_section = text[: re.search(r"^resource ", text, re.M).start()]  # GUIDs are declared in variables first
        guids = set(GUID.findall(role_section))
        assert guids, f"{f}: no role GUIDs found"
        unknown = guids - VERIFIED_ROLE_IDS.keys()
        assert not unknown, f"{f}: unverified role definition IDs {unknown}"


def test_bootstrap_condition_covers_every_assigned_role():
    script = (INFRA / "scripts" / "bootstrap-github-oidc.sh").read_text()
    for guid in VERIFIED_ROLE_IDS:
        assert guid in script, f"bootstrap RBAC-Administrator condition misses {VERIFIED_ROLE_IDS[guid]}"


def test_parameter_files_only_set_declared_params():
    declared = set(re.findall(r"^param (\w+)", (INFRA / "main.bicep").read_text(), re.M))
    for f in ["main.parameters.dev.bicepparam", "main.parameters.prod.bicepparam"]:
        used = set(re.findall(r"^param (\w+)", (INFRA / f).read_text(), re.M))
        assert used <= declared, f"{f}: unknown params {used - declared}"
        assert {"environmentName", "tags"} <= used, f"{f}: must set environmentName and tags"
    azd = json.loads((INFRA / "main.parameters.json").read_text())["parameters"]
    assert set(azd) <= declared, f"main.parameters.json: unknown params {set(azd) - declared}"


def test_azd_services_match_container_apps_and_dockerfiles():
    azure_yaml = load_yaml(ROOT / "azure.yaml")
    assert azure_yaml["infra"] == {"provider": "bicep", "path": "infra", "module": "main"}
    main = (INFRA / "main.bicep").read_text()
    for svc, cfg in azure_yaml["services"].items():
        assert cfg["host"] == "containerapp"
        assert (ROOT / cfg["docker"]["path"]).exists(), f"{svc}: Dockerfile missing"
        assert cfg["docker"].get("remoteBuild") is True, f"{svc}: build in ACR (no local Docker Hub pulls)"
        assert f"service: '{svc}'" in main, f"{svc}: no container app with azd-service-name '{svc}'"


def test_public_network_access_defaults_to_disabled_in_template():
    text = (INFRA / "main.bicep").read_text()
    assert re.search(r"param publicNetworkAccess string = 'Disabled'", text)


# ---------------------------------------------------------------- compiled checks

@needs_bicep
def test_main_builds_with_no_errors_or_warnings(main_build):
    proc, template = main_build
    assert proc.returncode == 0, proc.stderr
    assert template is not None
    diags = [line for line in proc.stderr.splitlines() if ": Error " in line or ": Warning " in line]
    assert not diags, "bicep build diagnostics:\n" + "\n".join(diags)


@needs_bicep
def test_main_lints_clean():
    proc = _run("lint", "main.bicep")
    assert proc.returncode == 0, proc.stdout + proc.stderr
    diags = [line for line in (proc.stdout + proc.stderr).splitlines() if ": Error " in line or ": Warning " in line]
    assert not diags, "bicep lint diagnostics:\n" + "\n".join(diags)


@needs_bicep
def test_no_secret_outputs_or_list_keys(main_build):
    _, template = main_build
    raw = json.dumps(template)
    assert "listKeys" not in raw and "listSecrets" not in raw and "listCredentials" not in raw
    bad_name = re.compile(r"connectionstring|secret|password|key$|keys$|sas", re.I)
    for where, name, out in _walk_outputs(template):
        assert not bad_name.search(name), f"{where}: output '{name}' looks like a secret"
        value = json.dumps(out.get("value", ""))
        assert "ConnectionString" not in value, f"{where}: output '{name}' exposes a connection string"


@needs_bicep
def test_every_taggable_resource_has_tags(main_build):
    _, template = main_build
    missing = []
    for where, name, r in _walk_resources(template):
        rtype = r.get("type", "")
        if r.get("existing") or rtype.startswith(UNTAGGABLE_PREFIXES):
            continue
        if rtype.count("/") != 1:  # child resources (containers, subnets, deployments of models, ...) mostly cannot be tagged
            continue
        if "tags" not in r:
            missing.append(f"{where}/{name} ({rtype})")
    assert not missing, "resources without tags: " + ", ".join(missing)


@needs_bicep
def test_param_files_build_and_prod_is_private():
    dev = _param_values("main.parameters.dev.bicepparam")
    prod = _param_values("main.parameters.prod.bicepparam")
    assert dev["environmentName"] and isinstance(dev["tags"], dict)
    assert prod["publicNetworkAccess"] == "Disabled"
    assert prod["enablePrivateNetworking"] is True
    assert prod["mlManagedNetworkIsolation"] == "AllowOnlyApprovedOutbound"
    assert prod["modelDeployments"] == [] or all(d["modelName"] for d in prod["modelDeployments"])
    for k, v in prod.items():
        if k.lower().endswith("publicnetworkaccess") and k != "monitoringPublicNetworkAccess":
            assert v == "Disabled", f"prod {k} must be Disabled"


@needs_bicep
def test_keyless_settings_in_compiled_template(main_build):
    _, template = main_build
    seen = {}
    for _, _, r in _walk_resources(template):
        t, props = r.get("type"), r.get("properties", {})
        if t == "Microsoft.Storage/storageAccounts":
            seen.setdefault(t, []).append(props.get("allowSharedKeyAccess"))
        elif t in ("Microsoft.CognitiveServices/accounts", "Microsoft.Search/searchServices", "Microsoft.EventHub/namespaces"):
            seen.setdefault(t, []).append(props.get("disableLocalAuth"))
        elif t == "Microsoft.ContainerRegistry/registries":
            seen.setdefault(t, []).append(not props.get("adminUserEnabled"))
        elif t == "Microsoft.KeyVault/vaults":
            seen.setdefault(t, []).append(props.get("enableRbacAuthorization") and props.get("enablePurgeProtection"))
        elif t == "Microsoft.DBforPostgreSQL/flexibleServers":
            seen.setdefault(t, []).append(props.get("authConfig", {}).get("passwordAuth") == "Disabled")
    assert seen.get("Microsoft.Storage/storageAccounts") == [False, False, False]  # data lake, AML, Functions host
    for t, flags in seen.items():
        if t != "Microsoft.Storage/storageAccounts":
            assert all(f is True for f in flags), f"{t}: local auth not disabled"
    assert len(seen) == 7  # KV, storage, ACR, Postgres, Search, Foundry, Event Hubs

"""GitHub Actions invariants: OIDC only, least-privilege permissions, pinned actions, concurrency."""
from __future__ import annotations

import re
import subprocess
import sys

import pytest
from infra_testutil import GITHUB, ROOT, load_yaml, load_yaml_all, tool

WORKFLOWS = sorted((GITHUB / "workflows").glob("*.yml"))
DEPLOYING = {"infra.yml", "apps.yml", "ml-train.yml", "ml-release.yml"}
EXPECTED = {"ci.yml", "infra.yml", "apps.yml", "ml-train.yml", "ml-release.yml", "copilot-setup-steps.yml"}
USES = re.compile(r"^[\w.-]+/[\w./-]+@(v\d+(\.\d+){0,2}|[0-9a-f]{40})$")


def _steps(job: dict) -> list[dict]:
    return job.get("steps", []) or []


def test_expected_workflows_exist():
    assert EXPECTED <= {p.name for p in WORKFLOWS}


@pytest.mark.parametrize("wf", WORKFLOWS, ids=lambda p: p.name)
def test_workflow_parses_and_has_triggers(wf):
    doc = load_yaml(wf)
    assert "on" in doc and doc["jobs"], f"{wf.name}: needs triggers and jobs"


@pytest.mark.parametrize("wf", WORKFLOWS, ids=lambda p: p.name)
def test_every_job_declares_permissions(wf):
    doc = load_yaml(wf)
    for name, job in doc["jobs"].items():
        assert "permissions" in job, f"{wf.name}:{name} has no job-level permissions"
        perms = job["permissions"]
        assert isinstance(perms, dict) and "write-all" not in str(perms)


@pytest.mark.parametrize("wf", WORKFLOWS, ids=lambda p: p.name)
def test_no_long_lived_cloud_secrets(wf):
    text = wf.read_text()
    secrets = set(re.findall(r"secrets\.(\w+)", text))
    assert not secrets, f"{wf.name}: references secrets {secrets}; use OIDC + variables"
    assert "creds:" not in text and "client-secret" not in text.lower()


@pytest.mark.parametrize("wf", WORKFLOWS, ids=lambda p: p.name)
def test_azure_login_uses_oidc_inputs(wf):
    doc = load_yaml(wf)
    for name, job in doc["jobs"].items():
        logins = [s for s in _steps(job) if str(s.get("uses", "")).lower().startswith("azure/login@")]
        for s in logins:
            w = s.get("with", {})
            for k in ("client-id", "tenant-id", "subscription-id"):
                assert k in w and str(w[k]).startswith("${{ vars."), f"{wf.name}:{name}: azure/login {k} must come from vars"
            assert "creds" not in w
        if logins:
            assert job["permissions"].get("id-token") == "write", f"{wf.name}:{name}: azure/login needs id-token: write"


@pytest.mark.parametrize("wf", WORKFLOWS, ids=lambda p: p.name)
def test_actions_are_pinned(wf):
    doc = load_yaml(wf)
    for name, job in doc["jobs"].items():
        for s in _steps(job):
            if "uses" in s:
                assert USES.match(s["uses"]), f"{wf.name}:{name}: '{s['uses']}' must be pinned to a major version or SHA"


@pytest.mark.parametrize("wf", [w for w in WORKFLOWS if w.name in DEPLOYING], ids=lambda p: p.name)
def test_deploying_workflows_use_environments_and_concurrency(wf):
    doc = load_yaml(wf)
    assert "concurrency" in doc, f"{wf.name}: needs a concurrency group"
    assert doc.get("permissions") == {"contents": "read"}, f"{wf.name}: workflow default must be contents: read"
    for name, job in doc["jobs"].items():
        uses_azure = any(str(s.get("uses", "")).startswith("azure/login@") for s in _steps(job))
        if uses_azure and name != "what-if":  # the PR what-if job uses the pull_request OIDC subject on purpose
            assert "environment" in job, f"{wf.name}:{name}: a job that logs in to Azure needs a GitHub environment"


def test_copilot_setup_steps_contract():
    doc = load_yaml(GITHUB / "workflows" / "copilot-setup-steps.yml")
    assert list(doc["jobs"]) == ["copilot-setup-steps"]
    job = doc["jobs"]["copilot-setup-steps"]
    allowed = {"steps", "permissions", "runs-on", "services", "snapshot", "timeout-minutes"}
    assert set(job) <= allowed, f"keys Copilot ignores: {set(job) - allowed}"
    assert job.get("timeout-minutes", 0) <= 59


def test_supporting_github_files():
    for f in ["copilot-instructions.md", "CODEOWNERS", "dependabot.yml", "pull_request_template.md"]:
        assert (GITHUB / f).exists(), f
    dep = load_yaml(GITHUB / "dependabot.yml")
    assert {u["package-ecosystem"] for u in dep["updates"]} >= {"github-actions", "pip", "docker"}


def test_all_owned_yaml_is_well_formed():
    files = [ROOT / "azure.yaml", *GITHUB.rglob("*.yml"), *GITHUB.rglob("*.yaml"), *(ROOT / "infra" / "edge").rglob("*.yaml")]
    files += list((ROOT / "ml").rglob("*.yml")) + list((ROOT / "ml").rglob("*.yaml"))
    for f in files:
        load_yaml_all(f)  # raises on malformed YAML


def test_yamllint_clean():
    pytest.importorskip("yamllint")
    targets = [str(p) for p in [GITHUB / "workflows", GITHUB / "dependabot.yml", ROOT / "infra" / "edge", ROOT / "azure.yaml"]]
    proc = subprocess.run(
        [sys.executable, "-m", "yamllint", "-f", "parsable", "-c", str(GITHUB / "linters" / ".yamllint.yaml"), *targets],
        capture_output=True, text=True, timeout=60, cwd=ROOT,
    )
    errors = [line for line in proc.stdout.splitlines() if "[error]" in line]
    assert not errors, "\n".join(errors)


@pytest.mark.skipif(tool("actionlint") is None, reason="actionlint not on PATH")
def test_actionlint_clean():
    if not (ROOT / ".git").exists():
        pytest.skip("actionlint needs a Git checkout to find the workflows (this copy has no .git folder)")
    proc = subprocess.run([tool("actionlint"), "-no-color"], capture_output=True, text=True, timeout=60, cwd=ROOT)
    assert proc.returncode == 0, proc.stdout + proc.stderr

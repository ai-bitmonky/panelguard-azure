"""GitHub Copilot workspace files exist with the documented front matter."""
from __future__ import annotations

import json

import pytest
from infra_testutil import GITHUB, ROOT, front_matter

INSTRUCTIONS = ["python", "bicep", "tests", "workflows", "labs"]
PROMPTS = ["review-before-run", "explain-snippet", "write-tests", "adr", "threat-model"]
AGENTS = ["reviewer", "infra"]


def test_repo_instructions_cover_the_rules():
    text = (GITHUB / "copilot-instructions.md").read_text()
    for must in ["pg_common.schemas", "NO_VERDICT", "pg_common.authz", "DefaultAzureCredential", "offline",
                 "File access", "Network calls", "Dependencies", "Permissions"]:
        assert must in text, must


@pytest.mark.parametrize("name", INSTRUCTIONS)
def test_path_instructions_have_apply_to(name):
    fm = front_matter(GITHUB / "instructions" / f"{name}.instructions.md")
    assert fm.get("applyTo"), name


@pytest.mark.parametrize("name", PROMPTS)
def test_prompt_files(name):
    fm = front_matter(GITHUB / "prompts" / f"{name}.prompt.md")
    assert fm.get("description") and fm.get("name") == name
    assert fm.get("agent") in {"ask", "agent", "plan"}


@pytest.mark.parametrize("name", AGENTS)
def test_custom_agents(name):
    fm = front_matter(GITHUB / "agents" / f"{name}.agent.md")
    assert fm.get("description") and isinstance(fm.get("tools"), list)


def test_reviewer_agent_is_read_only():
    fm = front_matter(GITHUB / "agents" / "reviewer.agent.md")
    assert set(fm["tools"]) <= {"read", "search"}


def test_vscode_and_devcontainer():
    ext = json.loads((ROOT / ".vscode" / "extensions.json").read_text())["recommendations"]
    for e in ["ms-python.python", "charliermarsh.ruff", "ms-azuretools.vscode-bicep", "github.copilot-chat",
              "github.vscode-github-actions", "bierner.markdown-mermaid"]:
        assert e in ext, e
    json.loads((ROOT / ".vscode" / "settings.json").read_text())
    dc = json.loads((ROOT / ".devcontainer" / "devcontainer.json").read_text())
    assert "3.12" in dc["image"]
    assert any("azure-cli" in f for f in dc["features"]) and any("azd" in f for f in dc["features"])
    assert "requirements/dev.txt" in dc["postCreateCommand"]


def test_runbooks_exist():
    rb = ROOT / "docs" / "runbooks"
    for f in ["azure-preflight-checklist.md", "deploy-azure.md", "release-and-rollback.md", "incident-playbook.md",
              "cost-notes.md", "classroom-environment.md", "github-oidc-setup.md", "copilot-in-the-classroom.md"]:
        assert (rb / f).stat().st_size > 1000, f

"""Dockerfiles: overridable Microsoft base image, non-root, healthcheck, pinned requirements, no secrets."""
from __future__ import annotations

import re
import subprocess

import pytest
from infra_testutil import ROOT, tool

SERVICES = ["inference", "console", "rag", "agents", "mcp"]


@pytest.mark.parametrize("svc", SERVICES)
def test_dockerfile_contract(svc):
    text = (ROOT / "docker" / f"Dockerfile.{svc}").read_text()
    lines = [line for line in text.splitlines() if line and not line.startswith("#")]
    assert lines[0].startswith("ARG BASE_IMAGE=mcr.microsoft.com/"), "first instruction: ARG BASE_IMAGE (Microsoft-hosted default)"
    assert "FROM ${BASE_IMAGE}" in text
    users = re.findall(r"^USER (\S+)", text, re.M)
    assert users and users[-1].split(":")[0] not in ("root", "0"), "must end as a non-root user"
    assert "HEALTHCHECK" in text
    assert re.search(rf"-r docker/requirements/{svc}\.txt", text)
    assert not re.search(r"^(ENV|ARG)\s+\S*(SECRET|PASSWORD|TOKEN|API_KEY|ACCOUNT_KEY)", text, re.M | re.I)


@pytest.mark.parametrize("svc", SERVICES)
def test_requirements_are_pinned(svc):
    req = ROOT / "docker" / "requirements" / f"{svc}.txt"
    for line in req.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("-r "):
            assert (req.parent / line[3:]).resolve().exists(), f"{req}: {line} not found"
            continue
        assert "==" in line, f"{req}: '{line}' is not pinned"


def test_dockerignore_excludes_secrets_and_state():
    text = (ROOT / ".dockerignore").read_text()
    for pattern in [".git", "**/.env", ".state", ".audit", "data/elpv"]:
        assert pattern in text


@pytest.mark.skipif(tool("hadolint") is None, reason="hadolint not on PATH")
def test_hadolint_clean():
    files = [str(ROOT / "docker" / f"Dockerfile.{s}") for s in SERVICES]
    proc = subprocess.run([tool("hadolint"), *files], capture_output=True, text=True, timeout=60)
    assert proc.returncode == 0, proc.stdout + proc.stderr

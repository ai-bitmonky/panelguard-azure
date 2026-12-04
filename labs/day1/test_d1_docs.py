"""Day 1 documentation checks: template copies in sync, links resolve, Mermaid blocks well-formed, lab README format."""
from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
DOC_DIRS = [ROOT / "labs" / "day1", ROOT / "labs" / "capstone", ROOT / "docs" / "adr", ROOT / "docs" / "architecture",
            ROOT / "docs" / "governance", ROOT / "docs" / "templates"]
MD_FILES = sorted(p for d in DOC_DIRS for p in d.rglob("*.md"))

TEMPLATE_SOURCES = {
    "problem_metric_sheet.md": "labs/day1/m1_problem_framing",
    "architecture_canvas.md": "labs/day1/m1_problem_framing",
    "adr_template.md": "labs/day1/m1_problem_framing",
    "task_type_decision.md": "labs/day1/m1_problem_framing",
    "component_contract.md": "labs/day1/m2_hybrid_design",
    "component_selection_matrix.md": "labs/day1/m2_hybrid_design",
    "escalation_logic.md": "labs/day1/m2_hybrid_design",
    "governance_matrix.md": "labs/day1/m3_governance",
    "failure_table.md": "labs/day1/m4_failure_scenarios",
    "release_rollback_owners.md": "labs/day1/m4_failure_scenarios",
    "new_variant_transfer.md": "labs/day1/m4_failure_scenarios",
    "improvement_dashboard_template.md": "labs/capstone",
    "transfer_plan_30_60_90.md": "labs/capstone",
    "handover_pack_checklist.md": "labs/capstone",
}

README_SECTIONS = ["Outcome", "90-minute plan", "Trainer demo with GitHub Copilot", "Participants repeat", "Expected output",
                   "One justified change", "Discussion and validation", "Lab output", "Azure mapping", "If it breaks"]
LABS = ["m1_problem_framing", "m2_hybrid_design", "m3_governance", "m4_failure_scenarios"]
PROMPTS = ["d1-m1-validate-request", "d1-m2-hybrid-decision", "d1-m3-rbac-decision", "d1-m4-failure-routing"]


def test_docs_found():
    assert len(MD_FILES) > 40


@pytest.mark.parametrize("name", sorted(TEMPLATE_SOURCES))
def test_template_copies_in_sync(name):
    src = ROOT / TEMPLATE_SOURCES[name] / name
    copy = ROOT / "docs" / "templates" / name
    assert copy.read_bytes() == src.read_bytes(), f"docs/templates/{name} differs from {src}"


LINK_RE = re.compile(r"\]\(([^)\s]+)\)")


@pytest.mark.parametrize("md", MD_FILES, ids=[str(p.relative_to(ROOT)) for p in MD_FILES])
def test_relative_links_resolve(md):
    text = md.read_text(encoding="utf-8")
    text = re.sub(r"```.*?```", "", text, flags=re.S)
    for target in LINK_RE.findall(text):
        if target.startswith(("http://", "https://", "#", "mailto:")):
            continue
        path = (md.parent / target.split("#", 1)[0]).resolve()
        assert path.exists(), f"{md.relative_to(ROOT)} links to missing {target}"


MERMAID_RE = re.compile(r"```mermaid\n(.*?)```", re.S)
DIAGRAM_TYPES = ("flowchart ", "sequenceDiagram", "stateDiagram-v2")


def _mermaid_blocks():
    for md in MD_FILES:
        for i, block in enumerate(MERMAID_RE.findall(md.read_text(encoding="utf-8"))):
            yield pytest.param(block, id=f"{md.relative_to(ROOT)}#{i}")


@pytest.mark.parametrize("block", list(_mermaid_blocks()))
def test_mermaid_block_well_formed(block):
    lines = [ln for ln in block.splitlines() if ln.strip()]
    assert lines[0].strip().startswith(DIAGRAM_TYPES)
    assert "\t" not in block
    assert len(lines) <= 40, "keep diagrams readable on a projector"
    for ln in lines:
        assert ln.count('"') % 2 == 0, f"unbalanced quotes: {ln}"
        bare = re.sub(r'"[^"]*"', "", ln)
        if lines[0].startswith("flowchart"):
            for a, b in ("[]", "()", "{}"):
                assert bare.count(a) == bare.count(b), f"unbalanced {a}{b}: {ln}"
        if lines[0].startswith("sequenceDiagram"):
            assert ";" not in ln, f"semicolon breaks sequence diagrams: {ln}"


def test_mermaid_present_in_every_architecture_page():
    for p in (ROOT / "docs" / "architecture").glob("*.md"):
        if p.name != "README.md":
            assert "```mermaid" in p.read_text(encoding="utf-8"), p.name


@pytest.mark.parametrize("lab", LABS)
def test_lab_readme_sections_in_order(lab):
    text = (HERE / lab / "README.md").read_text(encoding="utf-8")
    headings = [h.strip() for h in re.findall(r"^## (.+)$", text, flags=re.M)]
    positions = []
    for s in README_SECTIONS:
        match = [i for i, h in enumerate(headings) if h.startswith(s)]
        assert match, f"{lab}: missing section {s!r}"
        positions.append(match[0])
    assert positions == sorted(positions), f"{lab}: sections out of order"


@pytest.mark.parametrize("lab", LABS)
def test_lab_has_starter_with_gaps_and_solution(lab):
    starters = list((HERE / lab / "starter").glob("*.py"))
    assert starters
    for s in starters:
        text = s.read_text(encoding="utf-8")
        assert "TODO(lab)" in text and 'NotImplementedError("lab gap 1")' in text
        sol = HERE / lab / "solution" / s.name
        assert sol.exists() and "NotImplementedError(\"lab gap" not in sol.read_text(encoding="utf-8")


@pytest.mark.parametrize("name", PROMPTS)
def test_prompt_files(name):
    p = ROOT / ".github" / "prompts" / f"{name}.prompt.md"
    text = p.read_text(encoding="utf-8")
    front = text.split("---")[1]
    assert f"name: {name}" in front and "description:" in front and "agent: agent" in front
    assert "Do not run" in text


GOV_COLUMNS = "| Actor | Resource / action | Permission | Enforcement point | Owner | Audit evidence |"


def test_governance_matrix_columns_exact():
    for p in (HERE / "m3_governance" / "governance_matrix.md", ROOT / "docs" / "governance" / "governance-matrix.md"):
        assert GOV_COLUMNS in p.read_text(encoding="utf-8"), p


def test_governance_reference_covers_required_actors_and_resources():
    text = (ROOT / "docs" / "governance" / "governance-matrix.md").read_text(encoding="utf-8").lower()
    for actor in ("operator", "quality engineer", "ml engineer", "maintenance planner", "auditor", "inference service",
                  "investigation agent", "github actions deploy identity"):
        assert actor in text, actor
    for res in ("images", "inspection record", "labels", "datasets", "model registry", "criteria documents", "sqa-pv-007",
                "mcp tools", "work order", "prompts", "audit log"):
        assert res in text, res
    assert "a prompt instruction does not grant or enforce access" in text


def test_scenarios_file_one_per_line():
    raw = (HERE / "m4_failure_scenarios" / "scenarios.json").read_text(encoding="utf-8")
    data = json.loads(raw)
    lines = [ln for ln in raw.splitlines() if '"scenario":' in ln]
    assert len(lines) == len(data["scenarios"]) >= 15


def test_question_bank_has_twelve():
    text = (HERE / "m4_failure_scenarios" / "individual_questions.md").read_text(encoding="utf-8")
    assert len(re.findall(r"^\*\*\d+\. ", text, flags=re.M)) == 12


def test_adrs_complete():
    adrs = sorted((ROOT / "docs" / "adr").glob("ADR-00*.md"))
    assert [p.name[:7] for p in adrs] == [f"ADR-00{i}" for i in range(1, 9)]
    for p in adrs:
        text = p.read_text(encoding="utf-8")
        for s in ("## Context", "## Options", "## Decision", "## Rejected alternatives", "## Assumptions", "## Consequences"):
            assert s in text, f"{p.name}: {s}"
        assert "Review trigger" in text

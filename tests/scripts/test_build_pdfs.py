"""Unit tests for scripts/build_pdfs.py (no browser needed)."""
from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

_PATH = Path(__file__).resolve().parents[2] / "scripts" / "build_pdfs.py"
_spec = importlib.util.spec_from_file_location("build_pdfs", _PATH)
bp = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(bp)
BASE = "https://github.com/o/r/blob/main"


@pytest.mark.parametrize(("text", "slug"), [
    ("A. What you need", "a-what-you-need"),
    ("H.5 Deploy with the Azure CLI and Bicep (what-if first)", "h5-deploy-with-the-azure-cli-and-bicep-what-if-first"),
    ("Sign in and deploy with `azd`", "sign-in-and-deploy-with-azd"),
])
def test_github_slug(text, slug):
    assert bp.github_slug(text) == slug


def test_rewrite_link():
    assert bp.rewrite_link("#a-what-you-need", "PARTICIPANT_SETUP.md", BASE) == "#a-what-you-need"
    assert bp.rewrite_link("https://example.com/x", "README.md", BASE) == "https://example.com/x"
    assert bp.rewrite_link("SETUP.md", "README.md", BASE) == f"{BASE}/SETUP.md"
    assert bp.rewrite_link("../../PARTICIPANT_SETUP.md#e", "docs/runbooks/x.md", BASE) == f"{BASE}/PARTICIPANT_SETUP.md#e"
    assert bp.rewrite_link("x.md#part", "docs/x.md", BASE) == "#part"  # link to itself stays inside the PDF
    assert bp.rewrite_link("docs/runbooks/", "README.md", BASE) == "https://github.com/o/r/tree/main/docs/runbooks"


def test_selection_excludes_lab_data_and_generated_outputs():
    files = bp.markdown_files()
    assert "README.md" in files and "PARTICIPANT_SETUP.md" in files
    assert not any(f.startswith(("data/world/corpus/", "scripts/world_src/")) for f in files)
    assert not any("/out/" in f for f in files if f.startswith("labs/day4/"))


def test_render_html_has_title_ids_and_wrappable_table_code():
    md = "# Title here\n\n## Part one\n\n| a | b |\n|---|---|\n| `labs/day1/m1 -q` | x |\n\n```mermaid\ngraph LR; A-->B\n```\n"
    title, page = bp.render_html(md, "docs/x.md", BASE, None)
    assert title == "Title here"
    assert 'id="part-one"' in page
    assert "labs/<wbr>day1/<wbr>m1" in page and '<span class="nb">-q</span>' in page
    assert "Mermaid source" in page  # without mermaid.min.js the diagram source is printed


def test_source_hash_changes_with_content_and_style():
    a = bp.source_hash(b"x", BASE, True)
    assert a != bp.source_hash(b"y", BASE, True)
    assert a != bp.source_hash(b"x", BASE, False)

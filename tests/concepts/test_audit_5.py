"""Audit 5 (everything around the cards): page template, CDN pins, VS Code route, Copilot files, dev container, README.

Each test guards one class of defect that the audit found or checked. All tests are offline and take about 2 seconds.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
CONCEPTS = ROOT / "concepts"
TEMPLATE = (CONCEPTS / "_cards_template.html").read_text(encoding="utf-8")
CARDS = sorted(p for p in CONCEPTS.iterdir() if p.is_dir() and re.match(r"^\d\d_", p.name))


def _build_module():
    sys.path.insert(0, str(CONCEPTS))
    try:
        import build_cards  # noqa: PLC0415

        return build_cards
    finally:
        sys.path.remove(str(CONCEPTS))


def _front_matter(path: Path) -> dict[str, str]:
    text = path.read_text(encoding="utf-8")
    assert text.startswith("---\n"), f"{path.name}: no front matter"
    block = text.split("---\n", 2)[1]
    out = {}
    for line in block.splitlines():
        if line.strip():
            k, _, v = line.partition(":")
            out[k.strip()] = v.strip()
    return out


# ---- the browser page --------------------------------------------------------------------------------------------
def test_page_saves_at_once_when_closed_and_before_a_run():
    # The normal save waits 250 ms. An edit just before a reload or close was lost; a run that freezes the page
    # (endless loop on a page without a worker) lost the last edit.
    assert 'addEventListener("pagehide"' in TEMPLATE and "visibilitychange" in TEMPLATE
    for fn in ("function runChecks(", "function runProgram("):
        body = TEMPLATE[TEMPLATE.index(fn):]
        body = body[:body.index("setBusy(true")]
        assert "saveNow()" in body, fn


def test_page_has_a_skip_link_to_the_card():
    # Without it a keyboard user tabs through 60+ list entries before reaching the card.
    assert re.search(r'<body>\s*<a class="skip" id="skip"', TEMPLATE)
    assert '<h1 id="title" tabindex="-1">' in TEMPLATE
    assert '$("skip").addEventListener("click"' in TEMPLATE


def test_plain_text_box_is_not_a_keyboard_trap():
    i = TEMPLATE.index("function useFallback(")
    body = TEMPLATE[i:TEMPLATE.index("function loadMonaco(")]
    assert 'e.key === "Escape"' in body and 'ta.dataset.esc !== "1"' in body


def test_unknown_hash_does_not_jump_to_card_1():
    i = TEMPLATE.index('window.addEventListener("hashchange"')
    assert "CARDS.some(" in TEMPLATE[i:i + 300]


def _no_input_python() -> str:
    m = re.search(r'var NO_INPUT = "((?:[^"\\]|\\.)*)";', TEMPLATE)
    assert m, "NO_INPUT is missing"
    return json.loads('"' + m.group(1) + '"')


def test_input_gives_a_clear_message_on_the_page():
    # Pyodide has no stdin: input() raised "OSError: [Errno 29] I/O error" and logged errors in the console.
    assert "NO_INPUT + [" in TEMPLATE and "return NO_INPUT + [" in TEMPLATE
    import builtins

    saved = builtins.input
    try:
        exec(_no_input_python(), {})
        with pytest.raises(RuntimeError, match="input\\(\\) does not work on this page"):
            builtins.input("x? ")
    finally:
        builtins.input = saved


def test_card_check_driver_runs_in_cpython_like_on_the_page(tmp_path):
    # The page runs NO_INPUT + the check driver of the template. The same text must run in CPython for a card.
    m = re.search(r'var CHECK_DRIVER = NO_INPUT \+ \[(.*?)\]\.join\("\\n"\);', TEMPLATE, re.S)
    assert m
    lines = [json.loads('"' + s + '"') for s in re.findall(r'"((?:[^"\\]|\\.)*)"', m.group(1))]
    card = CARDS[0]
    driver = _no_input_python() + "\n".join(lines).replace("/card", str(card).replace("\\", "/"))
    code = "TARGET = 'solutions/solution.py'\n" + driver
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=60)
    assert out.returncode == 0, out.stderr
    res = json.loads(out.stdout.split("@@CHECKS@@")[1])
    assert res and all(r["status"] == "pass" for r in res)


# ---- CDN pins ----------------------------------------------------------------------------------------------------
def test_cdn_pins_are_exact_versions_and_match_the_readme():
    bc = _build_module()
    assert re.fullmatch(r"\d+\.\d+\.\d+", bc.MONACO_VERSION) and re.fullmatch(r"\d+\.\d+\.\d+", bc.PYODIDE_VERSION)
    assert bc.LIBS["monaco"]["base"] == f"https://cdn.jsdelivr.net/npm/monaco-editor@{bc.MONACO_VERSION}/min/"
    assert bc.LIBS["pyodide"]["cdn"] == f"https://cdn.jsdelivr.net/pyodide/v{bc.PYODIDE_VERSION}/full/"
    readme = (CONCEPTS / "README.md").read_text(encoding="utf-8")
    assert f"Pyodide {bc.PYODIDE_VERSION}" in readme
    # The page asks for these files below the two bases (seen in the browser run of the audit).
    assert 'base + "vs/loader.js"' in TEMPLATE and 'base + "pyodide.mjs"' in TEMPLATE
    assert "vs/base/worker/workerMain.js" in TEMPLATE


def test_cards_import_only_modules_of_the_pyodide_core():
    # Pyodide 314 has these in python_stdlib.zip or built in; numpy etc. would be a download from the CDN.
    allowed = {"collections", "decimal", "importlib", "inspect", "json", "math", "numbers", "os", "pathlib", "random",
               "re", "statistics", "sys", "textwrap", "pytest", "itertools", "functools", "fractions", "operator"}
    import ast

    for card in CARDS:
        for f in ["starter.py", "checks.py", "buggy.py", "solutions/solution.py"]:
            tree = ast.parse((card / f).read_text(encoding="utf-8"))
            for n in ast.walk(tree):
                names = [a.name for a in n.names] if isinstance(n, ast.Import) else \
                    [n.module] if isinstance(n, ast.ImportFrom) and n.module and n.level == 0 else []
                for name in names:
                    assert name.split(".")[0] in allowed, f"{card.name}/{f} imports {name}"


# ---- VS Code route -----------------------------------------------------------------------------------------------
def test_vscode_testing_panel_collects_every_step_and_not_the_archive():
    settings = json.loads((ROOT / ".vscode" / "settings.json").read_text(encoding="utf-8"))
    assert "concepts" in settings["python.testing.pytestArgs"] and settings["python.testing.pytestEnabled"]
    out = subprocess.run([sys.executable, "-m", "pytest", "--collect-only", "-q", "concepts"], cwd=ROOT,
                         capture_output=True, text=True, timeout=120)
    assert out.returncode == 0, out.stdout[-2000:]
    ids = [line for line in out.stdout.splitlines() if "::" in line]
    assert not any("_archive" in i for i in ids)
    want = []
    for card in CARDS:
        for s in json.loads((card / "card.json").read_text(encoding="utf-8"))["steps"]:
            want.append(f"concepts/{card.name}/test_steps.py::test_step_{s['id']}_{s['name']}")
    assert sorted(ids) == sorted(want)


def test_readme_gives_windows_forms_and_explains_the_compare_files():
    readme = (CONCEPTS / "README.md").read_text(encoding="utf-8")
    for text in ["py checks.py", "py -m http.server --directory concepts 8000", "$env:CARD_FILE",
                 "python starter.py > before.txt", "python starter.py > after.txt", "code --diff before.txt after.txt",
                 "Select for Compare", "python -m pip install pytest", "Ctrl+Cmd+I"]:
        assert text in readme, text
    # No shell comments inside the command blocks: cmd.exe would pass "#" to checks.py as a file name.
    for block in re.findall(r"```bash\n(.*?)```", readme, re.S):
        assert "#" not in block, block


def test_readme_answers_the_questions_of_a_first_time_participant():
    readme = (CONCEPTS / "README.md").read_text(encoding="utf-8")
    for heading in ["## Start here: how to run a card", "**How long it takes.**", "**When you are stuck**",
                    "**Where your work is saved**", "**From the browser to VS Code.**", "**From VS Code to the browser.**",
                    "**Without internet.**", "## For trainers", "**How to use the cards in class**"]:
        assert heading in readme, heading
    words = re.compile(r"\b(book|chapter|lesson|curriculum|module|Day \d|page \d+)\b", re.I)
    hand_written = readme.split("<!-- cards:start")[0] + readme.split("<!-- cards:end -->")[1]
    assert not words.search(hand_written), words.search(hand_written)


def test_root_readme_links_to_the_cards():
    assert "(concepts/README.md)" in (ROOT / "README.md").read_text(encoding="utf-8")
    assert (CONCEPTS / "README.md").exists()


# ---- Copilot files -----------------------------------------------------------------------------------------------
COPILOT_TOOL_ALIASES = {"execute", "read", "edit", "search", "agent", "web", "todo"}
AGENT_KEYS = {"name", "description", "argument-hint", "tools", "model", "handoffs", "target", "agents", "hooks",
              "user-invocable", "disable-model-invocation", "mcp-servers"}


def test_concept_coach_front_matter_is_valid():
    path = ROOT / ".github" / "agents" / "concept-coach.agent.md"
    fm = _front_matter(path)
    assert set(fm) <= AGENT_KEYS and fm["name"] == "concept-coach" and fm["description"]
    assert set(json.loads(fm["tools"])) <= COPILOT_TOOL_ALIASES
    text = path.read_text(encoding="utf-8")
    assert "Never edit `checks.py`" in text and "Never open, quote or copy files in `solutions/`" in text
    assert "py checks.py" in text


def test_instruction_files_have_apply_to_and_description():
    for path in sorted((ROOT / ".github" / "instructions").glob("*.instructions.md")):
        fm = _front_matter(path)
        assert set(fm) <= {"applyTo", "description", "name", "excludeAgent"}, path.name
        assert fm.get("applyTo") and fm.get("description"), path.name
    fm = _front_matter(ROOT / ".github" / "instructions" / "concepts.instructions.md")
    assert json.loads(fm["applyTo"]) == "concepts/**"
    text = (ROOT / ".github" / "instructions" / "concepts.instructions.md").read_text(encoding="utf-8")
    assert "Do not add tests" in text


# ---- dev container -----------------------------------------------------------------------------------------------
def test_concepts_dev_container_installs_what_the_testing_panel_imports():
    dc = json.loads((ROOT / ".devcontainer" / "concepts" / "devcontainer.json").read_text(encoding="utf-8"))
    assert dc["image"] == "mcr.microsoft.com/devcontainers/python:3.12-bookworm"
    # The Testing panel collects labs/ and tests/ too: without agents.txt, 4 test files fail to import (mcp, jsonschema).
    for req in re.findall(r"-r (\S+)", dc["postCreateCommand"]):
        assert (ROOT / req).exists(), req
    assert "requirements/agents.txt" in dc["postCreateCommand"]
    exts = dc["customizations"]["vscode"]["extensions"]
    assert "ms-python.python" in exts and "github.copilot-chat" in exts
    assert (ROOT / dc["customizations"]["codespaces"]["openFiles"][0]).exists()


def test_program_output_view_wraps_long_lines():
    # Output lines of up to 110 characters (card 78) were cut off at the right edge of the output view.
    assert ".viewer.plain .vl .tx{white-space:pre-wrap" in TEMPLATE


def test_testing_panel_does_not_show_the_author_gates():
    # tests/concepts expects untouched starter files: in a student's Testing panel these tests turned red.
    settings = json.loads((ROOT / ".vscode" / "settings.json").read_text(encoding="utf-8"))
    assert "--ignore=tests/concepts" in settings["python.testing.pytestArgs"]

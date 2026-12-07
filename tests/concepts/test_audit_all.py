"""Regression tests for the audit fixes that apply to all 60 cards (the auditors fixed some only in their range).

- a file saved as "UTF-8 with BOM" (Windows editors) is checked like any other file;
- no non-ASCII text in the programs, their output, the check messages or README command blocks (cp1252 consoles);
- "python starter.py" names the first step that is not written yet, for every number of written steps;
- number messages: "returned X, expected Y" never look the same, and "-0.0" is never printed;
- exit() or sys.exit() in the checked file gives a clear message instead of ending the checks without a word;
- test_steps.py shows the PowerShell form next to the bash form;
- no hint is a whole line of the solution, and the hints of a step together do not give the code of the step;
- plain language: card titles state a fact; card 17 says which p it uses.
"""
from __future__ import annotations

import importlib.util
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
CONCEPTS = ROOT / "concepts"
CARDS = sorted(p for p in CONCEPTS.iterdir() if p.is_dir() and re.match(r"^\d\d_", p.name))
PY_FILES = ["starter.py", "checks.py", "buggy.py", "test_steps.py", "solutions/solution.py"]
WINDOWS = {"PYTHONIOENCODING": "cp1252", "PYTHONUTF8": "0"}
ids = lambda p: p.name[:2]  # noqa: E731


def _checks(card: Path):
    spec = importlib.util.spec_from_file_location(f"auditall_checks_{card.name}", card / "checks.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _card_json(card: Path) -> dict:
    return json.loads((card / "card.json").read_text(encoding="utf-8"))


def _text(card: Path, name: str) -> str:
    return (card / name).read_text(encoding="utf-8")


def _region(code: str, step: int) -> re.Match:
    return re.search(rf"(# STEP {step}\b[^\n]*\n)(.*?)(# END STEP {step}\b)", code, re.S)


def _python(args, cwd, extra_env=None):
    env = {**os.environ, **WINDOWS, **(extra_env or {})}
    return subprocess.run([sys.executable, "-B", *args], cwd=cwd, capture_output=True, timeout=120, env=env)


def _work_copy(card: Path, tmp_path: Path, starter_text: str | None = None) -> Path:
    work = tmp_path / card.name
    work.mkdir()
    for name in ("checks.py", "buggy.py"):
        (work / name).write_text(_text(card, name), encoding="utf-8")
    (work / "solution.py").write_text(_text(card, "solutions/solution.py"), encoding="utf-8")
    (work / "starter.py").write_text(starter_text if starter_text is not None else _text(card, "starter.py"),
                                     encoding="utf-8")
    return work


# ---- a. a file saved with a BOM ------------------------------------------------------------------------------------
@pytest.mark.parametrize("card", CARDS, ids=ids)
def test_bom_and_crlf_file_passes_every_step(card, tmp_path):
    path = tmp_path / "starter.py"
    path.write_bytes(b"\xef\xbb\xbf" + _text(card, "solutions/solution.py").replace("\n", "\r\n").encode("utf-8"))
    assert all(r["status"] == "pass" for r in _checks(card).run_checks(path)), card.name
    assert 'read_text(encoding="utf-8-sig")' in _text(card, "checks.py")


# ---- b. ASCII only: sources, output on a cp1252 console, README command blocks -------------------------------------
@pytest.mark.parametrize("card", CARDS, ids=ids)
def test_python_files_and_their_output_are_ascii_on_cp1252(card, tmp_path):
    for name in PY_FILES:
        text = _text(card, name)
        assert text.isascii(), (name, sorted({c for c in text if ord(c) > 127}))
    work = _work_copy(card, tmp_path)
    for args in (["starter.py"], ["solution.py"], ["buggy.py"], ["checks.py"], ["checks.py", "buggy.py"],
                 ["checks.py", "solution.py"]):
        out = _python(args, work)
        assert out.stderr == b"" and out.stdout.isascii(), (args, out.stderr[-300:])


def test_readme_command_blocks_are_ascii():
    readmes = [ROOT / "README.md", CONCEPTS / "README.md"] + [card / "README.md" for card in CARDS]
    for path in readmes:
        for lang, block in re.findall(r"```(bash|sh|powershell|ps1|console)\n(.*?)```", path.read_text(encoding="utf-8"),
                                      re.S):
            assert block.isascii(), (path, lang, block[:80])


# ---- c. python starter.py names the first missing step -------------------------------------------------------------
@pytest.mark.parametrize("card", CARDS, ids=ids)
def test_starter_names_the_first_missing_step_for_every_k(card, tmp_path):
    solution = _text(card, "solutions/solution.py")
    steps = [n for n, _ in _checks(card).STEPS]
    text = _text(card, "starter.py")
    for k in [0] + steps[:-1]:
        if k:
            body = _region(solution, k).group(2)
            text = re.sub(rf"(# STEP {k}\b[^\n]*\n)(.*?)(# END STEP {k}\b)",
                          lambda m: m.group(1) + body + m.group(3), text, flags=re.S)
        path = tmp_path / "starter.py"
        path.write_text(text, encoding="utf-8")
        out = subprocess.run([sys.executable, "-B", str(path)], capture_output=True, text=True, timeout=120)
        assert out.returncode == 0 and f"Stopped: Step {k + 1} is not written yet." in out.stdout, \
            (card.name, k, out.stdout[-200:])


# ---- d. number messages --------------------------------------------------------------------------------------------
@pytest.mark.parametrize("card", CARDS, ids=ids)
def test_show_prints_enough_digits_and_no_negative_zero(card):
    checks = _checks(card)
    assert checks.show(0.43782349, 0.4378235) != checks.show(0.4378235, 0.43782349)
    assert checks.show((0.1, 0.25000001), (0.1, 0.25)) != checks.show((0.1, 0.25), (0.1, 0.25000001))
    assert checks.show(-0.00001) == "0.0" and checks.show(0.4378) == "0.4378" and checks.show(2.0) == "2.0"
    note = checks.tidy("f(1) returned 0.4378, expected 0.4378.")
    assert "rounding" in note and "differ only after the printed digits" in note
    assert checks.tidy("f(1) returned -0.0000, expected 0.1.") == "f(1) returned 0.0000, expected 0.1."
    assert "-0.0" not in checks.tidy("f() returned -0.0, expected 0.5.")


@pytest.mark.parametrize("nn,step,code", [
    ("25", 1, "def loss_slope(p):\n    return -1 / p * (1 + 1e-7)"),
    ("27", 1, "def chain_slope(p):\n    return loss_slope(p) * sigmoid_slope(p) * (1 + 1e-7)"),
    ("08", 1, "import math\ndef probability(z):\n    return 1 / (1 + 2.718 ** -z)"),
])
def test_a_near_miss_never_reads_returned_x_expected_x(nn, step, code, tmp_path):
    card = next(c for c in CARDS if c.name.startswith(nn + "_"))
    text = re.sub(rf"(# STEP {step}\b[^\n]*\n)(.*?)(# END STEP {step}\b)", lambda m: m.group(1) + code + "\n" + m.group(3),
                  _text(card, "solutions/solution.py"), flags=re.S)
    path = tmp_path / "x.py"
    path.write_text(text, encoding="utf-8")
    result = {r["step"]: r for r in _checks(card).run_checks(path)}[step]
    assert result["status"] == "fail"
    same = re.search(r"returned (.+?), expected (.+?)(?:[.;:](?:\s|$)|$)", result["message"])
    assert same and (same.group(1) != same.group(2) or "rounding" in result["message"]), result["message"]
    assert "-0.0" not in result["message"]


# ---- e. exit() / sys.exit() in the checked file --------------------------------------------------------------------
@pytest.mark.parametrize("card", CARDS, ids=ids)
def test_exit_at_import_gives_a_clear_message(card, tmp_path):
    work = _work_copy(card, tmp_path, _text(card, "solutions/solution.py") + "\nimport sys\nsys.exit(0)\n")
    out = _python(["checks.py"], work)
    text = out.stdout.decode("ascii")
    assert out.returncode == 1 and "calls exit() or sys.exit() outside main()" in text, text[-400:]
    assert "0 of" in text and out.stderr == b""


@pytest.mark.parametrize("card", CARDS, ids=ids)
def test_exit_inside_a_step_function_fails_that_step_with_a_message(card, tmp_path):
    solution = _text(card, "solutions/solution.py")
    match = _region(solution, 1)
    body = re.sub(r"^(def [^\n]*:\n)", r"\1    raise SystemExit(3)\n", match.group(2), count=1, flags=re.M)
    path = tmp_path / "x.py"
    path.write_text(solution[:match.start(2)] + body + solution[match.end(2):], encoding="utf-8")
    result = _checks(card).run_checks(path)[0]
    assert result["status"] == "fail" and "exit()" in result["message"], (card.name, result)


def test_page_handles_exit_and_does_not_keep_an_old_step_message():
    page = _text(CONCEPTS, "_cards_template.html")
    assert "except SystemExit as _stop:" in page and "The program stopped: it called exit() or sys.exit()" in page
    assert "The checks could not run on your file." in page


# ---- f. test_steps.py: bash and PowerShell -------------------------------------------------------------------------
@pytest.mark.parametrize("card", CARDS, ids=ids)
def test_test_steps_docstring_has_the_powershell_form(card):
    doc = _text(card, "test_steps.py").split('"""')[1]
    assert f"CARD_FILE=buggy.py python -m pytest concepts/{card.name}" in doc
    assert f'$env:CARD_FILE = "buggy.py"; py -m pytest concepts/{card.name}; Remove-Item Env:CARD_FILE' in doc


# ---- g. hints say what to do, not the code -------------------------------------------------------------------------
def _norm(code: str) -> str:
    return re.sub(r"\s+", "", re.sub(r"^return\s+", "", code.strip())).rstrip(":")


def _statements(solution: str, step: int) -> list[str]:
    out = []
    for raw in _region(solution, step).group(2).split("\n"):
        text = raw.split("  #")[0].strip()
        if text and not text.startswith(("def ", '"""', "#")) and not re.match(r"^[A-Z].*\"\"\"$", text):
            out.append(text)
    return out


TRIVIAL = re.compile(r"^(return\w*|else:?|try:?|pass|continue|break|\w+=(\[\]|\{\}|0|0\.0|None)|return\w+|"
                     r"[\w,]+=[\w\[\]\"']+|\)|\]|\})$")


@pytest.mark.parametrize("card", CARDS, ids=ids)
def test_no_hint_is_a_whole_solution_line_and_hints_do_not_give_the_step(card):
    solution = _text(card, "solutions/solution.py")
    for step in _card_json(card)["steps"]:
        lines = [_norm(s) for s in _statements(solution, step["id"])]
        spans = [_norm(s) for h in step["hints"] for s in re.findall(r"`([^`]+)`", h)]
        right_sides = [re.sub(r"^[\w,\[\]\"']+(?:\+|-)?=(?!=)", "", line) for line in lines]  # x = expr: expr
        for span in spans:
            assert len(span) < 6 or (span not in lines and span not in right_sides), (card.name, step["id"], span)
        essential = [line for line in lines if not TRIVIAL.match(line) and not line.startswith(("for", "while"))]
        given = []
        for line in essential:
            rest = line
            for span in sorted(spans, key=len, reverse=True):
                if len(span) >= 4:
                    rest = rest.replace(span, "")
            if not re.sub(r"[()\[\]{}+\-*/%,.:<>=!]|return|and|or|not", "", rest):
                given.append(line)
        assert not essential or len(given) < len(essential), (card.name, step["id"], given)


# ---- h, i. plain language ------------------------------------------------------------------------------------------
@pytest.mark.parametrize("card", CARDS, ids=ids)
def test_card_titles_state_a_fact(card):
    c = _card_json(card)
    for key in ("title", "short"):
        assert "?" not in c[key] and not re.search(r"\breveal", c[key], re.I), (card.name, key, c[key])


def test_card_17_says_which_p_it_uses():
    c = _card_json(next(c for c in CARDS if c.name.startswith("17_")))
    assert "0.44" in c["summary"] and "0.4378" in c["summary"]

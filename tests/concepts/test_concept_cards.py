"""Quality gates for the concept build cards in concepts/ (for authors; the students use concepts/*/test_steps.py).

For every card: the reference solution passes every step, buggy.py fails exactly the planted step, the starter
reports every step as not written, the starter equals the solution outside the step regions, the card text has the
agreed shape, and the generated README.md and cards.html are up to date.
"""
from __future__ import annotations

import importlib.util
import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
CONCEPTS = ROOT / "concepts"
CARDS = sorted(p for p in CONCEPTS.iterdir() if p.is_dir() and re.match(r"^\d\d_", p.name))  # not _archive
PARTS = ["One feature", "Validation fails", "Three features", "Whole surface", "Rare defects", "Tools and agents"]


def _checks(card: Path):
    spec = importlib.util.spec_from_file_location(f"card_checks_{card.name}", card / "checks.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _status(card: Path, target: str) -> dict[int, str]:
    return {r["step"]: r["status"] for r in _checks(card).run_checks(card / target)}


def _outside_regions(text: str) -> str:
    text = re.sub(r"(# STEP (\d+)\b[^\n]*\n).*?(# END STEP \2\b)", r"\1\3", text, flags=re.S)
    return re.sub(r'^MY_PREDICTION = .*$', "MY_PREDICTION = ...", text, flags=re.M)


def test_there_are_cards():
    assert len(CARDS) >= 2


@pytest.mark.parametrize("card", CARDS, ids=lambda p: p.name)
def test_card_has_part_and_order(card):
    c = json.loads((card / "card.json").read_text(encoding="utf-8"))
    assert c["id"] == card.name and c["part"] in PARTS and c["order"] == int(card.name[:2]) and c["minutes"]


# ---- the review question "click the line": the same statement rule as the browser page -----------------------
def _code_part(line: str) -> str:
    quote, i = None, 0
    while i < len(line):
        ch = line[i]
        if quote:
            if ch == "\\":
                i += 1
            elif ch == quote:
                quote = None
        elif ch in "\"'":
            quote = ch
        elif ch == "#":
            return line[:i]
        i += 1
    return line


def _bracket_delta(code: str) -> int:
    quote, depth, i = None, 0, 0
    while i < len(code):
        ch = code[i]
        if quote:
            if ch == "\\":
                i += 1
            elif ch == quote:
                quote = None
        elif ch in "\"'":
            quote = ch
        elif ch in "([{":
            depth += 1
        elif ch in ")]}":
            depth -= 1
        i += 1
    return depth


def _statements(code: str, step: int) -> list[str]:
    """The statements of one step region as one line each (no docstrings, comments or def lines)."""
    lines = code.split("\n")
    start = next(i for i, l in enumerate(lines) if re.match(rf"# STEP {step}\b", l))
    end = next(i for i, l in enumerate(lines) if re.match(rf"# END STEP {step}\b", l))
    out, cur, depth, doc = [], None, 0, None
    for raw in lines[start + 1:end]:
        if doc:
            if doc in raw:
                doc = None
            continue
        if cur is None:
            text = raw.strip()
            m = re.match(r"^[rRbBuU]?(\"\"\"|\'\'\')", text)
            if m:
                if m.group(1) not in text[len(m.group(0)):]:
                    doc = m.group(1)
                continue
            if not text or text.startswith("#"):
                continue
            cur = {"text": "", "def": bool(re.match(r"^\s*(async\s+)?def\s", raw))}
        code_part = _code_part(raw)
        cur["text"] += (" " if cur["text"] else "") + code_part.strip()
        depth += _bracket_delta(code_part)
        if depth <= 0 and not re.search(r"\\\s*$", code_part):
            depth = 0
            if not cur["def"]:
                out.append(cur["text"])
            cur = None
    if cur and not cur["def"]:
        out.append(cur["text"])
    return out


@pytest.mark.parametrize("card", CARDS, ids=lambda p: p.name)
def test_review_line_pattern_finds_a_statement_in_the_solution(card):
    c = json.loads((card / "card.json").read_text(encoding="utf-8"))
    solution = (card / "solutions" / "solution.py").read_text(encoding="utf-8")
    for q in c["review"]:
        if q["type"] == "line":
            # JavaScript and Python read these patterns the same way (no flags, no named groups)
            assert "(?P" not in q["pattern"]
            assert any(re.search(q["pattern"], s) for s in _statements(solution, q["step"])), q["question"]


# ---- clear messages: a missing earlier step, with either way of checking later steps ------------------------
def _swap(base: str, donor: str, step: int) -> str:
    pat = re.compile(rf"(# STEP {step}\b[^\n]*\n)(.*?)(# END STEP {step}\b)", re.S)
    body = pat.search(donor).group(2)
    return pat.sub(lambda m: m.group(1) + body + m.group(3), base)


@pytest.mark.parametrize("card", CARDS, ids=lambda p: p.name)
def test_one_missing_step_gives_clear_messages(card, tmp_path):
    """Only step k written, or only step k missing: step k is "todo" or passes; another step either passes (its check
    uses correct earlier functions) or says which earlier step to write first (the NEEDS list)."""
    starter = (card / "starter.py").read_text(encoding="utf-8")
    solution = (card / "solutions" / "solution.py").read_text(encoding="utf-8")
    checks = _checks(card)
    for step, _name in checks.STEPS:
        for kind, text in (("missing", _swap(solution, starter, step)), ("only", _swap(starter, solution, step))):
            path = tmp_path / f"{kind}_{step}.py"
            path.write_text(text, encoding="utf-8")
            for r in checks.run_checks(path):
                if kind == "missing" and r["step"] == step:
                    assert r["status"] == "todo", r
                elif kind == "missing":
                    assert r["status"] == "pass" or r["message"].startswith(f"This step uses Step {step}"), r
                elif r["step"] == step:
                    assert r["status"] == "pass" or r["message"].startswith("This step uses Step "), r


@pytest.mark.parametrize("card", CARDS, ids=lambda p: p.name)
def test_solution_passes_every_step(card):
    assert set(_status(card, "solutions/solution.py").values()) == {"pass"}


@pytest.mark.parametrize("card", CARDS, ids=lambda p: p.name)
def test_buggy_fails_exactly_the_planted_step(card):
    failing = json.loads((card / "card.json").read_text(encoding="utf-8"))["bug"]["failing_step"]
    status = _status(card, "buggy.py")
    assert [s for s, v in status.items() if v != "pass"] == [failing]


@pytest.mark.parametrize("card", CARDS, ids=lambda p: p.name)
def test_starter_reports_every_step_as_not_written(card):
    assert set(_status(card, "starter.py").values()) == {"todo"}
    out = subprocess.run([sys.executable, "starter.py"], cwd=card, capture_output=True, text=True, timeout=60)
    assert out.returncode == 0 and "Stopped: Step 1 is not written yet." in out.stdout


@pytest.mark.parametrize("card", CARDS, ids=lambda p: p.name)
def test_starter_equals_solution_outside_the_steps(card):
    starter = (card / "starter.py").read_text(encoding="utf-8")
    solution = (card / "solutions" / "solution.py").read_text(encoding="utf-8")
    assert _outside_regions(starter) == _outside_regions(solution)


@pytest.mark.parametrize("card", CARDS, ids=lambda p: p.name)
def test_card_text_has_the_agreed_shape(card):
    c = json.loads((card / "card.json").read_text(encoding="utf-8"))
    assert 3 <= len(c["steps"]) <= 5
    assert c["predict"]["answer"] in [o["id"] for o in c["predict"]["options"]]
    for s in c["steps"]:
        assert 1 <= len(s["hints"]) <= 2 and s["spec"] and f"Write only Step {s['id']}." in s["copilot_prompt"]
        assert "explains the line" in s["copilot_prompt"] and "Do not write code for other steps" in s["copilot_prompt"]
    assert 2 <= len(c["review"]) <= 3
    assert len(c["explain"]["self_check"]) == 3
    buggy = (card / "buggy.py").read_text(encoding="utf-8")
    assert buggy.count(c["bug"]["line_text"]) == 1


FORBIDDEN = re.compile(r"\bbooks?\b|\bchapters?\b|\bcurriculum\b|\bmodules?\b|\blessons?\b|\bpages? \d|\bDay\b|"
                       r"atlas\s*copco", re.I)


def test_no_course_references_in_student_files():
    hits = []
    for path in sorted(CONCEPTS.rglob("*")):
        if path.is_file() and path.suffix in {".py", ".json", ".md", ".html"}:
            for n, line in enumerate(path.read_text(encoding="utf-8").split("\n"), start=1):
                # two code names that are not course text: the JavaScript worker type and pytest's file collector
                line = line.replace('{ type: "module" }', "").replace("pytest.Module", "").replace("sys.modules", "")
                if FORBIDDEN.search(line):
                    hits.append(f"{path.relative_to(ROOT)}:{n}: {line.strip()[:80]}")
    assert hits == []


def test_generated_files_are_up_to_date():
    out = subprocess.run([sys.executable, "concepts/build_cards.py", "--check"], cwd=ROOT, capture_output=True,
                         text=True, timeout=120)
    assert out.returncode == 0, out.stdout + out.stderr

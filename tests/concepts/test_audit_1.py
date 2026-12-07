"""Regression tests from audit 1 (cards 04 to 22).

Each test stands for one class of defect that the audit found:
- text that a Windows console (cp1252) cannot print, and a file saved with a BOM;
- a correct implementation that failed, or a wrong one that passed, or a misleading check message;
- a "click the line" pattern that missed a correct line or accepted a wrong one;
- a number in the card text that is not true for the code;
- a hint that is a whole line of the solution;
- an output line that stays the same after the Change task, although its number changed.
"""
from __future__ import annotations

import importlib.util
import json
import math
import os
import re
import subprocess
import sys
import textwrap
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
CONCEPTS = ROOT / "concepts"
SCOPE = ["04", "05", "06", "07", "08", "09", "10", "11", "12", "13", "15", "16", "17", "20", "21", "22"]
CARDS = [next(CONCEPTS.glob(f"{nn}_*")) for nn in SCOPE]
PY_FILES = ["starter.py", "checks.py", "buggy.py", "solutions/solution.py", "test_steps.py"]
WINDOWS = {"PYTHONIOENCODING": "cp1252", "PYTHONUTF8": "0"}


def _card(nn: str) -> Path:
    return next(CONCEPTS.glob(f"{nn}_*"))


def _checks(card: Path):
    spec = importlib.util.spec_from_file_location(f"audit1_checks_{card.name}", card / "checks.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _json(card: Path) -> dict:
    return json.loads((card / "card.json").read_text(encoding="utf-8"))


def _run(card: Path, *args: str, cwd: Path | None = None):
    env = {**os.environ, **WINDOWS}
    return subprocess.run([sys.executable, *args], cwd=cwd or card, capture_output=True, timeout=60, env=env)


def _with_step(card: Path, step: int, code: str) -> str:
    solution = (card / "solutions" / "solution.py").read_text(encoding="utf-8")
    pat = re.compile(rf"(# STEP {step}\b[^\n]*\n)(.*?)(# END STEP {step}\b)", re.S)
    return pat.sub(lambda m: m.group(1) + textwrap.dedent(code).strip("\n") + "\n" + m.group(3), solution)


def _step_result(card: Path, step: int, code: str, tmp_path: Path) -> dict:
    path = tmp_path / f"{card.name}_{step}.py"
    path.write_text(_with_step(card, step, code), encoding="utf-8")
    return {r["step"]: r for r in _checks(card).run_checks(path)}[step]


# ---- Windows console and editors -----------------------------------------------------------------------------
@pytest.mark.parametrize("card", CARDS, ids=lambda p: p.name)
def test_python_files_are_ascii(card):
    """A non-ASCII character that is printed stops the program on a cp1252 console or in 'python x.py > out.txt'."""
    for name in PY_FILES:
        text = (card / name).read_text(encoding="utf-8")
        assert not [ch for ch in text if ord(ch) > 127], f"{card.name}/{name}"


@pytest.mark.parametrize("card", CARDS, ids=lambda p: p.name)
def test_programs_and_checks_print_on_a_cp1252_console(card):
    for args, code in ((["solutions/solution.py"], 0), (["buggy.py"], 0), (["starter.py"], 0),
                       (["checks.py", "buggy.py"], 1), (["checks.py", "solutions/solution.py"], 0)):
        out = _run(card, *args)
        assert out.returncode == code and out.stderr == b"", (args, out.stderr.decode(errors="replace")[-300:])


@pytest.mark.parametrize("card", CARDS, ids=lambda p: p.name)
def test_a_file_saved_with_a_bom_is_checked(card, tmp_path):
    """Some Windows editors save UTF-8 with a BOM. Python runs such a file, so the checks must read it too."""
    path = tmp_path / "starter.py"
    path.write_bytes(b"\xef\xbb\xbf" + (card / "solutions" / "solution.py").read_bytes())
    assert {r["status"] for r in _checks(card).run_checks(path)} == {"pass"}


# ---- card text: true for the code ------------------------------------------------------------------------------
@pytest.mark.parametrize("card", CARDS, ids=lambda p: p.name)
def test_every_ln_claim_in_the_card_text_is_true(card):
    text = json.dumps(_json(card), ensure_ascii=False)
    for m in re.finditer(r"-ln\((\d*\.\d+)\) = (\d+\.\d+)", text):
        decimals = len(m.group(2).split(".")[1])
        assert f"{-math.log(float(m.group(1))):.{decimals}f}" == m.group(2), m.group(0)


@pytest.mark.parametrize("card", CARDS, ids=lambda p: p.name)
def test_the_change_task_applies_once_runs_and_restores(card, tmp_path):
    c = _json(card)["change"]
    solution = (card / "solutions" / "solution.py").read_text(encoding="utf-8")
    assert len(re.findall(c["find"], solution, flags=re.M)) == 1
    changed = re.sub(c["find"], c["replace"], solution, flags=re.M)
    assert re.sub(c["restore_find"], c["restore_replace"], changed, flags=re.M) == solution
    path = tmp_path / "changed.py"
    path.write_text(changed, encoding="utf-8")
    out = _run(card, str(path))
    assert out.returncode == 0 and out.stderr == b""


@pytest.mark.parametrize("nn, expected", [("16", "a group shows 0.60."), ("21", "not the trial 0.501.")])
def test_result_line_follows_the_change_task(nn, expected, tmp_path):
    card = _card(nn)
    c = _json(card)["change"]
    solution = (card / "solutions" / "solution.py").read_text(encoding="utf-8")
    path = tmp_path / "changed.py"
    path.write_text(re.sub(c["find"], c["replace"], solution, flags=re.M), encoding="utf-8")
    assert expected in _run(card, str(path)).stdout.decode()


def test_prove_text_of_the_sigmoid_card_is_true():
    """0.4378 and 0.44 differ in the second decimal, not the third: the text says 'less than 0.003'."""
    assert "third decimal" not in _json(_card("08"))["prove"]


# ---- hints help without giving the code ------------------------------------------------------------------------
def _statements(code: str, step: int) -> list[str]:
    lines = code.split("\n")
    start = next(i for i, l in enumerate(lines) if re.match(rf"# STEP {step}\b", l))
    end = next(i for i, l in enumerate(lines) if re.match(rf"# END STEP {step}\b", l))
    out = []
    for raw in lines[start + 1:end]:
        text = raw.split("  #")[0].strip()
        if text and not text.startswith(("def ", '"""', "#")):
            out.append(re.sub(r"^return\s+", "", text))
    return out


@pytest.mark.parametrize("card", CARDS, ids=lambda p: p.name)
def test_no_hint_is_a_whole_line_of_the_solution(card):
    solution = (card / "solutions" / "solution.py").read_text(encoding="utf-8")
    for step in _json(card)["steps"]:
        # a loop header is not the step; a formula that the spec already gives is not new code
        lines = {s for s in _statements(solution, step["id"]) if not s.startswith("for ")} - {""}
        for hint in step["hints"]:
            for span in re.findall(r"`([^`]+)`", hint):
                code = re.sub(r"^return\s+", "", span.strip())
                if code not in step["spec"]:
                    assert code not in lines, (card.name, step["id"], hint)


# ---- the checks: correct code passes, wrong code fails with the right message ------------------------------
# (card, step, code, expected): expected is "pass" or a part of the failure message.
CASES = [
    # 04: a rounded mean was reported as "only the last reading was divided by 2"
    ("04", 1, "def feature(readings):\n    return round(sum(readings) / len(readings))", "rounded to a whole number"),
    ("04", 1, "import statistics\ndef feature(readings):\n    return statistics.mean(readings)", "pass"),
    ("04", 3, "def make_records(sensor_log, inspector_log):\n    lookup = {p: l for p, l in inspector_log}\n"
              "    return [make_record(p, r, lookup[p]) for p, r in sensor_log if p in lookup]", "pass"),
    # 06: (p - y) without f was reported as "brackets are missing"
    ("06", 1, "def weight_gradient(p, y, f):\n    return p - y", "The feature f is missing"),
    ("06", 1, "def weight_gradient(p, y, f):\n    return p - y * f", "Brackets are missing"),
    ("06", 1, "def weight_gradient(p, y, f):\n    return f * (p - y)", "pass"),
    # 07: rounding inside trace passed
    ("07", 3, "def trace(readings, w, b):\n    f = feature(readings)\n"
              "    return [('f', f), ('wf', round(weighted(f, w), 2)), ('z', round(score(f, w, b), 2))]", "is rounded"),
    ("07", 3, "def trace(readings, w, b):\n    f = sum(readings) / len(readings)\n"
              "    return [('f', f), ('wf', w * f), ('z', w * f + b)]", "pass"),
    # 08: e = 2.718 gave "returned 0.4378, expected 0.4378"; round() and rounding once passed
    ("08", 1, "def probability(z):\n    return 1 / (1 + 2.718 ** (-z))", "not a rounded value of e"),
    ("08", 1, "def probability(z):\n    return 1 / (1 + math.e ** (-z))", "pass"),
    ("08", 2, "def worksheet(z):\n    e = round(math.exp(-z), 2)\n    d = round(1 + e, 2)\n    return (e, d, round(1 / d, 2))",
     "use round2"),
    ("08", 2, "def worksheet(z):\n    e = math.exp(-z)\n    return (round2(e), round2(1 + e), round2(1 / (1 + e)))",
     "rounded only once"),
    ("08", 3, "def sigmoid_rows(panels, w, b):\n    rows = []\n    for x in panels:\n"
              "        z = round(score(feature(x['readings']), w, b), 2)\n"
              "        rows.append({'panel': x['id'], 'z': z, 'p': probability(z), 'sheet_p': worksheet(z)[2]})\n"
              "    return rows", "not rounded"),
    # 09: a rounded q passed
    ("09", 2, "def q_for_label(p, y):\n    return round(p if y == 1 else 1 - p, 2)", "q is rounded"),
    ("09", 2, "def q_for_label(p, y):\n    return p ** y * (1 - p) ** (1 - y)", "pass"),
    # 10
    ("10", 3, "import statistics\ndef mean_loss(rows):\n    return statistics.mean(r['loss'] for r in rows)", "pass"),
    # 11: limits from the top of the file were reported as "use <="
    ("11", 4, "def gate(counts, max_fn, max_fp):\n"
              "    return 'PASS' if counts['FN'] <= MAX_FN and counts['FP'] <= MAX_FP else 'HOLD'", "MAX_FN or MAX_FP"),
    ("11", 4, "def gate(counts, max_fn, max_fp):\n"
              "    return 'HOLD' if counts['FN'] > max_fn or counts['FP'] > max_fp else 'PASS'", "pass"),
    # 12: an action decided from z was reported as "use cutoff, not CUTOFF"
    ("12", 2, "def predict(readings, w, b, cutoff):\n    f = feature(readings)\n    z = score(f, w, b)\n"
              "    return {'f': f, 'z': z, 'p': probability(z), 'action': decide_action(z, cutoff)}", "decided from z"),
    ("12", 2, "def predict(readings, w, b, cutoff):\n    f = feature(readings)\n    z = score(f, w, b)\n"
              "    p = probability(z)\n    return {'f': f, 'z': z, 'p': p, 'action': decide_action(p, CUTOFF)}",
     "not CUTOFF"),
    # 13: changing the input list passed
    ("13", 1, "def scores_for_weights(f, b, weights):\n    for i in range(len(weights)):\n"
              "        weights[i] = weights[i] * f + b\n    return weights", "Do not change the input list"),
    ("13", 2, "def scores_for_biases(f, w, biases):\n    for i, b in enumerate(biases):\n"
              "        biases[i] = w * f + b\n    return biases", "Do not change the input list"),
    ("13", 3, "def predicted_change(f, dw, db):\n    from_weight = dw * f\n    return from_weight + db", "pass"),
    # 15: a sorted table passed
    ("15", 2, "def table_rows(zs):\n    return [{'z': z, 'p': probability(z), 'percent': 100 * probability(z)} "
              "for z in sorted(zs)]", "in the order of the list"),
    ("15", 1, "def class_probabilities(z):\n    return {'damaged': probability(z), 'accepted': probability(-z)}", "pass"),
    # 16: abs(gap) passed; a global list was reported as a border problem
    ("16", 3, "def calibration_table(predictions, ranges):\n    rows = []\n    for lo, hi in ranges:\n"
              "        part = [(p, y) for p, y in predictions if lo < p <= hi]\n        if part:\n"
              "            a, o = mean_predicted(part), observed_fraction(part)\n"
              "            rows.append({'range': (lo, hi), 'count': len(part), 'predicted': a, 'observed': o, "
              "'gap': abs(o - a)})\n    return rows", "wrong sign"),
    ("16", 3, "def calibration_table(predictions, ranges):\n    rows = []\n    for lo, hi in ranges:\n"
              "        part = [(p, y) for p, y in PREDICTIONS if lo < p <= hi]\n        if part:\n"
              "            a, o = mean_predicted(part), observed_fraction(part)\n"
              "            rows.append({'range': (lo, hi), 'count': len(part), 'predicted': a, 'observed': o, "
              "'gap': o - a})\n    return rows", "PREDICTIONS from the top of the file"),
    # 17: p <= cutoff and a sorted list passed
    ("17", 2, "def missed_defects(panels, cutoff):\n    return [x['panel'] for x in panels if x['y'] == 1 and x['p'] <= cutoff]",
     "equal to the cutoff"),
    ("17", 2, "def missed_defects(panels, cutoff):\n"
              "    return sorted(x['panel'] for x in panels if x['y'] == 1 and decide_action(x['p'], cutoff) == 'NO REVIEW')",
     "Keep the order"),
    ("17", 2, "def missed_defects(panels, cutoff):\n"
              "    return [x['panel'] for x in panels if x['y'] == 1 and decide_action(x['p'], cutoff) != 'REVIEW']", "pass"),
    # 20, 21, 22: correct variants
    ("20", 2, "def trial_bias(w, b, step):\n    return (mean_loss(w, b + step) - mean_loss(w, b)) / step", "pass"),
    ("21", 3, "def probe(params, delta):\n    original = params['w']\n    def J(w):\n        params['w'] = w\n"
              "        value = loss_at(params)\n        params['w'] = original\n        return value\n"
              "    return {'forward': forward_difference(J, original, delta), "
              "'central': central_difference(J, original, delta)}", "pass"),
    ("22", 2, "def trial_table(w, b, deltas):\n    start = b\n    rows = []\n    for d in deltas:\n        b = start\n"
              "        rows.append(trial_row(w, b, d))\n    return rows", "pass"),
]


@pytest.mark.parametrize("nn, step, code, expected", CASES, ids=[f"{c[0]}-step{c[1]}-{i}" for i, c in enumerate(CASES)])
def test_alternative_and_wrong_implementations(nn, step, code, expected, tmp_path):
    result = _step_result(_card(nn), step, code, tmp_path)
    if expected == "pass":
        assert result["status"] == "pass", result["message"]
    else:
        assert result["status"] == "fail" and expected in result["message"], result


# ---- "click the line": correct lines of other correct code are accepted, a wrong line is not ---------------------
LINES = [
    ("04", "        lookup = {p: l for p, l in inspector_log}", False),
    ("04", "    return [make_record(p, r, lookup[p]) for p, r in sensor_log if p in lookup]", True),
    ("04", "    records = []", False),
    ("04", "    labels = dict(inspector_log)", False),
    ("04", "    if panel_id in labels:", False),
    ("08", "    return 1 / (1 + math.e ** (-z))", True),
    ("10", "    return statistics.mean(r['loss'] for r in rows)", True),
    ("15", "    return {'damaged': probability(z), 'accepted': probability(-z)}", True),
    ("15", "    p = 1.0 / (1.0 + math.exp(-z))", False),
    ("15", "    result['accepted'] = 1.0 - p", True),
    ("17", "    q = p if y == 1 else 1 - p", True),
    ("17", "    return {'action': decide_action(p, cutoff), 'q': q, 'loss': loss(q)}", False),
    ("20", "    loss_new = mean_loss(w, b + step)", True),
    ("20", "    return slope(loss_old, loss_new, step)", False),
]


@pytest.mark.parametrize("nn, line, accepted", LINES)
def test_click_the_line_patterns(nn, line, accepted):
    q = next(q for q in _json(_card(nn))["review"] if q["type"] == "line")
    statement = re.sub(r"^return\s+", "return ", line.strip())
    assert bool(re.search(q["pattern"], statement)) == accepted, (nn, q["pattern"], line)

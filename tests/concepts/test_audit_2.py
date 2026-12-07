"""Regression tests from audit 2 (cards 23 to 41: gradients, rounding lanes, training loop, epochs).

Each test protects one class of defect that the audit found:
- a rounded result passed a step that must return full precision (the inputs of the check were all 2-decimal
  numbers, so rounding changed nothing), and the program then printed rounded numbers as "full precision";
- the spec showed rounded expected values without saying "Do not round", so a student or Copilot rounded to match;
- a wrong implementation passed because no check case could tell it apart (abs() of a slope, one rounding
  instead of two);
- the worksheet lane must not depend on the platform: no value that is rounded sits within float noise of a
  rounding midpoint, except exact decimal midpoints such as 0.215 that str() shows exactly;
- correct alternative implementations must pass.
"""
import contextlib
import importlib.util
import io
import json
import math
import re
import shutil
import textwrap
from decimal import Decimal
from pathlib import Path

import pytest

CONCEPTS = Path(__file__).resolve().parents[2] / "concepts"


def card_dir(prefix):
    return next(p for p in CONCEPTS.iterdir() if p.name.startswith(prefix + "_"))


def load_checks(folder):
    spec = importlib.util.spec_from_file_location(f"audit2_checks_{folder.name}", folder / "checks.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def with_step(prefix, step, code, tmp_path):
    """Copy the card, put the solution in starter.py with STEP `step` replaced by `code`; return the check results."""
    folder = card_dir(prefix)
    target = tmp_path / folder.name
    shutil.copytree(folder, target)
    src = (folder / "solutions" / "solution.py").read_text(encoding="utf-8")
    m = re.search(rf"(# STEP {step} -+\n)(.*?)(# END STEP {step} -+)", src, re.S)
    src = src[:m.start(2)] + textwrap.dedent(code).strip("\n") + "\n" + src[m.end(2):]
    (target / "starter.py").write_text(src, encoding="utf-8")
    return load_checks(target).run_checks(target / "starter.py")


ROUNDED = [
    ("23", 1, "def loss_change(w, b, delta):\n    return round(mean_loss(w + delta, b) - mean_loss(w, b), 8)"),
    ("23", 2, "def slope_estimate(w, b, delta):\n    return round(loss_change(w, b, delta) / delta, 6)"),
    ("23", 3, "def trial_table(w, b, deltas):\n    return [(d, round(w + d, 5), round(mean_loss(w + d, b), 8),"
              " round(loss_change(w, b, d), 8), round(slope_estimate(w, b, d), 6)) for d in deltas]"),
    ("27", 1, "def chain_slope(p):\n    return round(loss_slope(p) * sigmoid_slope(p), 2)"),
    ("27", 2, "def predicted_loss_change(p, dz):\n    return round(chain_slope(p) * dz, 5)"),
    ("27", 3, "def loss_after(p, dz):\n    return round(-math.log(p) + predicted_loss_change(p, dz), 6)"),
    ("28", 2, "def score_gradient(p, y):\n    q = p if y == 1 else 1 - p\n"
              "    return round(p * (1 - p) * q_slope(y) * (-1 / q), 2)"),
    ("30", 1, "def panel_gradients(p, y, f):\n    g = p - y\n    return (round(g * f, 2), round(g, 2))"),
    ("30", 2, "def average_gradients(c):\n    n = len(c)\n"
              "    return (round(sum(x[0] for x in c) / n, 6), round(sum(x[1] for x in c) / n, 6))"),
    ("32", 1, "def mean_reduction(values):\n    return round(sum(values) / len(values), 6)"),
    ("32", 3, "def batch_means(values, batch_size):\n"
              "    return [round(mean_reduction(values[i:i + batch_size]), 6) for i in range(0, len(values), batch_size)]"),
    ("38", 1, "def one_step(w, b, alpha):\n    gw, gb = batch_gradients(w, b)\n"
              "    return (round(w - alpha * gw, 6), round(b - alpha * gb, 6))"),
    ("38", 2, "def compare_rates(w, b, rates):\n    rows = []\n    for a in rates:\n        nw, nb = one_step(w, b, a)\n"
              "        rows.append((a, round(nw, 6), round(nb, 6), round(mean_loss(nw, nb), 6)))\n    return rows"),
]


@pytest.mark.parametrize("prefix,step,code", ROUNDED, ids=[f"{c}-step{s}" for c, s, _ in ROUNDED])
def test_rounded_full_precision_result_fails_with_a_rounding_message(prefix, step, code, tmp_path):
    result = with_step(prefix, step, code, tmp_path)[step - 1]
    assert result["status"] == "fail", result
    assert "rounded" in result["message"], result["message"]


FULL_PRECISION_SPECS = [("23", 1), ("23", 2), ("23", 3), ("27", 1), ("27", 2), ("27", 3), ("28", 2), ("30", 1),
                        ("30", 2), ("32", 1), ("32", 3), ("33", 2), ("38", 1), ("38", 2)]


@pytest.mark.parametrize("prefix,step", FULL_PRECISION_SPECS)
def test_full_precision_spec_and_prompt_say_do_not_round(prefix, step):
    card = json.loads((card_dir(prefix) / "card.json").read_text(encoding="utf-8"))
    s = card["steps"][step - 1]
    assert re.search(r"[Dd]o not round", s["spec"]), s["spec"]
    assert s["spec"] in s["copilot_prompt"]


WRONG = [
    ("23", 1, "def loss_change(w, b, delta):\n    return abs(mean_loss(w + delta, b) - mean_loss(w, b))"),
    ("23", 2, "def slope_estimate(w, b, delta):\n    return abs(loss_change(w, b, delta)) / delta"),
    ("34", 1, "def ws_score(w, b, f):\n    return round_half_up(w * f + b)"),
]


@pytest.mark.parametrize("prefix,step,code", WRONG, ids=[f"{c}-step{s}" for c, s, _ in WRONG])
def test_realistic_wrong_implementation_fails(prefix, step, code, tmp_path):
    assert with_step(prefix, step, code, tmp_path)[step - 1]["status"] == "fail"


RIGHT = [
    ("23", 2, "def slope_estimate(w, b, delta):\n    change = loss_change(w, b, delta)\n    return change * (1 / delta)"),
    ("30", 2, "def average_gradients(contributions):\n    import statistics\n    ws, bs = zip(*contributions)\n"
              "    return (statistics.mean(ws), statistics.mean(bs))"),
    ("32", 1, "def mean_reduction(values):\n    import statistics\n    return statistics.fmean(values)"),
    ("33", 1, "def round_half_up(x):\n    return float(Decimal(repr(x)).quantize(Decimal('1.00'), rounding=ROUND_HALF_UP))"),
    ("34", 2, "def ws_probability(z):\n    e = round_half_up(math.e ** (-z))\n    d = round_half_up(e + 1)\n"
              "    return round_half_up(1 / d)"),
    ("37", 3, "def train(w, b, eta, n_updates):\n    out = [[w, b, mean_loss(w, b)]]\n    while len(out) <= n_updates:\n"
              "        g = gradients(w, b)\n        w, b = ws_step(w, g[0], eta), ws_step(b, g[1], eta)\n"
              "        out.append([w, b, mean_loss(w, b)])\n    return out"),
    ("41", 2, "def updates_per_epoch(n_records, batch_size):\n    return -(-n_records // batch_size)"),
]


@pytest.mark.parametrize("prefix,step,code", RIGHT, ids=[f"{c}-step{s}" for c, s, _ in RIGHT])
def test_correct_alternative_passes(prefix, step, code, tmp_path):
    assert all(r["status"] == "pass" for r in with_step(prefix, step, code, tmp_path))


def test_round_half_up_message_names_the_value_that_failed(tmp_path):
    code = "def round_half_up(x):\n    import math\n    return math.copysign(math.floor(abs(x) * 100 + 0.5) / 100, x)"
    result = with_step("33", 1, code, tmp_path)[0]
    assert result["status"] == "fail" and "The float 1.005" in result["message"]


WORKSHEET_CARDS = ["33", "34", "35", "37", "39"]


@pytest.mark.parametrize("prefix", WORKSHEET_CARDS)
def test_worksheet_rounding_does_not_sit_on_a_float_edge(prefix):
    """Every value rounded in the program (and in its Change experiment) is either an exact short decimal or far
    from a midpoint. Then another platform (Windows, macOS, Pyodide) or Python version cannot round it otherwise."""
    folder = card_dir(prefix)
    card = json.loads((folder / "card.json").read_text(encoding="utf-8"))
    src = (folder / "solutions" / "solution.py").read_text(encoding="utf-8")
    seen = []
    for variant in (src, re.sub(card["change"]["find"], card["change"]["replace"], src, flags=re.M)):
        names = {"__name__": "audit2"}
        exec(compile(variant, "solution.py", "exec"), names)
        original = names["round_half_up"]

        def spy(x, original=original):
            seen.append(x)
            return original(x)

        names["round_half_up"] = spy
        with contextlib.redirect_stdout(io.StringIO()):
            names["main"]()
    assert seen
    for x in seen:
        v = x * 100
        distance = abs(abs(v - math.floor(v)) - 0.5)
        if distance < 1e-6:
            exact = Decimal(repr(x))
            assert exact.as_tuple().exponent >= -3, f"{x!r} is near a midpoint but is not a short decimal"


def test_one_record_batch_is_printed_in_the_singular(tmp_path):
    folder = card_dir("32")
    src = (folder / "solutions" / "solution.py").read_text(encoding="utf-8").replace("BATCH_SIZE = 3", "BATCH_SIZE = 2")
    names = {"__name__": "audit2"}
    exec(compile(src, "solution.py", "exec"), names)
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        names["main"]()
    assert "(1 record)" in out.getvalue() and "(1 records)" not in out.getvalue()

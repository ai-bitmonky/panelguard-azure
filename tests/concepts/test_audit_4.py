"""Regression tests from audit 4 (cards 63 to 90).

Each test covers one class of defect that the audit found:
- a wrong implementation that the step check let pass (globals instead of parameters, a missing tie rule,
  > instead of >=, rounding, a changed input), and correct alternatives that must keep passing;
- a step check that crashed on an unusual return value instead of reporting it;
- "python starter.py" naming a later step as missing while an earlier one is missing;
- hints that give the code, words that the plain-language rule does not allow, a one-sentence model answer
  that has several sentences.
"""
from __future__ import annotations

import importlib.util
import json
import re
import subprocess
import sys
import textwrap
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
CONCEPTS = ROOT / "concepts"
AUDITED = ["63", "64", "66", "67", "69", "71", "72", "74", "75", "76", "77", "78", "79", "90"]


def _card(nn: str) -> Path:
    return next(p for p in CONCEPTS.iterdir() if p.is_dir() and p.name.startswith(nn + "_"))


def _checks(card: Path):
    spec = importlib.util.spec_from_file_location(f"audit4_checks_{card.name}", card / "checks.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _with_step(card: Path, step: int, body: str) -> str:
    solution = (card / "solutions" / "solution.py").read_text(encoding="utf-8")
    body = textwrap.dedent(body).strip("\n") + "\n"
    pat = re.compile(rf"(# STEP {step}\b[^\n]*\n)(.*?)(# END STEP {step}\b)", re.S)
    return pat.sub(lambda m: m.group(1) + body + m.group(3), solution)


def _step_status(nn: str, step: int, body: str, tmp_path: Path) -> dict:
    card = _card(nn)
    path = tmp_path / "starter.py"
    path.write_text(_with_step(card, step, body), encoding="utf-8")
    return {r["step"]: r for r in _checks(card).run_checks(path)}[step]


# ---- 1. wrong implementations that passed before the audit -------------------------------------------------
WRONG = [
    ("63", 2, "uses SAVED_MEAN and SAVED_SPREAD", '''
        def standardize_batch(values, mean, spread):
            return [standardize(v, SAVED_MEAN, SAVED_SPREAD) for v in values]
        '''),
    ("64", 1, "returns a tuple", '''
        def raw_features(record):
            f, h, d = three_features(record["s1"], record["s2"])
            return (f, h, d, record["length_mm"], record["area_mm2"], record["texture"])
        '''),
    ("67", 2, "ignores max_fp", '''
        def choose_cutoff(table, max_fp=1):
            passing = [(c, k) for c, k in table if passes_gate(k)]
            if not passing:
                return None
            return min(passing, key=lambda r: (r[1]["FP"], abs(r[0] - 0.5), -r[0]))[0]
        '''),
    ("67", 3, "counts with p > cutoff", '''
        def final_test(ps, labels, cutoff, max_fp=1):
            if cutoff is None:
                raise ValueError("no cutoff")
            c = {"TP": 0, "FN": 0, "FP": 0, "TN": 0}
            for p, y in zip(ps, labels):
                r = p > cutoff
                c[("TP" if r else "FN") if y else ("FP" if r else "TN")] += 1
            return c, "PASS" if passes_gate(c, max_fp) else "HOLD"
        '''),
    ("67", 3, "uses MAX_FP", '''
        def final_test(ps, labels, cutoff, max_fp=1):
            if cutoff is None:
                raise ValueError("no cutoff")
            counts = outcome_counts(ps, labels, cutoff)
            return counts, "PASS" if passes_gate(counts, MAX_FP) else "HOLD"
        '''),
    ("71", 3, "last candidate on a tie", '''
        def best_constant(n0, n1, candidates):
            best, best_loss = None, float("inf")
            for c in candidates:
                loss = mean_loss(c, n0, n1)
                if loss <= best_loss:
                    best, best_loss = c, loss
            return best
        '''),
    ("72", 3, "last candidate on a tie", '''
        def best_weighted_constant(n0, n1, a0, a1, candidates):
            best, best_loss = None, float("inf")
            for c in candidates:
                loss = weighted_mean_loss(c, n0, n1, a0, a1)
                if loss <= best_loss:
                    best, best_loss = c, loss
            return best
        '''),
    ("76", 3, "uses MISS_COST and FALSE_ALARM_COST", '''
        def select_outcome(outcomes, gate, miss_cost, false_alarm_cost):
            ok = [o for o in outcomes if passes_release_gate(o, gate)]
            if not ok:
                return "INVESTIGATE"
            return min(ok, key=lambda o: outcome_cost(o["misses"], o["false_alarms"], MISS_COST,
                                                      FALSE_ALARM_COST))["name"]
        '''),
    ("76", 3, "last outcome on a cost tie", '''
        def select_outcome(outcomes, gate, miss_cost, false_alarm_cost):
            ok = [o for o in outcomes if passes_release_gate(o, gate)]
            if not ok:
                return "INVESTIGATE"
            cost = lambda o: outcome_cost(o["misses"], o["false_alarms"], miss_cost, false_alarm_cost)
            best = ok[0]
            for o in ok:
                if cost(o) <= cost(best):
                    best = o
            return best["name"]
        '''),
    ("78", 1, "changes the input list", '''
        def oversample(minority, target, rng):
            if target < len(minority):
                raise ValueError("too small")
            while len(minority) < target:
                minority.append(rng.choice(minority))
            return minority
        '''),
    ("79", 1, "rounds to 2 decimals", '''
        def interpolate(a, b, t):
            if not 0 <= t <= 1 or len(a) != len(b):
                raise ValueError("bad input")
            return [round(x + t * (y - x), 2) for x, y in zip(a, b)]
        '''),
    ("79", 2, "uses REC_A, REC_B and T", '''
        def synthetic_record(rec_a, rec_b, t):
            if rec_a["label"] != 1 or rec_b["label"] != 1:
                raise ValueError("labels")
            return {"id": "SYN-A-B", "x": interpolate(REC_A["x"], REC_B["x"], T), "label": 1,
                    "synthetic": True, "sources": ["A", "B"]}
        '''),
    ("79", 2, "changes an input record", '''
        def synthetic_record(rec_a, rec_b, t):
            if rec_a["label"] != 1 or rec_b["label"] != 1:
                raise ValueError("labels")
            rec_a["x"] = interpolate(rec_a["x"], rec_b["x"], t)
            rec_a.update(id=f"SYN-{rec_a['id']}-{rec_b['id']}", synthetic=True, sources=[rec_a["id"], rec_b["id"]])
            return rec_a
        '''),
    ("79", 3, "uses P204 and P205", '''
        def smote_from_readings(rec_a, rec_b, t):
            s1, s2 = interpolate(P204["readings"], P205["readings"], t)
            return three_features(s1, s2)
        '''),
    ("90", 3, "drops an empty structuredContent", '''
        def tool_result(text, is_error, data=None):
            result = {"content": [{"type": "text", "text": text}], "isError": is_error}
            if data:
                result["structuredContent"] = data
            return result
        '''),
]


@pytest.mark.parametrize("nn,step,why,body", WRONG, ids=[f"{w[0]}-step{w[1]}-{w[2]}" for w in WRONG])
def test_wrong_implementation_fails_its_step(nn, step, why, body, tmp_path):
    result = _step_status(nn, step, body, tmp_path)
    assert result["status"] == "fail", f"{nn} step {step}: '{why}' passed"
    assert "Traceback" not in result["message"]


# ---- 2. correct alternatives must keep passing ---------------------------------------------------------------
RIGHT = [
    ("63", 2, '''
        def standardize_batch(values, mean, spread):
            return list(map(lambda x: standardize(x, mean, spread), values))
        '''),
    ("67", 2, '''
        def choose_cutoff(table, max_fp=1):
            ok = [(c, k["FP"]) for c, k in table if passes_gate(k, max_fp)]
            if not ok:
                return None
            low = min(fp for _, fp in ok)
            cands = [c for c, fp in ok if fp == low]
            d = min(round(abs(c - 0.5), 9) for c in cands)
            return max(c for c in cands if round(abs(c - 0.5), 9) == d)
        '''),
    ("71", 3, '''
        def best_constant(n0, n1, candidates):
            losses = [mean_loss(c, n0, n1) for c in candidates]
            return candidates[losses.index(min(losses))]
        '''),
    ("71", 1, '''
        import math
        def class_totals(p, n0, n1):
            return n0 * -math.log1p(-p), n1 * -math.log(p)
        '''),
    ("76", 3, '''
        def select_outcome(outcomes, gate, miss_cost, false_alarm_cost):
            ok = [o for o in outcomes if passes_release_gate(o, gate)]
            ok = sorted(ok, key=lambda o: outcome_cost(o["misses"], o["false_alarms"], miss_cost, false_alarm_cost))
            return ok[0]["name"] if ok else "INVESTIGATE"
        '''),
    ("79", 1, '''
        def interpolate(a, b, t):
            if not (0.0 <= t <= 1.0) or len(a) != len(b):
                raise ValueError("bad input")
            return [(1 - t) * x + t * y for x, y in zip(a, b)]
        '''),
    ("79", 3, '''
        def smote_from_readings(rec_a, rec_b, t):
            f, h, d = interpolate(three_features(*rec_a["readings"]), three_features(*rec_b["readings"]), t)
            return [f, abs(d), d]
        '''),
    ("90", 3, '''
        def tool_result(text, is_error, data=None):
            base = {"content": [{"type": "text", "text": text}], "isError": is_error}
            return base if data is None else {**base, "structuredContent": data}
        '''),
]


@pytest.mark.parametrize("nn,step,body", RIGHT, ids=[f"{r[0]}-step{r[1]}-{i}" for i, r in enumerate(RIGHT)])
def test_correct_alternative_passes(nn, step, body, tmp_path):
    result = _step_status(nn, step, body, tmp_path)
    assert result["status"] == "pass", result["message"]


# ---- 3. a check never crashes on an unusual return value ------------------------------------------------------
ODD = ["None", "'0.5'", "[None] * 6", "[1, 'a', None, 2.5, 3, 4]", "[]", "{}", "float('nan')", "(0.5,)",
       "{'TP': None}", "[{'id': None}] * 3", "object()", "range(6)"]


@pytest.mark.parametrize("nn", AUDITED)
def test_checks_never_crash_on_odd_values(nn, tmp_path):
    card = _card(nn)
    checks = _checks(card)
    solution = (card / "solutions" / "solution.py").read_text(encoding="utf-8")
    for step, _name in checks.STEPS:
        region = re.search(rf"# STEP {step}\b[^\n]*\n(.*?)# END STEP {step}\b", solution, re.S).group(1)
        names = re.findall(r"^def (\w+)\(", region, re.M)
        for value in ODD:
            body = "".join(f"def {n}(*args, **kwargs):\n    return {value}\n\n" for n in names)
            result = _step_status(nn, step, body, tmp_path)  # raises if the check crashes
            assert result["status"] == "fail", (nn, step, value)


# ---- 4. "python starter.py" names the first missing step ------------------------------------------------------
@pytest.mark.parametrize("nn", AUDITED)
def test_starter_stops_at_the_first_missing_step(nn, tmp_path):
    card = _card(nn)
    starter = (card / "starter.py").read_text(encoding="utf-8")
    solution = (card / "solutions" / "solution.py").read_text(encoding="utf-8")
    steps = [n for n, _ in _checks(card).STEPS]
    text = starter
    for k in steps[:-1]:
        pat = re.compile(rf"(# STEP {k}\b[^\n]*\n)(.*?)(# END STEP {k}\b)", re.S)
        body = pat.search(solution).group(2)
        text = pat.sub(lambda m: m.group(1) + body + m.group(3), text)
        path = tmp_path / "starter.py"
        path.write_text(text, encoding="utf-8")
        out = subprocess.run([sys.executable, "-B", str(path)], capture_output=True, text=True, timeout=60)
        assert out.returncode == 0 and f"Stopped: Step {k + 1} is not written yet." in out.stdout, out.stdout[-300:]


# ---- 5. card text: hints, plain words, one-sentence model answers --------------------------------------------
CODE_IN_HINT = re.compile(r"lambda|\breturn\b| for | = ")
NOT_PLAIN = re.compile(r"\b(honest|honestly|price|prices|priced|looks fine|flattering|reveals?)\b", re.I)


@pytest.mark.parametrize("nn", AUDITED)
def test_hints_do_not_give_the_code(nn):
    card = json.loads((_card(nn) / "card.json").read_text(encoding="utf-8"))
    for step in card["steps"]:
        for hint in step["hints"]:
            for span in re.findall(r"`([^`]*)`", hint):
                assert not CODE_IN_HINT.search(span), (nn, step["id"], hint)


@pytest.mark.parametrize("nn", AUDITED)
def test_plain_language_words(nn):
    card = _card(nn)
    texts = [(card / "card.json").read_text(encoding="utf-8")]
    texts += [(card / f).read_text(encoding="utf-8") for f in ("starter.py", "buggy.py", "solutions/solution.py")]
    for text in texts:
        assert not NOT_PLAIN.search(text), NOT_PLAIN.search(text).group(0)


@pytest.mark.parametrize("nn", AUDITED)
def test_one_sentence_model_answer(nn):
    card = json.loads((_card(nn) / "card.json").read_text(encoding="utf-8"))
    if "one sentence" in card["explain"]["prompt"]:
        assert len(re.findall(r"[.!?](?:\s|$)", card["explain"]["model_answer"])) == 1


# ---- 6. card 78: the seeded draws are the ones that the text and the checks expect -----------------------------
def test_seeded_draws_of_card_78_are_stable():
    import random

    rng = random.Random(7)
    assert [rng.choice(range(10)) for _ in range(5)] == [5, 2, 6, 0, 1]
    assert random.Random(7).sample(range(990), 3) == [331, 970, 154]
    out = subprocess.run([sys.executable, "-B", "solutions/solution.py"], cwd=_card("78"), capture_output=True,
                         text=True, timeout=60).stdout
    assert "entries per damaged id: D01 102, D02 110, D03 94, D04 108, D05 104, D06 89, D07 97, D08 107, " \
           "D09 109, D10 70" in out
    assert "kept: A050, A075, A097, A155, A332, A405, A549, A667, A841, A971" in out

"""Regression tests from audit 3 (cards 43 to 62). One test per class of defect that the audit found.

- a wrong implementation that passed a step check (or a right one that failed) -> WRONG / RIGHT tables below
- a step function that changed its input and broke the program output (58 align, 60 scale_record)
- non-ASCII characters in programs and in their output (58, 60, 62)
- click-the-line patterns that accepted a wrong line (45, 49, 60)
- the step-by-step path: steps 1..k written, the rest untouched
- a "change" experiment whose find pattern does not match once, or whose output contradicted the card (54)
- numbers in the card text that the program does not give (58, 59), and the training result of card 50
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
CARDS = sorted(p for p in CONCEPTS.iterdir() if p.is_dir() and re.match(r"^\d\d_", p.name) and 43 <= int(p.name[:2]) <= 62)


def _card(nn: str) -> Path:
    return next(p for p in CARDS if p.name.startswith(nn + "_"))


def _checks(card: Path):
    spec = importlib.util.spec_from_file_location(f"audit3_checks_{card.name}", card / "checks.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _swap(base: str, body: str, step: int) -> str:
    pat = re.compile(rf"(# STEP {step}\b[^\n]*\n)(.*?)(# END STEP {step}\b)", re.S)
    return pat.sub(lambda m: m.group(1) + body + m.group(3), base)


def _status(nn: str, step: int, code: str, tmp_path: Path) -> dict[int, dict]:
    card = _card(nn)
    solution = (card / "solutions" / "solution.py").read_text(encoding="utf-8")
    path = tmp_path / f"c{nn}_s{step}.py"
    path.write_text(_swap(solution, textwrap.dedent(code).strip("\n") + "\n", step), encoding="utf-8")
    return {r["step"]: r for r in _checks(card).run_checks(path)}


# ---- wrong implementations that passed before the audit: each must fail its own step, and only that step ----------
WRONG = [
    ("44", 2, "batches start at the second batch", """
def presentations(n, batch, updates):
    sizes = batch_sizes(n, batch)
    return sum(sizes[k % len(sizes)] for k in range(1, updates + 1))
"""),
    ("44", 3, "epochs rounded to 1 decimal", """
def epochs_done(n, shown):
    return round(shown / n, 1)
"""),
    ("46", 3, "tie keeps the last key (dict order)", """
def best_checkpoint(table):
    best = None
    for key, s in table.items():
        if best is None or s <= table[best]:
            best = key
    return best
"""),
    ("47", 1, "p rounded before the comparison", """
def confusion(probs, labels, cutoff):
    k = {"TP": 0, "FN": 0, "FP": 0, "TN": 0}
    for p, y in zip(probs, labels):
        r = round(p, 2) >= cutoff
        k[("TP" if r else "FN") if y == 1 else ("FP" if r else "TN")] += 1
    return k
"""),
    ("52", 3, "closest to 0.50 only, FP ignored", """
def select_cutoff(rows):
    passing = [r for r in rows if r["pass"]]
    return min(passing, key=lambda r: abs(r["cutoff"] - 0.5))["cutoff"] if passing else None
"""),
    ("56", 1, "pixels rounded to 1 decimal", """
def width_in_pixels(width_mm, mm_per_pixel):
    return round(width_mm / mm_per_pixel, 1)
"""),
    ("58", 1, "align changes the list it receives", """
def align(observed, dx):
    for i in range(len(observed)):
        observed[i] = observed[i][dx:] + "." * dx
    return observed
"""),
    ("59", 3, "rows and columns swapped", """
def panel_texture(image, size, stride):
    best = (-1.0, (0, 0))
    for top in patch_starts(len(image[0]), size, stride):
        for left in patch_starts(len(image), size, stride):
            t = patch_texture(cut(image, top, left, size))
            if t > best[0]:
                best = (t, (top, left))
    return best
"""),
    ("59", 3, "uses SIZE and STRIDE", """
def panel_texture(image, size, stride):
    best = (-1.0, (0, 0))
    for top in patch_starts(len(image), SIZE, STRIDE):
        for left in patch_starts(len(image[0]), SIZE, STRIDE):
            t = patch_texture(cut(image, top, left, SIZE))
            if t > best[0]:
                best = (t, (top, left))
    return best
"""),
    ("60", 2, "scale_record changes the record it receives", """
def scale_record(record, recipe):
    for k, d in recipe.items():
        record[k] = scaled(record[k], d)
    return {k: record[k] for k in recipe}
"""),
]


@pytest.mark.parametrize("nn,step,what,code", WRONG, ids=[f"{w[0]}-step{w[1]}-{w[2]}" for w in WRONG])
def test_wrong_implementation_fails_its_step(nn, step, what, code, tmp_path):
    status = _status(nn, step, code, tmp_path)
    assert status[step]["status"] == "fail", status[step]
    assert all(r["status"] == "pass" for s, r in status.items() if s != step), status


# ---- the messages for some wrong implementations name the real cause --------------------------------------------
MESSAGES = [
    ("43", 2, "fill exactly 1 batch of 12", """
def updates_per_epoch(n, batch):
    return round(n / batch + 0.5)
"""),
    ("50", 3, "Use the parameter learning_rate", """
def train(X, Y, learning_rate, updates):
    weights = [0.0] * len(X[0]); bias = 0.0
    for _ in range(updates):
        G, G_b = mean_gradients(X, Y, weights, bias)
        weights = [w - LEARNING_RATE * g for w, g in zip(weights, G)]
        bias -= LEARNING_RATE * G_b
    return weights, bias
"""),
    ("51", 2, "This check sets UPDATES = 400", """
def run(feature_set, training):
    records = TRAINING_SETS[training]
    weights, bias = train(make_inputs(records, feature_set), [y for _, y in records], 0.05, 4000)
    probs = [probability_of(x, weights, bias) for x in make_inputs(VALIDATION, feature_set)]
    counts = confusion(probs, [y for _, y in VALIDATION], CUTOFF)
    return {"features": feature_set, "training": training, "learning_rate": 0.05, "updates": 4000,
            "counts": counts, "pass": passes_gate(counts)}
"""),
    ("59", 3, "lower and right edges are missing", """
def panel_texture(image, size, stride):
    best = (-1.0, (0, 0))
    for top in range(0, len(image) - size, stride):
        for left in range(0, len(image[0]) - size, stride):
            t = patch_texture(cut(image, top, left, size))
            if t > best[0]:
                best = (t, (top, left))
    return best
"""),
    ("62", 1, "not a list of lists", """
def expand(groups):
    return [[v] * c for v, c in groups]
"""),
]


@pytest.mark.parametrize("nn,step,text,code", MESSAGES, ids=[f"{m[0]}-step{m[1]}" for m in MESSAGES])
def test_message_names_the_cause(nn, step, text, code, tmp_path):
    status = _status(nn, step, code, tmp_path)
    assert status[step]["status"] == "fail" and text in status[step]["message"], status[step]


# ---- right implementations written differently must pass ----------------------------------------------------------
RIGHT = [
    ("43", 2, "-(-n // batch)", "def updates_per_epoch(n, batch):\n    return -(-n // batch)\n"),
    ("44", 2, "itertools.cycle", """
import itertools
def presentations(n, batch, updates):
    return sum(itertools.islice(itertools.cycle(batch_sizes(n, batch)), updates))
"""),
    ("50", 2, "sums divided at the end", """
def mean_gradients(X, Y, weights, bias):
    gs = [probability(score(x, weights, bias)) - y for x, y in zip(X, Y)]
    G = [sum(g * x[j] for g, x in zip(gs, X)) / len(X) for j in range(len(weights))]
    return G, sum(gs) / len(gs)
"""),
    ("57", 2, "breadth-first search with deque", """
from collections import deque
def line_sizes(mask):
    R, C = len(mask), len(mask[0])
    seen, out = set(), []
    for r in range(R):
        for c in range(C):
            if mask[r][c] == "#" and (r, c) not in seen:
                q = deque([(r, c)]); seen.add((r, c)); n = 0
                while q:
                    a, b = q.popleft(); n += 1
                    for x, y in neighbours(a, b, R, C):
                        if (x, y) not in seen and mask[x][y] == "#":
                            seen.add((x, y)); q.append((x, y))
                out.append(n)
    return sorted(out, reverse=True)
"""),
    ("59", 3, "max over a list of candidates", """
def panel_texture(image, size, stride):
    cands = [(patch_texture(cut(image, t, l, size)), (t, l)) for t in patch_starts(len(image), size, stride)
             for l in patch_starts(len(image[0]), size, stride)]
    best = max(c[0] for c in cands)
    return next(c for c in cands if c[0] == best)
"""),
    ("62", 3, "statistics.pstdev", "import statistics\ndef std_population(values):\n    return statistics.pstdev(values)\n"),
]


@pytest.mark.parametrize("nn,step,what,code", RIGHT, ids=[f"{r[0]}-step{r[1]}-{r[2]}" for r in RIGHT])
def test_right_implementation_passes(nn, step, what, code, tmp_path):
    status = _status(nn, step, code, tmp_path)
    assert all(r["status"] == "pass" for r in status.values()), status


# ---- ASCII only: programs, checks and their output (Windows consoles, cp1252) ---------------------------------------
@pytest.mark.parametrize("card", CARDS, ids=lambda p: p.name)
def test_programs_and_output_are_ascii(card, tmp_path):
    for name in ("starter.py", "checks.py", "buggy.py", "test_steps.py", "solutions/solution.py"):
        text = (card / name).read_text(encoding="utf-8")
        assert text.isascii(), (name, sorted({c for c in text if ord(c) > 127}))
    work = tmp_path / card.name
    work.mkdir()
    for name in ("checks.py", "buggy.py"):
        (work / name).write_text((card / name).read_text(encoding="utf-8"), encoding="utf-8")
    (work / "starter.py").write_text((card / "solutions" / "solution.py").read_text(encoding="utf-8"), encoding="utf-8")
    env = {"PYTHONIOENCODING": "cp1252", "PYTHONUTF8": "0", "PATH": ""}
    for args in (["starter.py"], ["buggy.py"], ["checks.py"], ["checks.py", "buggy.py"]):
        out = subprocess.run([sys.executable, *args], cwd=work, capture_output=True, timeout=120, env=env)
        assert out.stderr == b"" and out.stdout.isascii(), (args, out.stderr[-300:])


# ---- click-the-line patterns: the right line matches, a wrong line does not ----------------------------------------
@pytest.mark.parametrize("nn,good,bad", [
    ("45", "return sorted(f for f, (a, d) in counts.items() if a and d)", "candidates = []"),
    ("49", "return s1 - s2", "return abs(s1 - s2)"),
    ("60", "return value / reference", "return value // reference"),
])
def test_click_the_line_pattern(nn, good, bad):
    c = json.loads((_card(nn) / "card.json").read_text(encoding="utf-8"))
    pattern = next(q["pattern"] for q in c["review"] if q["type"] == "line")
    assert re.search(pattern, good) and not re.search(pattern, bad)


# ---- the step-by-step path: steps 1..k from the solution, the rest untouched -------------------------------------
@pytest.mark.parametrize("card", CARDS, ids=lambda p: p.name)
def test_step_by_step_path(card, tmp_path):
    starter = (card / "starter.py").read_text(encoding="utf-8")
    solution = (card / "solutions" / "solution.py").read_text(encoding="utf-8")
    checks = _checks(card)
    n = len(checks.STEPS)
    text = starter
    for k in range(n + 1):
        if k:
            body = re.search(rf"# STEP {k}\b[^\n]*\n(.*?)# END STEP {k}\b", solution, re.S).group(1)
            text = _swap(text, body, k)
        path = tmp_path / f"k{k}.py"
        path.write_text(text, encoding="utf-8")
        assert [r["status"] for r in checks.run_checks(path)] == ["pass"] * k + ["todo"] * (n - k)
        out = subprocess.run([sys.executable, str(path)], capture_output=True, text=True, timeout=120)
        assert out.returncode == 0 and "Traceback" not in out.stderr
        assert (k == n) or "is not written yet" in out.stdout


# ---- the change experiment: the pattern matches once, and the restore gives the original back ---------------------
def _run(code: str, tmp_path: Path, name: str) -> str:
    path = tmp_path / name
    path.write_text(code, encoding="utf-8")
    return subprocess.run([sys.executable, str(path)], capture_output=True, text=True, timeout=120).stdout


@pytest.mark.parametrize("card", CARDS, ids=lambda p: p.name)
def test_change_experiment_applies_once(card):
    ch = json.loads((card / "card.json").read_text(encoding="utf-8"))["change"]
    for name in ("starter.py", "solutions/solution.py"):
        code = (card / name).read_text(encoding="utf-8")
        assert len(re.findall(ch["find"], code, re.M)) == 1, name
        changed = re.sub(ch["find"], lambda m: ch["replace"], code, count=1, flags=re.M)
        assert re.sub(ch["restore_find"], lambda m: ch["restore_replace"], changed, count=1, flags=re.M) == code


def test_54_gate_line_counts_every_damaged_panel(tmp_path):
    card = _card("54")
    ch = json.loads((card / "card.json").read_text(encoding="utf-8"))["change"]
    code = (card / "solutions" / "solution.py").read_text(encoding="utf-8")
    out = _run(re.sub(ch["find"], lambda m: ch["replace"], code, count=1, flags=re.M), tmp_path, "c54.py")
    assert "recall 2/4, FP 1: FAIL" in out
    assert "recall 4/4, FP 3: FAIL" in _run(code, tmp_path, "s54.py")


def test_43_singular_epoch_in_the_change_output(tmp_path):
    card = _card("43")
    code = (card / "solutions" / "solution.py").read_text(encoding="utf-8").replace("\nB = 6 ", "\nB = 4 ")
    assert "1 complete epoch + 4 of 6 batches of epoch 2" in _run(code, tmp_path, "c43.py")


# ---- numbers in the card text that the program must give ----------------------------------------------------------
def _module(card: Path):
    spec = importlib.util.spec_from_file_location(f"audit3_sol_{card.name}", card / "solutions" / "solution.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_58_raw_count_is_80_false_and_288_real_pixels():
    m = _module(_card("58"))
    ref, obs = m.make_reference(), m.make_observed()
    aligned = m.align(obs, 2)
    cells = [(r, c) for r in range(len(ref)) for c in range(len(ref[0]))]
    chip = {(r, c) for r, c in cells if ref[r][c] == "#" and aligned[r][c] == "."}
    raw = {(r, c) for r, c in cells if ref[r][c] == "#" and obs[r][c] == "."}
    assert (len(chip), len(raw), len(raw - chip), len(chip - raw)) == (320, 368, 80, 32)
    prove = json.loads((_card("58") / "card.json").read_text(encoding="utf-8"))["prove"]
    assert "80 of them are false differences" in prove and "32 chip pixels" in prove


def test_59_normal_finish_score_is_about_0_07():
    m = _module(_card("59"))
    image = m.make_image()
    assert abs(m.patch_texture(m.cut(image, 0, 0, 4)) - 0.0667) < 1e-3
    c = json.loads((_card("59") / "card.json").read_text(encoding="utf-8"))
    assert "about 0.07" in c["prove"] and "about 0.07" in c["review"][2]["question"]


def test_50_training_reproduces_the_printed_model():
    m = _module(_card("50"))
    rows = m.ORIGINAL + m.ADDED
    X = [m.features(r) for _, r, _ in rows]
    Y = [y for _, _, y in rows]
    w, b = m.train(X, Y, 0.05, 4000)
    # 1.724, 1.929, 0.802, -7.805 with a margin of at least 1e-4 to the next rounding boundary
    for value, shown in zip(w + [b], (1.724, 1.929, 0.802, -7.805)):
        assert round(value, 3) == shown and abs(abs(value * 1000) % 1 - 0.5) > 0.1

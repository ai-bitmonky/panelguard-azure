"""Automatic checks for the steps of this card.

    python checks.py              check starter.py (your file)
    python checks.py buggy.py     check another file
    python checks.py --json       print the result as JSON (the browser page uses this)

Do not change this file. When a check fails, its message says what is wrong. It does not show the code.
"""
import json
import math
import numbers
import sys
import textwrap
from pathlib import Path

HERE = Path(__file__).resolve().parent
TITLE = "SMOTE interpolation"
STEPS = [(1, 'interpolate'), (2, 'synthetic_record'), (3, 'smote_from_readings')]
NEEDS = {2: [(1, 'interpolate')], 3: [(1, 'interpolate')]}  # step -> earlier steps whose functions it may use


# ---- Check helpers (the same in every card) -----------------------------------------------------
class Fail(Exception):
    """A step check found a problem. The text says what is wrong."""


def load(path):
    """Run the file without starting main() and return its names (functions and given values)."""
    source = Path(path).read_text(encoding="utf-8")
    names = {"__name__": "checked_file", "__file__": str(path)}
    exec(compile(source, str(path), "exec"), names)
    return names


def show(value):
    """Short text for a value in a message: floats with at most 4 decimals."""
    if isinstance(value, float):
        text = f"{value:.4f}".rstrip("0")
        return text + "0" if text.endswith(".") else text
    if isinstance(value, tuple):
        return "(" + ", ".join(show(v) for v in value) + ("," if len(value) == 1 else "") + ")"
    return repr(value)


def call(names, func_name, *args):
    """Call one function of the checked file. A crash becomes a clear message."""
    func = names.get(func_name)
    if not callable(func):
        raise Fail(f"There is no function named {func_name}. Keep the function name from the file.")
    try:
        return func(*args)
    except NotImplementedError:
        raise
    except Exception as error:  # the student's code crashed: report it, do not crash the checks
        shown = ", ".join(show(a) for a in args)
        raise Fail(f"{func_name}({shown}) stopped with {type(error).__name__}: {error}") from None


def is_number(value):
    return isinstance(value, numbers.Real) and not isinstance(value, bool)


def close(got, want, tol=1e-9):
    return is_number(got) and math.isclose(got, want, rel_tol=tol, abs_tol=tol)

# ---- Step checks ---------------------------------------------------------------------------------
def _interp(a, b, t):
    return [x + t * (y - x) for x, y in zip(a, b)]


def _fhd(s1, s2):
    return [(s1 + s2) / 2, abs(s1 - s2), s1 - s2]


def _vec(v):
    return "[" + ", ".join(show(float(x)) for x in v) + "]"


def check_1(names):
    cases = [([0.20, 0.40], [0.60, 0.80], 0.25), ([0.20, 0.40], [0.60, 0.80], 0.0), ([0.20, 0.40], [0.60, 0.80], 1.0),
             ([1.0, 5.0], [4.0, 2.0], 0.25), ([3.0, 4.0, -4.0], [3.0, 2.0, 2.0], 0.5)]
    for a, b, t in cases:
        want = _interp(a, b, t)
        got = call(names, "interpolate", list(a), list(b), t)
        shown = f"interpolate({_vec(a)}, {_vec(b)}, {show(t)})"
        if not isinstance(got, list) or len(got) != len(want) or not all(is_number(g) for g in got):
            raise Fail(f"{shown} returned {show(got)}. Return a list of numbers, one per element.")
        if all(close(g, w) for g, w in zip(got, want)):
            continue
        start = f"{shown} returned {_vec(got)}, expected {_vec(want)}."
        if all(close(g, y + t * (x - y)) for g, x, y in zip(got, a, b)):
            raise Fail(f"{start} You started from b. x_new = a + t * (b - a): t = 0 must give a.")
        if all(close(g, x + t * y) for g, x, y in zip(got, a, b)):
            raise Fail(f"{start} You added t * b. Add t times the DIFFERENCE: a + t * (b - a).")
        if all(close(g, t * (y - x)) for g, x, y in zip(got, a, b)):
            raise Fail(f"{start} This is only t * (b - a). Add it to a.")
        raise Fail(f"{start} x_new = a + t * (b - a), element by element.")
    func = names.get("interpolate")
    for a, b, t, why in (([0.2, 0.4], [0.6, 0.8], 1.5, "t = 1.5 is outside 0 ... 1"),
                         ([0.2, 0.4], [0.6, 0.8], -0.1, "t = -0.1 is outside 0 ... 1"),
                         ([0.2, 0.4], [0.6], 0.5, "a and b have different lengths")):
        try:
            got = func(a, b, t)
        except NotImplementedError:
            raise
        except ValueError:
            continue
        except Exception as error:
            raise Fail(f"interpolate(...) with {why} stopped with {type(error).__name__}. Raise ValueError.")
        raise Fail(f"interpolate(...) with {why} returned {show(got)}. Raise ValueError: SMOTE makes points only "
                   "on the segment between a and b, and both must have the same features.")


def check_2(names):
    a = {"id": "A", "x": [0.20, 0.40], "label": 1}
    b = {"id": "B", "x": [0.60, 0.80], "label": 1}
    got = call(names, "synthetic_record", dict(a), dict(b), 0.25)
    shown = "synthetic_record(A, B, 0.25)"
    if not isinstance(got, dict):
        raise Fail(f"{shown} returned {show(got)}. Return a dict.")
    missing = [k for k in ("id", "x", "label", "synthetic", "sources") if k not in got]
    if missing:
        raise Fail(f"{shown} returned a dict without the keys {missing}. It needs id, x, label, synthetic and sources.")
    if not (isinstance(got["x"], list) and len(got["x"]) == 2 and all(close(g, w) for g, w in zip(got["x"], [0.3, 0.5]))):
        raise Fail(f"{shown} returned x = {show(got['x'])}, expected [0.3, 0.5]. Use interpolate(A's x, B's x, t) "
                   "from Step 1.")
    if got["label"] != 1:
        raise Fail(f"{shown} returned label = {show(got['label'])}. The synthetic record gets the minority label 1.")
    if got["synthetic"] is not True:
        raise Fail(f"{shown} returned synthetic = {show(got['synthetic'])}. Mark it with synthetic = True, so that "
                   "nobody counts it as an inspected panel.")
    if list(got["sources"]) != ["A", "B"]:
        raise Fail(f"{shown} returned sources = {show(got['sources'])}, expected ['A', 'B'] (the ids of the two records).")
    if got["id"] != "SYN-A-B":
        raise Fail(f"{shown} returned id = {show(got['id'])}, expected 'SYN-A-B'.")
    if a["x"] != [0.20, 0.40] or b["x"] != [0.60, 0.80]:
        raise Fail(f"{shown} changed the x list of A or B. Make a new list.")
    func = names.get("synthetic_record")
    accepted = {"id": "C", "x": [0.9, 0.1], "label": 0}
    try:
        got = func(dict(a), accepted, 0.25)
    except NotImplementedError:
        raise
    except ValueError:
        return
    except Exception as error:
        raise Fail(f"synthetic_record(A, an accepted record, 0.25) stopped with {type(error).__name__}. Raise ValueError.")
    raise Fail("synthetic_record(A, an accepted record with label 0, 0.25) returned a record. SMOTE interpolates only "
               "between minority (damaged) records: raise ValueError when a label is not 1.")


def check_3(names):
    cases = [({"id": "P204", "readings": [1.0, 5.0], "label": 1}, {"id": "P205", "readings": [4.0, 2.0], "label": 1}, 0.25),
             ({"id": "P204", "readings": [1.0, 5.0], "label": 1}, {"id": "P205", "readings": [4.0, 2.0], "label": 1}, 0.75),
             ({"id": "X", "readings": [2.0, 4.0], "label": 1}, {"id": "Y", "readings": [3.0, 3.0], "label": 1}, 0.5)]
    for a, b, t in cases:
        want = _fhd(*_interp(a["readings"], b["readings"], t))
        got = call(names, "smote_from_readings", dict(a), dict(b), t)
        shown = f"smote_from_readings({a['id']} {a['readings']}, {b['id']} {b['readings']}, {show(t)})"
        if not isinstance(got, (list, tuple)) or len(got) != 3 or not all(is_number(g) for g in got):
            raise Fail(f"{shown} returned {show(got)}. Return [f, h, d], three numbers.")
        if all(close(g, w) for g, w in zip(got, want)):
            continue
        start = f"{shown} returned {_vec(got)}, expected {_vec(want)}."
        direct = _interp(_fhd(*a["readings"]), _fhd(*b["readings"]), t)
        if all(close(g, w) for g, w in zip(got, direct)):
            raise Fail(f"{start} You interpolated f, h and d directly. Then h = {show(float(got[1]))} but "
                       f"|d| = {show(abs(float(got[2])))}: the rule h = |d| is broken. Interpolate the readings "
                       "(s1, s2), then compute the features with three_features.")
        raise Fail(f"{start} Interpolate the two readings lists with interpolate (Step 1), then return "
                   "three_features(s1, s2).")


# ---- Runner (the same in every card) -------------------------------------------------------------
def run_checks(path):
    """Return one result per step: {"step", "name", "status": "pass" | "fail" | "todo", "message"}."""
    path = Path(path)
    try:
        names = load(path)
    except SyntaxError as error:
        message = f"{path.name} does not run: SyntaxError on line {error.lineno}: {error.msg}."
        return [{"step": n, "name": name, "status": "fail", "message": message} for n, name in STEPS]
    except Exception as error:
        message = f"{path.name} does not run: {type(error).__name__}: {error}"
        return [{"step": n, "name": name, "status": "fail", "message": message} for n, name in STEPS]
    results = []
    for n, name in STEPS:
        status, message = "pass", ""
        try:
            globals()[f"check_{n}"](names)
        except NotImplementedError as missing:
            if str(missing) == f"Step {n}":
                status, message = "todo", "Not written yet: the function still raises NotImplementedError."
            else:
                status, message = "fail", f"This step uses {missing}, which is not written yet. Write {missing} first."
        except Fail as problem:
            status, message = "fail", str(problem)
        results.append({"step": n, "name": name, "status": status, "message": message})
    failed = {r["step"] for r in results if r["status"] != "pass"}
    for r in results:  # a step that uses a failing earlier step: say so first
        for earlier, func_name in NEEDS.get(r["step"], []):
            if r["status"] == "fail" and earlier in failed and not r["message"].startswith("This step uses"):
                r["message"] = (f"Step {earlier} must pass first: your code may use {func_name} from Step {earlier}. "
                                + r["message"])
    return results


def main(argv):
    as_json = "--json" in argv
    files = [a for a in argv if not a.startswith("--")]
    path = Path(files[0]) if files else HERE / "starter.py"
    if not path.is_absolute() and not path.exists():
        path = HERE / path
    results = run_checks(path)
    if as_json:
        print(json.dumps(results))
        return 0 if all(r["status"] == "pass" for r in results) else 1
    print(f"{TITLE}: checks for {path.name}")
    for r in results:
        label = {"pass": "pass", "fail": "FAIL", "todo": "to do"}[r["status"]]
        print(f"  Step {r['step']}  {r['name']:<16} {label}")
        if r["status"] == "fail":
            for line in textwrap.wrap(r["message"], 92):
                print("          " + line)
    passed = sum(r["status"] == "pass" for r in results)
    todo = [r["step"] for r in results if r["status"] != "pass"]
    print(f"{passed} of {len(results)} steps pass." + (f" Next: Step {todo[0]}." if todo else " All steps pass."))
    return 0 if not todo else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

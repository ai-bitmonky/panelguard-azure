"""Automatic checks for the steps of this card.

    python checks.py              check starter.py (your file)
    python checks.py buggy.py     check another file
    python checks.py --json       print the result as JSON (the browser page uses this)

Do not change this file. When a check fails, its message says what is wrong. It does not show the code.
"""
import json
import math
import numbers
import re
import sys
import textwrap
from pathlib import Path

HERE = Path(__file__).resolve().parent
TITLE = "Three features pass the gate"
STEPS = [(1, 'probabilities'), (2, 'sweep'), (3, 'select_cutoff')]
NEEDS = {}  # step -> earlier steps whose functions it may use




# ---- Check helpers (the same in every card) -----------------------------------------------------
class Fail(Exception):
    """A step check found a problem. The text says what is wrong."""


def load(path):
    """Run the file without starting main() and return its names (functions and given values)."""
    source = Path(path).read_text(encoding="utf-8-sig")  # utf-8-sig: also a file saved with a BOM
    names = {"__name__": "checked_file", "__file__": str(path)}
    exec(compile(source, str(path), "exec"), names)
    return names


def show(value, other=None, digits=4):
    """Short text for a value in a message: floats with at most 4 decimals.

    other: the value it is compared with. When the two would print the same, more decimals are shown.
    """
    if other is not None:
        for more in range(digits, 18):
            if show(value, digits=more) != show(other, digits=more):
                return show(value, digits=more)
    if isinstance(value, float):
        text = f"{value:.{digits}f}".rstrip("0")
        text = text + "0" if text.endswith(".") else text
        return "0.0" if text == "-0.0" else text  # a tiny negative number is shown as 0.0, not -0.0
    if isinstance(value, tuple):
        return "(" + ", ".join(show(v, digits=digits) for v in value) + ("," if len(value) == 1 else "") + ")"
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
    except SystemExit:  # exit() or sys.exit() inside the function would end the checks without a word
        shown = ", ".join(show(a) for a in args)
        raise Fail(f"{func_name}({shown}) called exit() or sys.exit(). A step function returns its result; "
                   "it does not end the program.") from None
    except Exception as error:  # the student's code crashed: report it, do not crash the checks
        shown = ", ".join(show(a) for a in args)
        raise Fail(f"{func_name}({shown}) stopped with {type(error).__name__}: {error}") from None


def is_number(value):
    return isinstance(value, numbers.Real) and not isinstance(value, bool)


def close(got, want, tol=1e-9):
    return is_number(got) and math.isclose(got, want, rel_tol=tol, abs_tol=tol)




# ---- Step checks ---------------------------------------------------------------------------------
W3 = [1.7236319157828779, 1.9288761928182252, 0.8021089630922058]
B3 = -7.804804556746592
VAL = [{"id": "P201", "readings": (2, 4), "label": 0}, {"id": "P202", "readings": (2.5, 3.5), "label": 0},
       {"id": "P203", "readings": (2, 2), "label": 0}, {"id": "P204", "readings": (1, 5), "label": 1},
       {"id": "P205", "readings": (4, 2), "label": 1}, {"id": "P206", "readings": (5.5, 2.5), "label": 1}]


def _x(readings):
    s1, s2 = readings
    return ((s1 + s2) / 2, abs(s1 - s2), s1 - s2)


def _p(readings, w, b):
    return 1 / (1 + math.exp(-(sum(a * v for a, v in zip(w, _x(readings))) + b)))


def _list(values):
    return "[" + ", ".join(show(v) if is_number(v) else repr(v) for v in values) + "]"


def check_1(names):
    for w, b, panels in [(W3, B3, VAL), ([1.0, -1.0, 0.5], 0.25, VAL[:3])]:
        want = [_p(p["readings"], w, b) for p in panels]
        got = call(names, "probabilities", [dict(p) for p in panels], list(w), b)
        if isinstance(got, list) and len(got) == len(want) and all(close(g, x, 1e-6) for g, x in zip(got, want)):
            continue
        if not isinstance(got, list) or len(got) != len(want):
            raise Fail(f"probabilities returned {show(got)}. Return a list with one p per panel.")
        start = f"probabilities(..., weights={_list(w)}, bias={show(b)}) returned {_list(got)}, expected {_list(want)}."
        rounded = [1.724, 1.929, 0.802]
        if w is W3 and all(close(g, 1 / (1 + math.exp(-(sum(a * v for a, v in zip(rounded, _x(p["readings"]))) - 7.805))), 1e-6)
                           for g, p in zip(got, panels)):
            raise Fail(f"{start} You used the rounded coefficients. Use the full-precision weights that the "
                       "function receives.")
        if all(close(g, round(x, 4)) for g, x in zip(got, want)):
            raise Fail(f"{start} The probabilities are rounded. Return the full values.")
        if w is not W3 and all(close(g, _p(p["readings"], W3, B3), 1e-6) for g, p in zip(got, panels)):
            raise Fail(f"{start} Your function uses WEIGHTS and BIAS from the top of the file. Use the parameters.")
        if all(close(g, 1 / (1 + math.exp(-(sum(a * v for a, v in zip(w, (abs(_x(p['readings'])[0]), _x(p['readings'])[1], abs(_x(p['readings'])[2])))) + b))), 1e-6)
               for g, p in zip(got, panels)):
            raise Fail(f"{start} d must keep its sign: d = s1 - s2.")
        raise Fail(f"{start} x = features(readings), z = weights[0] * f + weights[1] * h + weights[2] * d + bias, "
                   "p = 1 / (1 + exp(-z)).")


def check_2(names):
    probs = [_p(p["readings"], W3, B3) for p in VAL]
    labels = [p["label"] for p in VAL]
    want = [{"cutoff": 0.2, "counts": {"TP": 3, "FN": 0, "FP": 1, "TN": 2}, "pass": True},
            {"cutoff": 0.5, "counts": {"TP": 3, "FN": 0, "FP": 0, "TN": 3}, "pass": True},
            {"cutoff": 0.9, "counts": {"TP": 2, "FN": 1, "FP": 0, "TN": 3}, "pass": False}]
    low = call(names, "sweep", probs, labels, [0.10])
    want_low = {"TP": 3, "FN": 0, "FP": 2, "TN": 1}
    if isinstance(low, list) and len(low) == 1 and isinstance(low[0], dict) and low[0].get("counts") != want_low:
        raise Fail(f"The row for c = 0.10 has the counts {low[0].get('counts')}, expected {want_low}. "
                   "Use confusion(probs, labels, c) with the cutoff c of the row.")
    if isinstance(low, list) and len(low) == 1 and isinstance(low[0], dict) and low[0].get("pass") is not False:
        raise Fail(f"sweep(probs, labels, [0.10]) gives pass = {low[0].get('pass')!r}, but at c = 0.10 FP = 2. "
                   "The gate needs both targets: use passes_gate(counts), recall 100% AND FP <= 1.")
    got = call(names, "sweep", probs, labels, [0.20, 0.50, 0.90])
    if got == want:
        return
    if not isinstance(got, list) or len(got) != 3:
        raise Fail(f"sweep(probs, labels, [0.20, 0.50, 0.90]) returned {show(got)}. Return a list with one row per "
                   "cutoff (3 rows).")
    for row, w in zip(got, want):
        if not isinstance(row, dict) or set(row) != {"cutoff", "counts", "pass"}:
            raise Fail(f"A row of sweep is {show(row)}. Each row is a dict with the keys 'cutoff', 'counts' and "
                       "'pass'.")
        if row["cutoff"] != w["cutoff"]:
            raise Fail(f"The rows are {[r.get('cutoff') for r in got]}. Keep the order of the cutoffs and store "
                       "the cutoff itself in each row.")
        if row["counts"] != w["counts"]:
            raise Fail(f"The row for c = {w['cutoff']} has the counts {row['counts']}, expected {w['counts']}. "
                       "Use confusion(probs, labels, c).")
        if row["pass"] is not w["pass"]:
            raise Fail(f"The row for c = {w['cutoff']} has pass = {row['pass']!r}, expected {w['pass']}. "
                       "Use passes_gate(counts): recall 100% AND FP <= 1.")
    raise Fail("sweep returned rows that differ from the expected rows.")


def _row(c, fp, ok):
    return {"cutoff": c, "counts": {"TP": 3, "FN": 0 if ok else 1, "FP": fp, "TN": 3 - fp}, "pass": ok}


def check_3(names):
    cases = [([_row(0.2, 1, True), _row(0.5, 0, True), _row(0.9, 0, False)], 0.5),
             ([_row(0.3, 0, True), _row(0.45, 0, True), _row(0.7, 1, True)], 0.45),
             ([_row(0.6, 0, True), _row(0.4, 1, True)], 0.6),
             ([_row(0.2, 2, False), _row(0.5, 0, False)], None),
             ([_row(0.55, 0, True), _row(0.48, 0, True)], 0.48),
             ([_row(0.7, 0, True), _row(0.5, 1, True)], 0.7)]
    for rows, want in cases:
        got = call(names, "select_cutoff", [dict(r) for r in rows])
        if got == want or (want is not None and close(got, want)):
            continue
        desc = ", ".join(f"c={r['cutoff']} FP={r['counts']['FP']} {'PASS' if r['pass'] else 'FAIL'}" for r in rows)
        start = f"For the rows [{desc}], select_cutoff returned {show(got, want)}, expected {show(want, got)}."
        if want is None:
            raise Fail(f"{start} No row passes the gate: return None.")
        chosen = next((r for r in rows if r["cutoff"] == got), None)
        if chosen is not None and not chosen["pass"]:
            raise Fail(f"{start} This cutoff fails the gate. Choose only among the rows that pass.")
        passing = [r for r in rows if r["pass"]]
        fewest = min(r["counts"]["FP"] for r in passing)
        if chosen is not None and chosen["counts"]["FP"] > fewest and got == passing[0]["cutoff"]:
            raise Fail(f"{start} This is the first cutoff that passes. The rule prefers fewer FP, then the cutoff "
                       "closest to 0.50.")
        if chosen is not None and chosen["counts"]["FP"] > fewest:
            raise Fail(f"{start} Another passing cutoff has fewer FP. The rule takes the fewest FP first.")
        if chosen is not None:
            raise Fail(f"{start} Several cutoffs have the fewest FP. The tie rule takes the one closest to 0.50.")
        raise Fail(f"{start} Return the cutoff value of the selected row.")


# ---- Runner (the same in every card) -------------------------------------------------------------
def tidy(message):
    """Last touches on a message: no "-0.0", and a note when "returned X, expected X" look the same."""
    message = re.sub(r"(?<![\w.])-(0\.0+)(?![0-9])", r"\1", message)
    same = re.search(r"(?:returned|is|gave) (.+?)[,;] expected (.+?)(?:[.;:](?:\s|$)|$)", message)
    if same and same.group(1) == same.group(2):
        message += (" The two values differ only after the printed digits. The usual cause is rounding: round(), "
                    "or a rounded number such as 2.718 for e where the exact value is needed.")
    return message


def run_checks(path):
    """Return one result per step: {"step", "name", "status": "pass" | "fail" | "todo", "message"}."""
    path = Path(path)
    try:
        names = load(path)
    except SyntaxError as error:
        message = f"{path.name} does not run: SyntaxError on line {error.lineno}: {error.msg}."
        return [{"step": n, "name": name, "status": "fail", "message": message} for n, name in STEPS]
    except SystemExit:  # exit() or sys.exit() outside main(): say so, do not end the checks without a word
        message = (f"{path.name} stops while it loads: it calls exit() or sys.exit() outside main(). "
                   "Remove that line, or move it into main().")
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
            status, message = "fail", tidy(str(problem))
        except SystemExit:
            status, message = "fail", "Your code called exit() or sys.exit() during this check. Remove that call."
        except Exception as error:  # a value of a kind the check did not expect: report it, do not crash
            status, message = "fail", (f"The check could not use what your code returned ({type(error).__name__}: "
                                       f"{error}). Compare the type and shape of your result with the spec.")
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

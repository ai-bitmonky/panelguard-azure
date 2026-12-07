"""Automatic checks for the steps of this card.

    python checks.py              check starter.py (your file)
    python checks.py buggy.py     check another file
    python checks.py --json       print the result as JSON (the browser page uses this)

Do not change this file. When a check fails, its message says what is wrong. It does not show the code.
"""
import json
from decimal import ROUND_HALF_UP, Decimal
import math
import numbers
import re
import sys
import textwrap
from pathlib import Path

HERE = Path(__file__).resolve().parent
TITLE = "Sigmoid: score to probability"
STEPS = [(1, "probability"), (2, "worksheet"), (3, "sigmoid_rows")]
NEEDS = {3: [(1, "probability"), (2, "worksheet")]}  # step -> earlier steps whose functions it may use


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


# ---- Step checks -----------------------------------------------------------------------------------
def fmt(value):
    """Like show(), also inside dicts and lists: floats with at most 4 decimals."""
    if isinstance(value, dict):
        return "{" + ", ".join(f"{k!r}: {fmt(v)}" for k, v in value.items()) + "}"
    if isinstance(value, list):
        return "[" + ", ".join(fmt(v) for v in value) + "]"
    if isinstance(value, tuple):
        return "(" + ", ".join(fmt(v) for v in value) + ("," if len(value) == 1 else "") + ")"
    return show(value)


def _r2(x):
    return float(Decimal(repr(x)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def check_1(names):
    for z in (0.0, -0.25, 0.25, 0.75, 2.0, -3.0):
        want = 1 / (1 + math.exp(-z))
        got = call(names, "probability", z)
        if close(got, want, 1e-6):
            continue
        start = f"probability({show(z)}) returned {show(got, want)}, expected {show(want, got)}."
        if not is_number(got):
            raise Fail(f"probability({show(z)}) returned {show(got)}. Return one number between 0 and 1.")
        if not 0 < got < 1:
            raise Fail(f"probability({show(z)}) returned {show(got)}. A probability must be between 0 and 1. "
                       "Check the brackets: 1 is divided by the whole sum (1 + exp(-z)).")
        if close(got, 1 - want, 1e-6):
            raise Fail(f"{start} Your result is 1 - p: here a higher score gives a lower probability. "
                       "A score above 0 must give a probability above 0.5. Check the sign of z inside exp.")
        if close(got, round(want, 2)) or close(got, round(want, 3)) or close(got, _r2(want)):
            raise Fail(f"{start} The probability is rounded. Return the full value. "
                       "The program rounds only when it prints.")
        if close(got, want, 1e-3):
            raise Fail(f"probability({show(z)}) returned {got!r}, expected {want!r}. Your value is close, but not exact. "
                       "Use math.exp, not a rounded value of e such as 2.718.")
        raise Fail(f"{start} The probability is p = 1 / (1 + exp(-z)).")


def check_2(names):
    # z = 0.514 and z = 0.51: d = 1.60 and 1 / d = 0.625, a half. 0.514 finds round(), 0.51 finds rounding only once.
    for z in (-0.25, 0.25, 0.75, 0.0, -2.0, 0.514, 0.51):
        e = _r2(math.exp(-z))
        d = _r2(1 + e)
        want = (e, d, _r2(1 / d))
        got = call(names, "worksheet", z)
        shown = f"worksheet({show(z)}) returned {show(got, want)}, expected {show(want, got)}."
        if not isinstance(got, (tuple, list)) or len(got) != 3:
            raise Fail(f"worksheet({show(z)}) returned {show(got)}. Return a tuple of three values: (e, d, p).")
        got = tuple(got)
        if all(close(g, x) for g, x in zip(got, want)):
            continue
        if close(got[0], math.exp(-z)) and not close(e, math.exp(-z)):
            raise Fail(f"{shown} e is not rounded. Round every operation with round2.")
        if close(got[0], _r2(math.exp(z))):
            raise Fail(f"{shown} e is exp(z). The worksheet computes exp(-z): note the minus sign.")
        if close(got[0], e) and close(got[1], 1 + math.exp(-z)):
            raise Fail(f"{shown} d is not rounded, or it uses the exact exp(-z). Operation 2 is round2(1 + e) "
                       "with the rounded e.")
        if close(got[0], e) and close(got[1], d) and close(got[2], 1 / d):
            raise Fail(f"{shown} p is not rounded. Operation 3 is round2(1 / d).")
        if close(got[2], _r2(1 / (1 + math.exp(-z)))) and not close(got[2], want[2]):
            raise Fail(f"{shown} p was rounded only once, from the exact value. The worksheet rounds every "
                       "operation and uses the rounded results.")
        if close(got[0], e) and close(got[1], d) and close(got[2], round(1 / d, 2)) and not close(got[2], want[2]):
            raise Fail(f"{shown} 1 / {show(d)} = {show(1 / d)} is rounded down. Python's round() rounds a half to the "
                       "even digit. The worksheet rounds half up: use round2.")
        raise Fail(f"{shown} e = round2(exp(-z)), d = round2(1 + e), p = round2(1 / d).")


def check_3(names):
    panels = [{"id": "P101", "readings": (1, 3)}, {"id": "P102", "readings": (2, 4)},
              {"id": "P900", "readings": (0, 6, 3)}, {"id": "P901", "readings": (1, 2, 2)}]
    for w, b in ((0.5, -1.25), (1.0, -2.0)):
        got = call(names, "sigmoid_rows", [dict(p) for p in panels], w, b)
        if not isinstance(got, list) or len(got) != len(panels) or not all(isinstance(r, dict) for r in got):
            raise Fail(f"sigmoid_rows returned {fmt(got)}. Return a list with one dict per panel.")
        for panel, row in zip(panels, got):
            shown = f"sigmoid_rows(..., {show(w)}, {show(b)}) gave for {panel['id']}: {fmt(row)}."
            if set(row) != {"panel", "z", "p", "sheet_p"}:
                raise Fail(f"{shown} Each dict must have exactly the keys 'panel', 'z', 'p' and 'sheet_p'.")
            if row["panel"] != panel["id"]:
                raise Fail(f"{shown} The rows must be in the order of the panels, with 'panel' = the panel id.")
            z = w * (sum(panel["readings"]) / len(panel["readings"])) + b
            if not close(row["z"], z):
                if close(row["z"], 0.5 * (sum(panel["readings"]) / len(panel["readings"])) - 1.25):
                    raise Fail(f"{shown} 'z' uses W and B from the top of the file. Use the parameters w and b.")
                raise Fail(f"{shown} 'z' must be score(feature(readings), w, b) = {show(z)}, not rounded.")
            own_p = call(names, "probability", z)
            own_sheet = call(names, "worksheet", z)
            if isinstance(row["sheet_p"], (tuple, list)):
                raise Fail(f"{shown} 'sheet_p' is the whole tuple of the worksheet. Use only its last value, p.")
            if not close(row["p"], own_p):
                raise Fail(f"{shown} 'p' must be probability(z), the exact value.")
            if not close(row["sheet_p"], own_sheet[2]):
                raise Fail(f"{shown} 'sheet_p' must be the last value of worksheet(z).")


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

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
TITLE = "A probability describes a label"
STEPS = [(1, "class_probabilities"), (2, "table_rows"), (3, "side_of_half")]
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


def _sig(z):
    return 1 / (1 + math.exp(-z))


def check_1(names):
    for z in (0.75, 0.0, -3.0, 3.0, 1.0):
        p = _sig(z)
        got = call(names, "class_probabilities", z)
        shown = f"class_probabilities({show(z)}) returned {fmt(got)}."
        if not isinstance(got, dict) or set(got) != {"damaged", "accepted"}:
            raise Fail(f"{shown} Return a dict with exactly the keys 'damaged' and 'accepted'.")
        if close(got["damaged"], p, 1e-7) and close(got["accepted"], 1 - p, 1e-7):
            continue
        if close(got["damaged"], 1 - p, 1e-7) and close(got["accepted"], p, 1e-7):
            raise Fail(f"{shown} The labels are swapped. The sigmoid gives the probability of damaged (y = 1). "
                       "accepted gets 1 - p.")
        if is_number(got["damaged"]) and is_number(got["accepted"]) and not close(got["damaged"] + got["accepted"], 1):
            raise Fail(f"{shown} The two probabilities must add up to 1: accepted = 1 - p.")
        if close(got["damaged"], round(p, 2)) or close(got["damaged"], round(p, 4)):
            raise Fail(f"{shown} The values are rounded. Return the full values.")
        raise Fail(f"{shown} damaged = probability(z) = {show(p)}, accepted = 1 - p.")


def check_2(names):
    for zs in ([-6, -1, 0, 3], [2, -0.5]):
        got = call(names, "table_rows", list(zs))
        if not isinstance(got, list) or len(got) != len(zs) or not all(isinstance(r, dict) for r in got):
            raise Fail(f"table_rows returned {fmt(got)}. Return a list with one dict per score.")
        _check_rows(zs, got)


def _check_rows(zs, got):
    for z, row in zip(zs, got):
        p = _sig(z)
        shown = f"For z = {z} your row is {fmt(row)}."
        if set(row) != {"z", "p", "percent"}:
            raise Fail(f"{shown} Each dict must have exactly the keys 'z', 'p' and 'percent'.")
        if row["z"] != z:
            raise Fail(f"{shown} 'z' must be the score, in the order of the list {zs}.")
        if not close(row["p"], p, 1e-7):
            if close(row["p"], 1 - p, 1e-7):
                raise Fail(f"{shown} 'p' is 1 - p. The table shows the probability of damaged: probability(z).")
            if close(row["p"], round(p, 4)) or close(row["p"], round(p, 2)):
                raise Fail(f"{shown} 'p' is rounded. Return the full value: the program rounds when it prints.")
            raise Fail(f"{shown} 'p' must be probability(z) = {show(p)}.")
        if not close(row["percent"], 100 * p, 1e-7):
            if close(row["percent"], p):
                raise Fail(f"{shown} 'percent' must be 100 * p, not p.")
            raise Fail(f"{shown} 'percent' must be 100 * p = {show(100 * p)}, not rounded.")


def check_3(names):
    cases = [(-3, "below 0.50"), (0, "at 0.50"), (3, "above 0.50"), (-0.25, "below 0.50"), (0.0, "at 0.50"),
             (-800, "below 0.50"), (800, "above 0.50")]
    for z, want in cases:
        try:
            got = call(names, "side_of_half", z)
        except Fail as problem:
            if "OverflowError" in str(problem):
                raise Fail(f"side_of_half({z}) stopped with OverflowError: exp of a very large number. "
                           "Use only the sign of z, without exp.") from None
            raise
        if got == want:
            continue
        start = f"side_of_half({z}) returned {show(got, want)}, expected {show(want, got)}."
        if got not in ("below 0.50", "at 0.50", "above 0.50"):
            raise Fail(f"{start} Return one of three texts: 'below 0.50', 'at 0.50', 'above 0.50'.")
        if z == 0:
            raise Fail(f"{start} At z = 0 the probability is exactly 0.50.")
        raise Fail(f"{start} A negative score gives p below 0.50, a positive score gives p above 0.50.")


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

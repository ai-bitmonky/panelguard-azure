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
TITLE = "Declared starting state"
STEPS = [(1, "weight_gradient"), (2, "start_report"), (3, "compare_starts")]
NEEDS = {2: [(1, "weight_gradient")], 3: [(2, "start_report")]}  # step -> earlier steps whose functions it may use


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
    cases = [((0.3, 1, 4.0), -2.8), ((0.5, 0, 2.0), 1.0), ((0.4378234991142019, 0, 2.0), 0.8756469982284038),
             ((0.9, 1, 0.0), 0.0), ((0.25, 0, 3.0), 0.75)]
    for (p, y, f), want in cases:
        got = call(names, "weight_gradient", p, y, f)
        if close(got, want):
            continue
        start = f"weight_gradient({show(p)}, {y}, {show(f)}) returned {fmt(got)}, expected {show(want)}."
        if not is_number(got):
            raise Fail(f"weight_gradient({show(p)}, {y}, {show(f)}) returned {fmt(got)}. Return one number.")
        if close(got, -want):
            raise Fail(f"{start} The sign is wrong. The gradient is (p - y) * f: the label is subtracted from p.")
        if close(got, p - y * f):
            raise Fail(f"{start} Brackets are missing: Python computed p - (y * f). Write (p - y) * f.")
        if close(got, p - y):
            raise Fail(f"{start} The feature f is missing. Multiply the difference (p - y) by f.")
        if close(got, p * f):
            raise Fail(f"{start} The label y is not used. The gradient is (p - y) * f.")
        if close(got, round(want, 2)) or close(got, round(want, 3)):
            raise Fail(f"{start} The gradient is rounded. Return the full value.")
        raise Fail(f"{start} The gradient of w is g_w = (p - y) * f.")


def check_2(names):
    cases = [({"panel": "P101", "f": 2.0, "y": 0}, 0.5, -1.25), ({"panel": "P101", "f": 2.0, "y": 0}, 0.0, 0.0),
             ({"panel": "P777", "f": 3.0, "y": 1}, 0.2, 0.1)]
    for record, w, b in cases:
        before = dict(record)
        got = call(names, "start_report", record, w, b)
        shown = f"start_report({fmt(before)}, {show(w)}, {show(b)}) returned {fmt(got)}."
        if record != before:
            raise Fail(f"start_report changed the record to {fmt(record)}. The record is fixed: "
                       "do not change f or y.")
        if not isinstance(got, dict):
            raise Fail(f"{shown} Return a dict with the keys 'w', 'b', 'z', 'p' and 'g_w'.")
        if set(got) != {"w", "b", "z", "p", "g_w"}:
            raise Fail(f"{shown} The dict must have exactly the keys 'w', 'b', 'z', 'p' and 'g_w'.")
        f, y = record["f"], record["y"]
        z = w * f + b
        p = _sig(z)
        if not (close(got["w"], w) and close(got["b"], b)):
            raise Fail(f"{shown} 'w' and 'b' must be the declared values that the function gets.")
        if not close(got["z"], z):
            raise Fail(f"{shown} 'z' must be score(f, w, b) = {show(z)}, with f from the record.")
        if not close(got["p"], p, 1e-6):
            raise Fail(f"{shown} 'p' must be probability(z) = {show(p)}, not rounded.")
        if close(got["g_w"], (p - y) * w) and not close(w, f):
            raise Fail(f"{shown} 'g_w' uses the weight w instead of the feature f. "
                       "The gradient is weight_gradient(p, y, f) with f from the record.")
        if not close(got["g_w"], (p - y) * f, 1e-6):
            raise Fail(f"{shown} 'g_w' must be weight_gradient(p, y, f) = {show((p - y) * f)}, "
                       "with y and f from the record.")


def check_3(names):
    record = {"panel": "P101", "f": 2.0, "y": 0}
    starts = [(0.0, 0.0), (0.5, -1.25), (1.0, -1.0)]
    got = call(names, "compare_starts", dict(record), list(starts))
    if not isinstance(got, list):
        raise Fail(f"compare_starts returned {fmt(got)}. Return a list with one report per start.")
    if len(got) != len(starts):
        raise Fail(f"compare_starts returned {len(got)} reports for {len(starts)} starts. "
                   "Return one report for each (w, b) pair.")
    for k, ((w, b), report) in enumerate(zip(starts, got)):
        if not isinstance(report, dict) or "w" not in report or "b" not in report:
            raise Fail(f"Report {k + 1} is {fmt(report)}. Each item must be start_report(record, w, b).")
        if not (close(report["w"], w) and close(report["b"], b)):
            if any(close(r.get("w"), w) for r in got if isinstance(r, dict)):
                raise Fail("The reports are not in the order of the starts. Keep the order of starts.")
            raise Fail(f"Report {k + 1} has w = {show(report['w'])}, b = {show(report['b'])}, but start {k + 1} is "
                       f"({show(w)}, {show(b)}). Use each declared start as it is: do not change w or b between "
                       "the starts.")
        own = call(names, "start_report", dict(record), w, b)
        if report != own:
            raise Fail(f"Report {k + 1} has g_w = {show(report.get('g_w'))}. Each report must be "
                       "start_report(record, w, b) for the same fixed record.")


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

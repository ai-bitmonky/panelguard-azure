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
TITLE = "Follow the score"
STEPS = [(1, "weighted"), (2, "score"), (3, "trace")]
NEEDS = {2: [(1, "weighted")], 3: [(1, "weighted"), (2, "score")]}  # step -> earlier steps whose functions it may use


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
def check_1(names):
    cases = [((2.0, 0.5), 1.0), ((3.0, 0.5), 1.5), ((4.0, 2.0), 8.0), ((1.3, 0.37), 0.481), ((2.0, -1.0), -2.0)]
    for (f, w), want in cases:
        got = call(names, "weighted", f, w)
        if close(got, want):
            continue
        start = f"weighted({show(f)}, {show(w)}) returned {show(got, want)}, expected {show(want, got)}."
        if not is_number(got):
            raise Fail(f"weighted({show(f)}, {show(w)}) returned {show(got)}. Return one number: w * f.")
        if close(got, 0.5 * f) and w != 0.5:
            raise Fail(f"{start} Your function uses W = 0.50 from the top of the file or the number 0.5. "
                       "Use the parameter w.")
        if close(got, f + w):
            raise Fail(f"{start} w was added to f. The weight multiplies the feature: w * f.")
        if close(got, round(want, 2)) or close(got, round(want, 1)):
            raise Fail(f"{start} The result is rounded. Return the full value.")
        raise Fail(f"{start} The weighted contribution is w * f.")


def check_2(names):
    cases = [((2.0, 0.5, -1.25), -0.25), ((3.0, 0.5, -1.25), 0.25), ((4.0, 2.0, 1.0), 9.0),
             ((1.3, 0.37, 0.1), 0.581), ((2.0, 0.5, 0.0), 1.0)]
    for (f, w, b), want in cases:
        got = call(names, "score", f, w, b)
        if close(got, want):
            continue
        start = f"score({show(f)}, {show(w)}, {show(b)}) returned {show(got, want)}, expected {show(want, got)}."
        if not is_number(got):
            raise Fail(f"score({show(f)}, {show(w)}, {show(b)}) returned {show(got)}. Return one number: z.")
        given_w, given_b = names.get("W"), names.get("B")
        if is_number(given_w) and is_number(given_b) and (
                close(got, given_w * f + given_b) or close(got, w * f + given_b) or close(got, given_w * f + b)):
            raise Fail(f"{start} Your function uses W or B from the top of the file. "
                       "Use the parameters w and b: the checks call the function with other numbers.")
        if close(got, w * (f + b)):
            raise Fail(f"{start} The bias was added before the multiplication. The weight multiplies only f. "
                       "Then add b.")
        if close(got, w * f - b):
            raise Fail(f"{start} The bias was subtracted. Add b (here b is already a negative number).")
        if close(got, round(want, 2)) or close(got, round(want, 1)):
            raise Fail(f"{start} The score is rounded. Return the full value.")
        raise Fail(f"{start} The raw score is z = w * f + b.")


def check_3(names):
    for readings, w, b in (((1, 3), 0.5, -1.25), ((3, 5), 0.5, -1.25), ((2, 4, 9), 2.0, 1.0), ((1.3, 2.4), 0.37, 0.1)):
        got = call(names, "trace", readings, w, b)
        f = sum(readings) / len(readings)
        own_wf = call(names, "weighted", f, w)
        own_z = call(names, "score", f, w, b)
        want = [("f", f), ("wf", own_wf), ("z", own_z)]
        shown = f"trace({show(readings)}, {show(w)}, {show(b)}) returned {show(got)}."
        if not isinstance(got, list) or not all(isinstance(x, tuple) and len(x) == 2 for x in got):
            raise Fail(f"{shown} Return a list of three (name, value) pairs.")
        if [n for n, _ in got] != ["f", "wf", "z"]:
            raise Fail(f"{shown} The names must be 'f', 'wf' and 'z', in this order.")
        for (name, value), (_, expected) in zip(got, want):
            if not close(value, expected):
                if name == "f" and is_number(value) and close(value, sum(readings)):
                    raise Fail(f"{shown} f is the sum of the readings. f is their mean: use feature(readings).")
                if name != "f" and is_number(value) and (close(value, w * sum(readings)) or
                                                          close(value, w * sum(readings) + b)):
                    raise Fail(f"{shown} '{name}' was computed with the readings, not with f. "
                               "Compute f first, then use f.")
                if is_number(value) and (close(value, round(expected, 2)) or close(value, round(expected, 1))):
                    raise Fail(f"{shown} '{name}' is rounded. Return the full value: the program rounds only when it "
                               "prints.")
                raise Fail(f"{shown} The value of '{name}' should be {show(expected)}. Use feature, weighted and "
                           "score, and do not round.")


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

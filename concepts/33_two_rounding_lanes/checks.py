"""Automatic checks for the steps of this card.

    python checks.py              check starter.py (your file)
    python checks.py buggy.py     check another file
    python checks.py --json       print the result as JSON (the browser page uses this)

Do not change this file. When a check fails, its message says what is wrong. It does not show the code.
"""
import json
import math
from decimal import Decimal, ROUND_HALF_UP
import numbers
import re
import sys
import textwrap
from pathlib import Path

HERE = Path(__file__).resolve().parent
TITLE = "Two rounding lanes for one update"
STEPS = [(1, "round_half_up"), (2, "exact_update"), (3, "worksheet_update")]
NEEDS = {3: [(1, 'round_half_up')]}  # step -> earlier steps whose functions it may use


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
def _r(x):
    return float(Decimal(str(x)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def check_1(names):
    cases = [(0.215, 0.22), (0.115, 0.12), (-0.085, -0.09), (2.675, 2.68), (0.286667, 0.29), (-1.363333, -1.36),
             (0.4, 0.4), (-0.215, -0.22), (1.005, 1.01)]
    for x, want in cases:
        got = call(names, "round_half_up", x)
        if is_number(got) and abs(got - want) < 1e-12:
            continue
        start = f"round_half_up({show(x)}) returned {show(got, want)}, expected {show(want, got)}."
        if not is_number(got):
            raise Fail(f"round_half_up({show(x)}) returned {show(got)}. Return a float.")
        if x < 0 and is_number(got) and abs(got - (want + 0.01)) < 1e-9:
            raise Fail(f"{start} A negative midpoint goes away from zero: -0.085 gives -0.09. "
                       "math.floor(x * 100 + 0.5) and ROUND_HALF_EVEN do not do this; ROUND_HALF_UP does.")
        if is_number(got) and abs(got - (want - 0.01)) < 1e-9 and x > 0:
            raise Fail(f"{start} The midpoint was rounded down. The float {x!r} is stored a little below the midpoint, "
                       "so round(), Decimal(x) and similar shortcuts round it down. Use Decimal(str(x)) with ROUND_HALF_UP.")
        if is_number(got) and abs(got - x) < 1e-12:
            raise Fail(f"{start} The value is not rounded. Round to 2 decimals.")
        raise Fail(f"{start} Round to 2 decimals; a midpoint goes away from zero.")


def check_2(names):
    for old, grad, alpha in ((0.5, 1.28 / 3, 0.5), (-1.25, 0.68 / 3, 0.5), (0.28, -0.17, 0.5), (1.0, 2.0, 0.1)):
        want = old - alpha * grad
        got = call(names, "exact_update", old, grad, alpha)
        if close(got, want):
            continue
        start = f"exact_update({show(old)}, {show(grad)}, {show(alpha)}) returned {show(got, want)}, expected {show(want, got)}."
        if not is_number(got):
            raise Fail(f"exact_update({show(old)}, {show(grad)}, {show(alpha)}) returned {show(got)}. Return one number.")
        if close(got, old + alpha * grad):
            raise Fail(f"{start} You added the step. Training moves against the gradient: subtract alpha * grad.")
        if close(got, old - grad):
            raise Fail(f"{start} The learning rate is missing. The step is alpha * grad.")
        if close(got, _r(want)) or close(got, round(want, 4)):
            raise Fail(f"{start} The result is rounded. The exact lane does not round.")
        if close(got, alpha * grad):
            raise Fail(f"{start} This is the step. Subtract it from the old value.")
        raise Fail(f"{start} new = old - alpha * grad.")


def check_3(names):
    for old, grad, alpha in ((0.5, 1.28 / 3, 0.5), (-1.25, 0.68 / 3, 0.5), (0.28, -0.51 / 3, 0.5), (0.5, 1.28 / 3, 0.1)):
        g = _r(grad)
        step = _r(alpha * g)
        want = _r(old - step)
        got = call(names, "worksheet_update", old, grad, alpha)
        if is_number(got) and abs(got - want) < 1e-9:
            continue
        try:  # the same three operations with your Step 1: a wrong Step 1 is reported there
            rh = names["round_half_up"]
            own = rh(old - rh(alpha * rh(grad)))
        except Exception:
            own = None
        if is_number(got) and is_number(own) and abs(got - own) < 1e-9:
            continue
        start = f"worksheet_update({show(old)}, {show(grad)}, {show(alpha)}) returned {show(got, want)}, expected {show(want, got)}."
        if not is_number(got):
            raise Fail(f"worksheet_update({show(old)}, {show(grad)}, {show(alpha)}) returned {show(got)}. Return one number.")
        if abs(got - _r(old - alpha * grad)) < 1e-9 or abs(got - _r(old - _r(alpha * grad))) < 1e-9:
            raise Fail(f"{start} The worksheet rounds every operation. Operation 1 rounds the gradient "
                       f"({show(grad)} -> {g:.2f}); operation 2 rounds the step; operation 3 rounds the new value.")
        if abs(got - _r(old + step)) < 1e-9:
            raise Fail(f"{start} You added the step. Subtract it: new = old - step.")
        if abs(got - (old - alpha * grad)) < 1e-9:
            raise Fail(f"{start} Nothing is rounded. Use round_half_up after every operation.")
        raise Fail(f"{start} g = round_half_up(grad); step = round_half_up(alpha * g); new = round_half_up(old - step).")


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

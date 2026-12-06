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
TITLE = "Two local slopes: dL/dp and dp/dz"
STEPS = [(1, "loss_slope"), (2, "sigmoid_slope"), (3, "approx_change")]
NEEDS = {}  # step -> earlier steps whose functions it may use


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
def check_1(names):
    for p in (0.68, 0.5, 0.1, 0.9):
        want = -1 / p
        got = call(names, "loss_slope", p)
        if close(got, want):
            continue
        start = f"loss_slope({show(p)}) returned {show(got)}, expected {show(want)}."
        if not is_number(got):
            raise Fail(f"loss_slope({show(p)}) returned {show(got)}. Return one number.")
        if close(got, 1 / p):
            raise Fail(f"{start} The sign is missing. The loss is -ln(p), so its slope is -1/p: negative.")
        if close(got, -math.log(p)):
            raise Fail(f"{start} This is the loss -ln(p) itself. Return its slope, the derivative with respect to p.")
        if close(got, 1 / (1 - p)):
            raise Fail(f"{start} This is the slope for a panel with label 0, where the loss is -ln(1 - p). "
                       "Here the label is 1 and the loss is -ln(p).")
        if close(got, round(want, 2)) or close(got, round(want, 4)):
            raise Fail(f"{start} The slope is rounded. Return the full value.")
        raise Fail(f"{start} The slope of L = -ln(p) is -1/p.")


def check_2(names):
    for p in (0.68, 0.5, 0.44, 0.1):
        want = p * (1 - p)
        got = call(names, "sigmoid_slope", p)
        if close(got, want):
            continue
        start = f"sigmoid_slope({show(p)}) returned {show(got)}, expected {show(want)}."
        if not is_number(got):
            raise Fail(f"sigmoid_slope({show(p)}) returned {show(got)}. Return one number.")
        s = 1 / (1 + math.exp(-p))
        if close(got, s * (1 - s)):
            raise Fail(f"{start} You applied the sigmoid to p. The input is already the probability, so use p directly: p(1 - p).")
        if close(got, 1 - p):
            raise Fail(f"{start} This is 1 - p only. Multiply it by p.")
        if close(got, p * (1 + p)):
            raise Fail(f"{start} The second factor is 1 - p, not 1 + p.")
        if close(got, round(want, 2)) or close(got, round(want, 3)):
            raise Fail(f"{start} The slope is rounded. Return the full value.")
        raise Fail(f"{start} The slope of the sigmoid is p(1 - p).")


def check_3(names):
    for slope, dx in ((0.2176, 0.001), (-1.4706, 0.001), (2.0, -0.05), (0.3, 0.2)):
        want = slope * dx
        got = call(names, "approx_change", slope, dx)
        if close(got, want):
            continue
        start = f"approx_change({show(slope)}, {show(dx)}) returned {show(got)}, expected {show(want)}."
        if not is_number(got):
            raise Fail(f"approx_change({show(slope)}, {show(dx)}) returned {show(got)}. Return one number.")
        if close(got, slope / dx):
            raise Fail(f"{start} You divided. The change is the slope times the small change dx.")
        if close(got, slope + dx):
            raise Fail(f"{start} You added. The change is the slope times the small change dx.")
        if close(got, abs(want)):
            raise Fail(f"{start} The sign is lost. A negative slope gives a negative change.")
        raise Fail(f"{start} The predicted change is slope * dx.")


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

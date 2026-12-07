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
TITLE = "Change only w: estimate its gradient"
STEPS = [(1, "loss_change"), (2, "slope_estimate"), (3, "trial_table")]
NEEDS = {2: [(1, 'loss_change')], 3: [(2, 'slope_estimate')]}  # step -> earlier steps whose functions it may use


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


def rounded(got, want):
    """True when got is want rounded to 1 to 8 decimals."""
    return is_number(got) and any(math.isclose(got, round(want, n), rel_tol=1e-12, abs_tol=1e-15) for n in range(1, 9))


# ---- Step checks ---------------------------------------------------------------------------------
def _loss(names):
    func = names.get("mean_loss")
    if not callable(func):
        raise Fail("The given function mean_loss is missing. Do not delete the given part of the file.")
    return func


def check_1(names):
    ml = _loss(names)
    for w, b, d in [(0.5, -1.25, 0.1), (0.5, -1.25, 0.01), (0.2, 0.3, 0.05), (-0.4, 1.0, 0.2), (-0.5, 0.0, 0.1)]:
        want = ml(w + d, b) - ml(w, b)
        got = call(names, "loss_change", w, b, d)
        if close(got, want):
            continue
        start = f"loss_change({show(w)}, {show(b)}, {show(d)}) returned {show(got, want)}, expected {show(want, got)}."
        if not is_number(got):
            raise Fail(f"loss_change({show(w)}, {show(b)}, {show(d)}) returned {show(got)}. Return one number: new loss minus old loss.")
        if close(got, -want):
            raise Fail(f"{start} The sign is reversed: compute the new loss (at w + delta) minus the old loss (at w).")
        if close(got, ml(w + d, b)):
            raise Fail(f"{start} This is the new loss itself. Subtract the old loss mean_loss(w, b).")
        if close(got, ml(w, b + d) - ml(w, b)):
            raise Fail(f"{start} You changed b. In this card only w changes: b stays the same in both calls.")
        if close(got, ml(w + d, b + d) - ml(w, b)):
            raise Fail(f"{start} You changed w and b together. Change only w.")
        if (w, b) != (0.5, -1.25) and (close(got, ml(0.5 + d, -1.25) - ml(0.5, -1.25))
                                       or close(got, ml(0.5 + d, -1.25) - ml(w, b))):
            raise Fail(f"{start} Your function uses W and B from the top of the file. Use the parameters w and b.")
        if rounded(got, want):
            raise Fail(f"{start} The result is rounded. Return the full value: the changes are very small.")
        raise Fail(f"{start} Return mean_loss(w + delta, b) - mean_loss(w, b).")


def check_2(names):
    ml = _loss(names)
    for w, b, d in [(0.5, -1.25, 0.1), (0.5, -1.25, 0.001), (0.2, 0.3, 0.05), (-0.5, 0.0, 0.1)]:
        change = ml(w + d, b) - ml(w, b)
        want = change / d
        got = call(names, "slope_estimate", w, b, d)
        if close(got, want, 1e-7):
            continue
        start = f"slope_estimate({show(w)}, {show(b)}, {show(d)}) returned {show(got, want)}, expected {show(want, got)}."
        if not is_number(got):
            raise Fail(f"slope_estimate({show(w)}, {show(b)}, {show(d)}) returned {show(got)}. Return one number.")
        if close(got, change):
            raise Fail(f"{start} This is the change of the loss. Divide it by delta to get the change per unit of w.")
        if close(got, change * d):
            raise Fail(f"{start} You multiplied by delta. Divide by delta.")
        if close(got, change / (w + d)):
            raise Fail(f"{start} You divided by w + delta. Divide by delta, the size of the trial step.")
        if close(got, -want, 1e-7):
            raise Fail(f"{start} The sign is reversed. Use new loss minus old loss, divided by delta.")
        if close(got, (ml(w + d, b) - ml(w - d, b)) / (2 * d), 1e-7):
            raise Fail(f"{start} This is the central difference. Here use the forward difference: "
                       "(L(w + delta, b) - L(w, b)) / delta.")
        if rounded(got, want):
            raise Fail(f"{start} The result is rounded. Return the full value.")
        raise Fail(f"{start} Return (mean_loss(w + delta, b) - mean_loss(w, b)) / delta.")


def check_3(names):
    ml = _loss(names)
    for w, b, deltas in [(0.5, -1.25, [0.1, 0.01, 0.001]), (0.2, 0.3, [0.2, 0.05])]:
        got = call(names, "trial_table", w, b, list(deltas))
        shown = f"trial_table({show(w)}, {show(b)}, {deltas})"
        if not isinstance(got, (list, tuple)) or len(got) != len(deltas):
            raise Fail(f"{shown} returned {show(got) if not isinstance(got, list) else str(len(got)) + ' rows'}. "
                       f"Return a list with one row per delta: {len(deltas)} rows.")
        for i, (d, row) in enumerate(zip(deltas, got)):
            if not isinstance(row, (list, tuple)) or len(row) != 5 or not all(is_number(v) for v in row):
                raise Fail(f"{shown}: row {i + 1} is {row!r}. Each row is a tuple of 5 numbers: "
                           "(delta, w_new, L_new, dL, slope).")
            want = (d, w + d, ml(w + d, b), ml(w + d, b) - ml(w, b), (ml(w + d, b) - ml(w, b)) / d)
            if all(close(g, x, 1e-7) for g, x in zip(row, want)):
                continue
            start = f"{shown}: row {i + 1} (delta = {show(d)}) is {show(tuple(row), want)}, expected {show(want, tuple(row))}."
            if all(close(g, x, 1e-7) or rounded(g, x) for g, x in zip(row, want)):
                raise Fail(f"{start} The row is rounded. Return the full values; only the printed table rounds them.")
            if i > 0 and close(row[1], w + sum(deltas[:i + 1])):
                raise Fail(f"{start} w_new is {show(row[1])}: the trials add up. Every trial must start from the same w. "
                           "Do not change w inside the loop.")
            if close(row[3], want[4], 1e-7) and close(row[4], want[3], 1e-7):
                raise Fail(f"{start} dL and slope are swapped. The order in the tuple is (delta, w_new, L_new, dL, slope).")
            if close(row[1], want[1]) and not close(row[3], want[3], 1e-7) and close(row[2], want[2], 1e-7):
                raise Fail(f"{start} dL is wrong although w_new and L_new are right. dL must compare L_new with the loss "
                           "at the start value w. Do not change w inside the loop.")
            if close(row[0], d) and not close(row[1], want[1]):
                raise Fail(f"{start} w_new must be w + delta.")
            if [close(g, x, 1e-7) for g, x in zip(row, want)] == [True, True, True, True, False]:
                raise Fail(f"{start} Only the slope is wrong. slope = dL / delta.")
            raise Fail(f"{start} The order in the tuple is (delta, w_new, L_new, dL, slope).")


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

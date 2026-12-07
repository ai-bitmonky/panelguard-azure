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
TITLE = "Chain rule: multiply the two slopes"
STEPS = [(1, "chain_slope"), (2, "predicted_loss_change"), (3, "loss_after")]
NEEDS = {2: [(1, 'chain_slope')], 3: [(2, 'predicted_loss_change')]}  # step -> earlier steps whose functions it may use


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
def check_1(names):
    for p in (0.68, 0.5, 0.2, 0.9, 0.437823):
        want = (-1 / p) * (p * (1 - p))
        got = call(names, "chain_slope", p)
        if close(got, want):
            continue
        start = f"chain_slope({show(p)}) returned {show(got, want)}, expected {show(want, got)}."
        if not is_number(got):
            raise Fail(f"chain_slope({show(p)}) returned {show(got)}. Return one number.")
        if close(got, -1 / p + p * (1 - p)):
            raise Fail(f"{start} You added the two slopes. The chain rule multiplies them.")
        if close(got, -1 / p):
            raise Fail(f"{start} This is dL/dp only. Multiply it by dp/dz.")
        if close(got, p * (1 - p)):
            raise Fail(f"{start} This is dp/dz only. Multiply it by dL/dp.")
        if close(got, -want):
            raise Fail(f"{start} The sign is reversed. dL/dp is negative and dp/dz is positive, so the product is negative.")
        if close(got, (-1 / p) / (p * (1 - p))) or close(got, (p * (1 - p)) / (-1 / p)):
            raise Fail(f"{start} You divided one slope by the other. Multiply them.")
        if rounded(got, want):
            raise Fail(f"{start} The result is rounded. Return the full value.")
        raise Fail(f"{start} dL/dz = loss_slope(p) * sigmoid_slope(p).")


def check_2(names):
    for p, dz in ((0.68, 0.001), (0.5, 0.01), (0.2, -0.002), (0.437823, 0.001)):
        g = -(1 - p)
        want = g * dz
        got = call(names, "predicted_loss_change", p, dz)
        if close(got, want):
            continue
        start = f"predicted_loss_change({show(p)}, {show(dz)}) returned {show(got, want)}, expected {show(want, got)}."
        if not is_number(got):
            raise Fail(f"predicted_loss_change({show(p)}, {show(dz)}) returned {show(got)}. Return one number.")
        if close(got, (-1 / p) * dz):
            raise Fail(f"{start} You used only dL/dp. The score change dz first changes p, so use the whole chain: "
                       "dL/dz from Step 1.")
        if close(got, p * (1 - p) * dz):
            raise Fail(f"{start} This is the change of p, not the change of the loss. Use dL/dz from Step 1.")
        if close(got, g):
            raise Fail(f"{start} This is the slope itself. Multiply it by dz.")
        if close(got, g / dz):
            raise Fail(f"{start} You divided by dz. Multiply by dz.")
        if rounded(got, want):
            raise Fail(f"{start} The result is rounded. Return the full value.")
        raise Fail(f"{start} The predicted change is chain_slope(p) * dz.")


def check_3(names):
    for p, dz in ((0.68, 0.001), (0.5, 0.01), (0.2, -0.002), (0.437823, 0.001)):
        change = -(1 - p) * dz
        want = -math.log(p) + change
        got = call(names, "loss_after", p, dz)
        if close(got, want):
            continue
        own = call(names, "predicted_loss_change", p, dz)  # your Step 2: a wrong Step 2 is reported there
        if is_number(own) and close(got, -math.log(p) + own):
            continue
        start = f"loss_after({show(p)}, {show(dz)}) returned {show(got, want)}, expected {show(want, got)}."
        if not is_number(got):
            raise Fail(f"loss_after({show(p)}, {show(dz)}) returned {show(got)}. Return one number.")
        if close(got, change):
            raise Fail(f"{start} This is only the change. Add it to the baseline loss -ln(p).")
        if close(got, math.log(p) + change):
            raise Fail(f"{start} The baseline loss is -ln(p), a positive number. Check the sign of the log.")
        if close(got, p + change):
            raise Fail(f"{start} You added the change to p. Add it to the loss -ln(p).")
        if close(got, -math.log(p) - change):
            raise Fail(f"{start} You subtracted the change. Add the predicted change (it is already negative here).")
        if rounded(got, want):
            raise Fail(f"{start} The result is rounded. Return the full value.")
        if close(got, -math.log(1 / (1 + math.exp(-(math.log(p / (1 - p)) + dz)))), 1e-7):
            raise Fail(f"{start} This is the exact loss after the change. Return the prediction: -ln(p) plus the "
                       "predicted change from Step 2.")
        raise Fail(f"{start} loss_after = -ln(p) + predicted_loss_change(p, dz).")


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

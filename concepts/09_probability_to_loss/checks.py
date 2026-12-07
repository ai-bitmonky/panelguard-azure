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
TITLE = "Probability to loss"
STEPS = [(1, "loss"), (2, "q_for_label"), (3, "loss_rows")]
NEEDS = {3: [(1, "loss"), (2, "q_for_label")]}  # step -> earlier steps whose functions it may use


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


def check_1(names):
    for q in (0.10, 0.50, 1.0, 0.01, 0.9, 0.4378):
        want = -math.log(q)
        got = call(names, "loss", q)
        if close(got, want, 1e-7):
            continue
        start = f"loss({show(q)}) returned {fmt(got)}, expected {show(want)}."
        if not is_number(got):
            raise Fail(f"loss({show(q)}) returned {fmt(got)}. Return one number: -ln(q).")
        if close(got, -want, 1e-7):
            raise Fail(f"{start} The minus sign is missing: ln(q) is negative for q below 1, and the loss is -ln(q).")
        if close(got, -math.log10(q), 1e-7):
            raise Fail(f"{start} This is the base-10 logarithm. The loss uses the natural logarithm: math.log.")
        if q < 1 and close(got, -math.log(1 - q), 1e-7):
            raise Fail(f"{start} The loss used 1 - q. loss(q) gets q already chosen: return -ln(q).")
        if close(got, round(want, 2)) or close(got, round(want, 3)):
            raise Fail(f"{start} The loss is rounded. Return the full value.")
        raise Fail(f"{start} The loss is -ln(q), with the natural logarithm math.log.")


def check_2(names):
    cases = [((0.9, 0), 0.1), ((0.9, 1), 0.9), ((0.44, 1), 0.44), ((0.44, 0), 0.56), ((0.3, 0), 0.7), ((0.3, 1), 0.3),
             ((0.4378, 0), 0.5622)]
    got = {args: call(names, "q_for_label", *args) for args, _ in cases}
    for (p, y), want in cases:
        value = got[(p, y)]
        if close(value, want):
            continue
        start = f"q_for_label({show(p)}, {y}) returned {show(value, want)}, expected {show(want, value)}."
        if not is_number(value):
            raise Fail(f"q_for_label({show(p)}, {y}) returned {show(value)}. Return one number.")
        if close(got[(0.9, 0)], 0.9) and close(got[(0.9, 1)], 0.1):
            raise Fail(f"{start} The two cases are swapped. y = 1 (damaged) gives q = p. y = 0 (accepted) gives "
                       "q = 1 - p.")
        if all(close(got[a], a[0]) for a, _ in cases):
            raise Fail(f"{start} Your function always returns p. For y = 0, q = 1 - p.")
        if close(value, max(p, 1 - p)):
            raise Fail(f"{start} This is the larger side of the probability bar. q is the probability of the "
                       "recorded label y, also when it is the smaller side.")
        if close(value, round(want, 2)) or close(value, round(want, 1)):
            raise Fail(f"{start} q is rounded. Return the full value.")
        raise Fail(f"{start} y = 1 gives q = p. y = 0 gives q = 1 - p.")


def check_3(names):
    cases = [(0.9, 0), (0.5, 0), (0.9, 1), (0.25, 1)]
    got = call(names, "loss_rows", list(cases))
    if not isinstance(got, list) or len(got) != len(cases) or not all(isinstance(r, dict) for r in got):
        raise Fail(f"loss_rows returned {fmt(got)}. Return a list with one dict per (p, y) pair.")
    for (p, y), row in zip(cases, got):
        shown = f"For ({show(p)}, {y}) your row is {fmt(row)}."
        if set(row) != {"p", "y", "q", "loss"}:
            raise Fail(f"{shown} Each dict must have exactly the keys 'p', 'y', 'q' and 'loss'.")
        if not (close(row["p"], p) and row["y"] == y):
            raise Fail(f"{shown} 'p' and 'y' must be the values of the pair, in the same order as the cases.")
        own_q = call(names, "q_for_label", p, y)
        if not close(row["q"], own_q):
            raise Fail(f"{shown} 'q' must be q_for_label(p, y).")
        own_loss = call(names, "loss", own_q)
        if close(row["loss"], call(names, "loss", p)) and not close(p, own_q):
            raise Fail(f"{shown} 'loss' was computed from p. The loss is loss(q), with q from Step 2.")
        if not close(row["loss"], own_loss):
            raise Fail(f"{shown} 'loss' must be loss(q), not rounded.")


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

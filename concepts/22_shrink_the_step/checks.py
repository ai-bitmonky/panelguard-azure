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
TITLE = "Shrink the step for b"
STEPS = [(1, "trial_row"), (2, "trial_table"), (3, "rounded_mean_loss")]
NEEDS = {2: [(1, "trial_row")]}  # step -> earlier steps whose functions it may use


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


def s8(value):
    """A number with up to 8 decimals: these losses differ only in the third decimal or later."""
    if isinstance(value, float):
        text = f"{value:.8f}".rstrip("0")
        return text + "0" if text.endswith(".") else text
    return show(value)


def _loss(w, b, F=(2, 3, 4), Y=(0, 0, 1)):
    total = 0.0
    for f, y in zip(F, Y):
        p = 1 / (1 + math.exp(-(w * f + b)))
        total += -(y * math.log(p) + (1 - y) * math.log(1 - p))
    return total / len(F)


def _r2(x):
    return float(Decimal(repr(x)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def check_1(names):
    for w, b, d in ((0.5, -1.25, 0.01), (0.5, -1.25, 0.1), (0.3, 0.2, 0.05)):
        got = call(names, "trial_row", w, b, d)
        old, new = _loss(w, b), _loss(w, b + d)
        want = {"delta": d, "b_new": b + d, "L_new": new, "dL": new - old, "rate": (new - old) / d}
        shown = f"trial_row({s8(w)}, {s8(b)}, {s8(d)}) returned {{" + ", ".join(
            f"{k!r}: {s8(v)}" for k, v in got.items()) + "}." if isinstance(got, dict) else f"trial_row returned {show(got)}."
        if not isinstance(got, dict) or set(got) != set(want):
            raise Fail(f"{shown} Return a dict with exactly the keys 'delta', 'b_new', 'L_new', 'dL' and 'rate'.")
        if not close(got["b_new"], b + d):
            raise Fail(f"{shown} 'b_new' must be b + delta = {s8(b + d)}.")
        if close(got["L_new"], _loss(w + d, b), 1e-9) and not close(new, _loss(w + d, b), 1e-9):
            raise Fail(f"{shown} The trial changed w. Change only b: mean_loss(w, b + delta).")
        if not close(got["L_new"], new, 1e-9):
            raise Fail(f"{shown} 'L_new' must be mean_loss(w, b + delta) = {s8(new)}.")
        if not close(got["dL"], new - old, 1e-7):
            if close(got["dL"], old - new, 1e-7):
                raise Fail(f"{shown} 'dL' has the wrong sign: L_new - L_old.")
            raise Fail(f"{shown} 'dL' must be L_new - L_old = {s8(new - old)}, at full precision.")
        if not close(got["rate"], (new - old) / d, 1e-6):
            if close(got["rate"], (new - old) * d, 1e-6):
                raise Fail(f"{shown} 'rate' was multiplied by delta. rate = dL / delta.")
            raise Fail(f"{shown} 'rate' must be dL / delta = {s8((new - old) / d)}.")


def check_2(names):
    deltas = [0.1, 0.01, 0.001]
    for w, b in ((0.5, -1.25), (0.3, 0.2)):
        got = call(names, "trial_table", w, b, list(deltas))
        if not isinstance(got, list) or len(got) != len(deltas) or not all(isinstance(r, dict) for r in got):
            raise Fail(f"trial_table returned {fmt(got)}. Return a list with one trial_row per delta.")
        b_news = [r.get("b_new") for r in got]
        if all(is_number(x) for x in b_news) and close(b_news[1], b + deltas[0] + deltas[1]):
            raise Fail(f"The b(new) values are {', '.join(s8(x) for x in b_news)}: each trial starts where the previous "
                       f"one ended. Reset before each trial: every trial starts from b = {s8(b)}.")
        for d, row in zip(deltas, got):
            own = call(names, "trial_row", w, b, d)
            if row != own:
                raise Fail(f"The row for delta = {s8(d)} differs from trial_row(w, b, {s8(d)}). Each row is "
                           "trial_row with the same w and b, in the order of the deltas.")


def check_3(names):
    for w, b in ((0.5, -1.25), (0.5, -1.24), (0.5, -1.15), (1.0, -2.0), (0.3, 0.2)):
        got = call(names, "rounded_mean_loss", w, b)
        losses = []
        for f, y in zip((2, 3, 4), (0, 0, 1)):
            p = _r2(1 / (1 + math.exp(-(w * f + b))))
            losses.append(-math.log(p) if y == 1 else -math.log(1 - p))
        want = sum(losses) / 3
        if close(got, want, 1e-9):
            continue
        start = f"rounded_mean_loss({s8(w)}, {s8(b)}) returned {s8(got)}, expected {s8(want)}."
        if not is_number(got):
            raise Fail(f"rounded_mean_loss returned {s8(got)}. Return one number.")
        if close(got, _loss(w, b), 1e-9):
            raise Fail(f"{start} The probabilities are not rounded. Round each p to 2 decimals with round2 before "
                       "the logarithm.")
        if close(got, _r2(_loss(w, b)), 1e-9):
            raise Fail(f"{start} The result is rounded. Round each probability, not the loss.")
        if close(got, sum(losses), 1e-9):
            raise Fail(f"{start} This is the sum. Divide by the number of records.")
        raise Fail(f"{start} For each record: p = round2(sigmoid(w * f + b)); loss -ln(p) for y = 1, -ln(1 - p) for "
                   "y = 0. Then the mean.")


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

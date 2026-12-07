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
TITLE = "Calibration on groups"
STEPS = [(1, "mean_predicted"), (2, "observed_fraction"), (3, "calibration_table")]
NEEDS = {3: [(1, "mean_predicted"), (2, "observed_fraction")]}  # step -> earlier steps whose functions it may use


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


GROUP_A = [(p, 1 if k < 14 else 0) for p in (0.66, 0.67, 0.68, 0.69, 0.70) for k in range(20)]
GROUP_B = [(0.9, 0), (0.8, 0), (0.7, 1), (0.2, 1)]
GROUP_C = [(0.3, 1), (0.1, 0), (0.6, 0)]


def check_1(names):
    for group in (GROUP_A, GROUP_B, GROUP_C):
        want = sum(p for p, _ in group) / len(group)
        got = call(names, "mean_predicted", list(group))
        if close(got, want):
            continue
        start = f"mean_predicted of the pairs {fmt(group[:4])}{' ...' if len(group) > 4 else ''} returned {show(got)}, " \
                f"expected {show(want)}."
        if not is_number(got):
            raise Fail(f"mean_predicted returned {show(got)}. Return one number: the mean of the p values.")
        if close(got, sum(y for _, y in group) / len(group)):
            raise Fail(f"{start} This is the mean of the labels y. Step 1 uses the predicted probabilities p.")
        if close(got, sum(p for p, _ in group)):
            raise Fail(f"{start} This is the sum. Divide by the number of pairs.")
        if close(got, round(want, 2)):
            raise Fail(f"{start} The mean is rounded. Return the full value.")
        raise Fail(f"{start} The mean of p: the sum of the p values divided by the number of pairs.")


def check_2(names):
    for group in (GROUP_A, GROUP_B, GROUP_C):
        want = sum(y for _, y in group) / len(group)
        got = call(names, "observed_fraction", list(group))
        if close(got, want):
            continue
        start = f"observed_fraction of the pairs {fmt(group[:4])}{' ...' if len(group) > 4 else ''} returned " \
                f"{show(got, want)}, expected {show(want, got)}."
        if not is_number(got):
            raise Fail(f"observed_fraction returned {show(got)}. Return one number: a fraction from 0 to 1.")
        if close(got, sum(1 for p, _ in group if p >= 0.5) / len(group)) or \
                close(got, sum(1 for p, _ in group if p > 0.5) / len(group)):
            raise Fail(f"{start} This counts the model's own calls (p above 0.5), not the inspector's labels. "
                       "Count the pairs with y = 1.")
        if close(got, sum(y for _, y in group)):
            raise Fail(f"{start} This is the number of damaged panels. Divide it by the number of pairs.")
        if close(got, sum(y for _, y in group) / 100):
            raise Fail(f"{start} You divided by 100. Divide by the number of pairs in the group.")
        if close(got, sum(p for p, _ in group) / len(group)):
            raise Fail(f"{start} This is the mean of p. The observed fraction uses the labels y only.")
        raise Fail(f"{start} The observed fraction is the number of pairs with y = 1, divided by the number of pairs.")


def check_3(names):
    preds = GROUP_C + GROUP_A + [(0.5, 1), (0.8, 0), (0.95, 0)]  # (0.95, 0): a range with a negative gap
    ranges = [(0.0, 0.5), (0.5, 0.8), (0.8, 0.9), (0.9, 1.0)]
    got = call(names, "calibration_table", list(preds), list(ranges))
    want_ranges = []
    for lo, hi in ranges:
        part = [(p, y) for p, y in preds if lo < p <= hi]
        if part:
            want_ranges.append(((lo, hi), part))
    if not isinstance(got, list) or not all(isinstance(r, dict) for r in got):
        raise Fail(f"calibration_table returned {fmt(got)}. Return a list of dicts, one per range with pairs.")
    given = names.get("PREDICTIONS")
    if isinstance(given, list) and given != preds:
        given_counts = [n for n in (len([1 for p, _ in given if lo < p <= hi]) for lo, hi in ranges) if n]
        if [r.get("count") for r in got] == given_counts:
            raise Fail("Your table counts the pairs of PREDICTIONS from the top of the file. Use the parameter "
                       "predictions: the checks call the function with other pairs.")
    alt = [len([1 for p, _ in preds if lo <= p < hi]) for lo, hi in ranges]
    if [r.get("count") for r in got] == [n for n in alt if n]:
        raise Fail("Your ranges use lo <= p < hi. A prediction belongs to the range when lo < p <= hi: for example "
                   "p = 0.8 belongs to the range (0.5, 0.8), not to (0.8, 0.9).")
    if len(got) == len(ranges) and len(want_ranges) < len(ranges):
        raise Fail("The range (0.8, 0.9) has no pairs, but your table has a row for it. Skip a range without pairs.")
    if len(got) != len(want_ranges):
        raise Fail(f"Your table has {len(got)} rows, expected {len(want_ranges)}: one per range that has pairs.")
    for row, (rng, part) in zip(got, want_ranges):
        shown = f"Your row for the range {show(rng)} is {fmt(row)}."
        if set(row) != {"range", "count", "predicted", "observed", "gap"}:
            raise Fail(f"{shown} Each dict must have exactly the keys 'range', 'count', 'predicted', 'observed', 'gap'.")
        if tuple(row["range"]) != rng:
            raise Fail(f"{shown} 'range' must be the (lo, hi) pair, in the order of the ranges.")
        if row["count"] != len(part):
            boundary = [p for p, _ in preds if p in rng]
            if boundary and row["count"] == len([1 for p, _ in preds if rng[0] <= p < rng[1]]):
                raise Fail(f"{shown} 'count' should be {len(part)}. A prediction belongs to the range when lo < p <= hi: "
                           f"p = {show(boundary[0])} is on a border.")
            raise Fail(f"{shown} 'count' should be {len(part)}: the pairs of the parameter predictions with "
                       "lo < p <= hi.")
        own_pred = call(names, "mean_predicted", list(part))
        own_obs = call(names, "observed_fraction", list(part))
        if not (close(row["predicted"], own_pred) and close(row["observed"], own_obs)):
            raise Fail(f"{shown} 'predicted' and 'observed' must be mean_predicted and observed_fraction of the pairs "
                       "of this range only.")
        if close(row["gap"], own_pred - own_obs) and not close(own_pred, own_obs):
            raise Fail(f"{shown} The gap has the wrong sign. gap = observed - predicted.")
        if not close(row["gap"], own_obs - own_pred):
            raise Fail(f"{shown} gap = observed - predicted.")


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

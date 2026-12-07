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
TITLE = "Mean reduction over a batch"
STEPS = [(1, "mean_reduction"), (2, "reductions"), (3, "batch_means")]
NEEDS = {2: [(1, 'mean_reduction')], 3: [(1, 'mean_reduction')]}  # step -> earlier steps whose functions it may use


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
    for values in ([0.88, 1.68, -1.28], [0.20, 0.60], [0.58, 0.82, 0.39, 0.2], [5.0]):
        want = sum(values) / len(values)
        got = call(names, "mean_reduction", list(values))
        if close(got, want):
            continue
        start = f"mean_reduction({values}) returned {show(got, want)}, expected {show(want, got)}."
        if not is_number(got):
            raise Fail(f"mean_reduction({values}) returned {show(got)}. Return one number.")
        if close(got, sum(values)):
            raise Fail(f"{start} This is the sum. Divide it by the number of values.")
        if len(values) != 3 and close(got, sum(values) / 3):
            raise Fail(f"{start} You divided by 3. Divide by the number of values in the list: here {len(values)}.")
        if close(got, sum(abs(v) for v in values) / len(values)):
            raise Fail(f"{start} You averaged the sizes. Keep the signs.")
        if rounded(got, want):
            raise Fail(f"{start} The result is rounded. Return the full value.")
        raise Fail(f"{start} The mean is the sum divided by len(values).")


def check_2(names):
    for values in ([0.88, 1.68, -1.28], [1.0, 3.0]):
        original = list(values)
        given = list(values)
        got = call(names, "reductions", given)
        shown = f"reductions({original})"
        if given != original:
            raise Fail(f"{shown} changed the input list to {given}. Make a new list for the duplicated records.")
        s, m = sum(original), sum(original) / len(original)
        want = (s, m, 2 * s, m)
        if not (isinstance(got, (tuple, list)) and len(got) == 4 and all(is_number(v) for v in got)):
            raise Fail(f"{shown} returned {show(got)}. Return a tuple of 4 numbers: (sum, mean, sum_duplicated, mean_duplicated).")
        if all(close(g, x) for g, x in zip(got, want)):
            continue
        start = f"{shown} returned {show(tuple(got), want)}, expected {show(want, tuple(got))}."
        if close(got[3], 2 * m):
            raise Fail(f"{start} mean_duplicated is twice the mean. The duplicated list has twice the sum and twice "
                       "the count: divide by its own length.")
        if close(got[2], s) and close(got[3], m):
            raise Fail(f"{start} The duplicated values are the same as the original ones. Every value must appear twice.")
        if close(got[0], m) and close(got[1], s):
            raise Fail(f"{start} sum and mean are swapped. The order is (sum, mean, sum_duplicated, mean_duplicated).")
        raise Fail(f"{start} Duplicating doubles the sum and keeps the mean.")


def _lst(values):
    if not isinstance(values, (list, tuple)):
        return show(values)
    return "[" + ", ".join(show(v) for v in values) + "]"


def check_3(names):
    for values, size in (([0.58, 0.82, 0.39, 0.20, 0.60], 3), ([1.0, 2.0, 3.0, 4.0], 2), ([1.0, 2.0, 3.0, 4.0, 5.0], 2), ([2.0], 4)):
        want = [sum(values[i:i + size]) / len(values[i:i + size]) for i in range(0, len(values), size)]
        got = call(names, "batch_means", list(values), size)
        start = f"batch_means({values}, {size}) returned {_lst(got)}, expected {_lst(want)}."
        if not isinstance(got, (list, tuple)) or not all(is_number(v) for v in got):
            raise Fail(f"batch_means({values}, {size}) returned {show(got)}. Return a list of numbers: one mean per batch.")
        if len(got) == len(want) and all(close(g, x) for g, x in zip(got, want)):
            continue
        full = len(values) // size
        if len(got) == full and len(want) == full + 1:
            raise Fail(f"{start} The incomplete final batch is missing. Keep the last, shorter batch too.")
        if len(got) == len(want) and close(got[-1], sum(values[full * size:]) / size):
            raise Fail(f"{start} The last batch was divided by the planned size {size}. Use the actual count of "
                       "that batch: it has fewer records.")
        if len(got) == len(want) and all(close(g, x) or rounded(g, x) for g, x in zip(got, want)):
            raise Fail(f"{start} The means are rounded. Return the full values.")
        if len(got) == len(values):
            raise Fail(f"{start} You returned one value per record. Return one mean per batch.")
        raise Fail(f"{start} Take the values in order, batch_size at a time, and return the mean of each batch.")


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

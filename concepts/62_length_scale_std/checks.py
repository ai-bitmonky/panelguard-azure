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
TITLE = "Length scale from the training records"
STEPS = [(1, 'expand'), (2, 'sum_squared_deviations'), (3, 'std_population')]
NEEDS = {3: [(2, "sum_squared_deviations")]}  # step -> earlier steps whose functions it may use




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
GROUPS_REF = [(0.2, 12), (0.4, 8), (0.6, 8), (6, 1), (7, 1), (8, 1), (9, 1)]


def _expand(groups):
    return [v for v, c in groups for _ in range(c)]


def _ssd(values):
    mu = sum(values) / len(values)
    return sum((v - mu) ** 2 for v in values)


def check_1(names):
    for groups in (GROUPS_REF, [(1, 2), (5, 0), (3, 1)]):
        want = _expand(groups)
        got = call(names, "expand", list(groups))
        if isinstance(got, tuple):
            got = list(got)
        if isinstance(got, list) and len(got) == len(want) and all(close(a, b) for a, b in zip(got, want)):
            continue
        start = f"expand({groups}) returned {show(got) if not isinstance(got, list) or len(got) < 10 else f'a list of {len(got)} values'}, expected {len(want)} values."
        if not isinstance(got, list):
            raise Fail(f"expand returned {show(got)}. Return a list of values.")
        if any(isinstance(g, (list, tuple)) for g in got):
            raise Fail(f"{start} Return one flat list of numbers, not a list of lists: add each value to the "
                       "same list.")
        if len(got) == len(groups):
            raise Fail(f"{start} One entry per group is not enough: repeat each value `count` times.")
        if len(got) == sum(c for _, c in groups) and sorted(got) != sorted(want):
            raise Fail(f"{start} The number of values is right, but the values are not. Repeat the VALUE of the "
                       "group, not its count.")
        if sorted(got) == sorted(want):
            raise Fail(f"{start} Keep the order of the groups.")
        raise Fail(f"{start} For each (value, count): add the value count times.")


def check_2(names):
    for values in (_expand(GROUPS_REF), [2.0, 4.0], [1.0, 1.0, 1.0], [0.0, 3.0, 9.0]):
        want = _ssd(values)
        got = call(names, "sum_squared_deviations", list(values))
        if close(got, want, 1e-9):
            continue
        start = f"sum_squared_deviations returned {show(got, want)}, expected {show(want, got)}" + (
            " for the 32 training lengths." if len(values) == 32 else f" for {values}.")
        if not is_number(got):
            raise Fail(f"sum_squared_deviations returned {show(got)}. Return one number.")
        mu = sum(values) / len(values)
        if close(got, sum(v - mu for v in values)):
            raise Fail(f"{start} The deviations are not squared, so the positive and negative ones cancel to 0. "
                       "Square each deviation.")
        if close(got, sum(abs(v - mu) for v in values)):
            raise Fail(f"{start} This adds |L - mu|. Add the SQUARED deviations (L - mu)^2.")
        if close(got, sum(v * v for v in values)):
            raise Fail(f"{start} The mean is not subtracted. Use (L - mu)^2, with mu = the mean.")
        if close(got, want / len(values)):
            raise Fail(f"{start} This is already divided by N. Step 2 returns the SUM; Step 3 divides.")
        raise Fail(f"{start} mu = sum / N; then add (L - mu)^2 for every value.")


def check_3(names):
    func = names.get("std_population")
    if callable(func) and hasattr(func, "__globals__"):
        func.__globals__["sum_squared_deviations"] = _ssd  # this check tests Step 3 only
    for values in (_expand(GROUPS_REF), [2.0, 4.0], [5.0, 5.0], [0.0, 3.0, 9.0]):
        want = math.sqrt(_ssd(values) / len(values))
        got = call(names, "std_population", list(values))
        if close(got, want, 1e-9):
            continue
        start = f"std_population returned {show(got, want)}, expected {show(want, got)}" + (
            " for the 32 training lengths." if len(values) == 32 else f" for {values}.")
        if not is_number(got):
            raise Fail(f"std_population returned {show(got)}. Return one number.")
        if len(values) > 1 and close(got, math.sqrt(_ssd(values) / (len(values) - 1))):
            raise Fail(f"{start} This divides by N - 1 (the sample standard deviation, like statistics.stdev). "
                       "This recipe divides by N.")
        if close(got, _ssd(values) / len(values)):
            raise Fail(f"{start} This is the variance, in mm^2. Take the square root to get mm again.")
        raise Fail(f"{start} sigma = sqrt(sum_squared_deviations(values) / N).")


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

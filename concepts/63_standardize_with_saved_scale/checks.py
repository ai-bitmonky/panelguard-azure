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
TITLE = "Standardize with the saved scale"
STEPS = [(1, 'standardize'), (2, 'standardize_batch'), (3, 'apply_recipe')]
NEEDS = {2: [(1, 'standardize')], 3: [(1, 'standardize')]}  # step -> earlier steps whose functions it may use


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
MU = 1.2625
SIGMA = 2.395536213460360


def check_1(names):
    cases = [((8.0, MU, SIGMA), (8.0 - MU) / SIGMA), ((MU, MU, SIGMA), 0.0), ((MU + SIGMA, MU, SIGMA), 1.0),
             ((0.2, MU, SIGMA), (0.2 - MU) / SIGMA), ((5.0, 2.0, 0.5), 6.0), ((1.0, 2.0, 4.0), -0.25)]
    for (value, mean, spread), want in cases:
        got = call(names, "standardize", value, mean, spread)
        if close(got, want):
            continue
        args = f"standardize({show(value)}, {show(mean)}, {show(spread)})"
        start = f"{args} returned {show(got, want)}, expected {show(want, got)}."
        if not is_number(got):
            raise Fail(f"{args} returned {show(got)}. Return one number.")
        given_m, given_s = names.get("SAVED_MEAN"), names.get("SAVED_SPREAD")
        if (mean, spread) != (MU, SIGMA) and is_number(given_m) and is_number(given_s) and given_s and \
                close(got, (value - given_m) / given_s):
            raise Fail(f"{start} Your function uses SAVED_MEAN and SAVED_SPREAD from the top of the file. "
                       "Use the parameters mean and spread: the checks call the function with other numbers.")
        if close(got, (value - mean) / spread ** 2):
            raise Fail(f"{start} You divided by the spread squared (the variance). Divide by the spread itself.")
        if close(got, value / spread - mean):
            raise Fail(f"{start} The mean is subtracted after the division. Subtract the mean first, then divide "
                       "the difference by the spread.")
        if close(got, value - mean):
            raise Fail(f"{start} You subtracted the mean but did not divide by the spread.")
        if close(got, (value - spread) / mean):
            raise Fail(f"{start} The mean and the spread are swapped. Subtract the mean, divide by the spread.")
        if close(got, (mean - value) / spread):
            raise Fail(f"{start} The sign is reversed. A value above the mean must give a positive result.")
        if any(close(got, round(want, k)) for k in (2, 3, 4)):
            raise Fail(f"{start} The result is rounded. Return the full value. The program rounds only when it prints.")
        raise Fail(f"{start} Standardized value = (value - mean) / spread.")
    func = names.get("standardize")
    for value in (3.0, 4.5):
        try:
            got = func(value, 3.0, 0.0)
        except NotImplementedError:
            raise
        except ZeroDivisionError:
            raise Fail(f"standardize({show(value)}, 3.0, 0.0) stopped with ZeroDivisionError. A spread of 0 means "
                       "the column was constant in training. Use the constant-feature rule of the spec before you divide.")
        except Exception as error:
            raise Fail(f"standardize({show(value)}, 3.0, 0.0) stopped with {type(error).__name__}: {error}. "
                       "A spread of 0 must not stop the program. Use the constant-feature rule of the spec.")
        if not (is_number(got) and close(got, 0.0)):
            raise Fail(f"standardize({show(value)}, 3.0, 0.0) returned {show(got)}, expected 0.0. "
                       "The constant-feature rule: a spread of 0 always gives 0.0, for every value.")


def check_2(names):
    import statistics

    batches = [([0.4, 0.8, 0.3, 8.0], MU, SIGMA), ([0.4, 0.8, 0.3, 0.5], MU, SIGMA), ([8.0], MU, SIGMA),
               ([MU, MU + SIGMA], MU, SIGMA), ([1.0, 5.0, 3.0], 3.0, 2.0)]
    for values, mean, spread in batches:
        before = list(values)
        got = call(names, "standardize_batch", values, mean, spread)
        shown = f"standardize_batch([{', '.join(show(v) for v in before)}], {show(mean)}, {show(spread)})"
        if values != before:
            raise Fail(f"{shown} changed the input list. Return a new list and leave the input unchanged.")
        if not isinstance(got, list):
            raise Fail(f"{shown} returned {type(got).__name__}, not a list. Return a list "
                       "(for example with a list comprehension in square brackets).")
        want = [(v - mean) / spread for v in before]
        if len(got) != len(want):
            raise Fail(f"{shown} returned {len(got)} values for {len(want)} inputs. Return one value per input.")
        if all(close(g, w) for g, w in zip(got, want)):
            continue
        if len(before) > 1:
            m = statistics.mean(before)
            for sd in (statistics.pstdev(before), statistics.stdev(before)):
                if sd and all(close(g, (v - m) / sd) for g, v in zip(got, before)):
                    raise Fail(f"{shown} gave {[show(g) for g in got]}. Your function calculates a new mean and "
                               "spread from the values it gets. Use the saved mean and spread from the parameters: "
                               "a new batch must never change the ruler.")
        if (mean, spread) != (MU, SIGMA) and all(close(g, (v - MU) / SIGMA) for g, v in zip(got, before)):
            raise Fail(f"{shown} gave {[show(g) for g in got]}, expected {[show(w) for w in want]}. Your function "
                       "uses SAVED_MEAN and SAVED_SPREAD from the top of the file. Use the parameters mean and "
                       "spread: the checks call the function with other numbers.")
        raise Fail(f"{shown} gave {[show(g) for g in got]}, expected {[show(w) for w in want]}. "
                   "Standardize each value with standardize(value, mean, spread) from Step 1.")


def check_3(names):
    fixed = {"kind": "fixed", "reference": 10.0}
    std = {"kind": "standardized", "mean": MU, "spread": SIGMA}
    cases = [((8.0, fixed), 0.8), ((8.0, std), (8.0 - MU) / SIGMA), ((0.3, fixed), 0.03),
             ((2.0, {"kind": "fixed", "reference": 5.0}), 0.4),
             ((7.0, {"kind": "standardized", "mean": 3.0, "spread": 2.0}), 2.0)]
    for (value, recipe), want in cases:
        try:
            got = call(names, "apply_recipe", value, dict(recipe))
        except Fail as problem:
            if "KeyError" in str(problem):
                raise Fail(f"{problem}. A \"fixed\" recipe has only the keys kind and reference. A \"standardized\" "
                           "recipe has kind, mean and spread. Check which kind the code reads which keys for.") from None
            raise
        if close(got, want):
            continue
        shown = f"apply_recipe({show(value)}, {recipe})"
        if not is_number(got):
            raise Fail(f"{shown} returned {show(got)}. Return one number: the model input.")
        if recipe["kind"] == "fixed" and close(got, (value - MU) / SIGMA):
            raise Fail(f"{shown} returned {show(got, want)}, expected {show(want, got)}. For the kind \"fixed\", "
                       "divide by the reference. Here you standardized.")
        if recipe["kind"] == "standardized" and close(got, value / 10.0):
            raise Fail(f"{shown} returned {show(got, want)}, expected {show(want, got)}. For the kind \"standardized\", "
                       "use the mean and the spread of the recipe. Here you divided by 10.")
        if recipe["kind"] == "fixed" and close(got, value / 10.0):
            raise Fail(f"{shown} returned {show(got, want)}, expected {show(want, got)}. Your function divides by 10 always. "
                       "Use the reference stored in the recipe dict.")
        if recipe["kind"] == "standardized" and close(got, (value - MU) / SIGMA):
            raise Fail(f"{shown} returned {show(got, want)}, expected {show(want, got)}. Your function uses the saved values "
                       "from the top of the file. Use the mean and the spread stored in the recipe dict.")
        raise Fail(f"{shown} returned {show(got, want)}, expected {show(want, got)}. Fixed: value / reference. "
                   "Standardized: (value - mean) / spread.")
    func = names.get("apply_recipe")
    try:
        got = func(8.0, {"kind": "minmax", "low": 0.0, "high": 9.0})
    except NotImplementedError:
        raise
    except ValueError:
        return
    except Exception as error:
        raise Fail(f"apply_recipe(8, {{'kind': 'minmax', ...}}) stopped with {type(error).__name__}. "
                   "For an unknown kind, raise ValueError.")
    raise Fail(f"apply_recipe(8, {{'kind': 'minmax', ...}}) returned {show(got)}. An unknown recipe kind must "
               "raise ValueError. A model must never get inputs made with a recipe that nobody declared.")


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

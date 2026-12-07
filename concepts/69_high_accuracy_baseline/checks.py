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
TITLE = "High accuracy, no defect caught"
STEPS = [(1, 'majority_baseline'), (2, 'defect_recall'), (3, 'review_precision')]
NEEDS = {}  # step -> earlier steps whose functions it may use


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
def _c(tp, fn, fp, tn):
    return {"TP": tp, "FN": fn, "FP": fp, "TN": tn}


def check_1(names):
    cases = [([0] * 990 + [1] * 10, 0.99), ([0] * 14 + [1] * 18, 18 / 32), ([1, 1, 1, 0], 0.75), ([0, 1], 0.5)]
    for labels, want in cases:
        n1 = sum(labels)
        shown = f"majority_baseline({len(labels) - n1} labels 0 and {n1} labels 1)"
        got = call(names, "majority_baseline", list(labels))
        if close(got, want):
            continue
        start = f"{shown} returned {show(got, want)}, expected {show(want, got)}."
        if not is_number(got):
            raise Fail(f"{shown} returned {show(got)}. Return one number, a fraction between 0 and 1.")
        if close(got, 100 * want):
            raise Fail(f"{start} Return a fraction, not a percent.")
        if close(got, (len(labels) - n1) / len(labels)):
            raise Fail(f"{start} You always used class 0. The baseline answers the MOST COMMON class. Here more "
                       "panels are damaged than accepted.")
        if close(got, min(n1, len(labels) - n1) / len(labels)):
            raise Fail(f"{start} This is the share of the smaller class. The baseline answers the most common class.")
        raise Fail(f"{start} Baseline = count of the most common class / number of all panels.")


def check_2(names):
    cases = [(_c(8, 2, 5, 985), 0.8), (_c(0, 10, 0, 990), 0.0), (_c(10, 0, 990, 0), 1.0), (_c(0, 0, 3, 7), None)]
    for counts, want in cases:
        shown = f"defect_recall({counts})"
        try:
            got = call(names, "defect_recall", dict(counts))
        except Fail as problem:
            if "ZeroDivisionError" in str(problem):
                raise Fail(f"{problem}. There is no damaged panel (TP + FN = 0). Return None for this case.") from None
            raise
        if want is None:
            if got is None:
                continue
            raise Fail(f"{shown} returned {show(got)}, expected None. There is no damaged panel (TP + FN = 0), so "
                       "recall is not defined. Return None.")
        if is_number(got) and close(got, want):
            continue
        start = f"{shown} returned {show(got, want)}, expected {show(want, got)}."
        if not is_number(got):
            raise Fail(f"{shown} returned {show(got)}. Return a fraction between 0 and 1.")
        tp, fn, fp, tn = counts["TP"], counts["FN"], counts["FP"], counts["TN"]
        if tp + fp and close(got, tp / (tp + fp)):
            raise Fail(f"{start} This is precision, TP / (TP + FP). Recall is TP / (TP + FN): caught of all damaged.")
        if close(got, tp / (tp + fn + fp + tn)):
            raise Fail(f"{start} You divided by all panels. Recall divides by the damaged panels only: TP + FN.")
        if close(got, 100 * want):
            raise Fail(f"{start} Return a fraction, not a percent.")
        raise Fail(f"{start} Recall = TP / (TP + FN).")


def check_3(names):
    cases = [(_c(8, 2, 5, 985), 8 / 13), (_c(10, 0, 990, 0), 0.01), (_c(6, 4, 1, 989), 6 / 7), (_c(0, 10, 0, 990), None),
             (_c(0, 0, 0, 5), None)]
    for counts, want in cases:
        shown = f"review_precision({counts})"
        try:
            got = call(names, "review_precision", dict(counts))
        except Fail as problem:
            if "ZeroDivisionError" in str(problem):
                raise Fail(f"{problem}. No panel was reviewed (TP + FP = 0). Return None for this case.") from None
            raise
        if want is None:
            if got is None:
                continue
            if is_number(got) and got == 0:
                raise Fail(f"{shown} returned {show(got)}, expected None. Nothing was reviewed, so precision is "
                           "0 / 0: undefined. 0 would say 'every reviewed panel was a false alarm', but no panel was "
                           "reviewed. Undefined is not a number: the spec of Step 3 says which value to return.")
            raise Fail(f"{shown} returned {show(got)}, expected None. Nothing was reviewed, so precision is "
                       "0 / 0: undefined. Return the Python value that the spec of Step 3 asks for, not a text, "
                       "not nan and not a number.")
        if is_number(got) and close(got, want):
            continue
        start = f"{shown} returned {show(got, want)}, expected {show(want, got)}."
        if not is_number(got):
            raise Fail(f"{shown} returned {show(got)}. Return a fraction between 0 and 1.")
        tp, fn, fp = counts["TP"], counts["FN"], counts["FP"]
        if close(got, tp / (tp + fn)):
            raise Fail(f"{start} This is recall. Precision is TP / (TP + FP): damaged among the reviewed panels.")
        if close(got, fp / (tp + fp)):
            raise Fail(f"{start} This is the share of false alarms in the review queue. Precision is TP / (TP + FP).")
        raise Fail(f"{start} Precision = TP / (TP + FP).")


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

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
TITLE = "Prevalence and precision"
STEPS = [(1, 'class_counts'), (2, 'expected_queue'), (3, 'queue_precision')]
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
def check_1(names):
    cases = [((10000, 0.10), (1000, 9000)), ((10000, 0.01), (100, 9900)), ((1000, 0.01), (10, 990)),
             ((10000, 0.001), (10, 9990)), ((100, 0.29), (29, 71))]
    for (total, prev), want in cases:
        got = call(names, "class_counts", total, prev)
        shown = f"class_counts({total}, {show(prev)})"
        if not isinstance(got, (tuple, list)) or len(got) != 2:
            raise Fail(f"{shown} returned {show(got)}. Return two numbers: (damaged, accepted).")
        d, a = got
        if d == want[0] and a == want[1] and not isinstance(d, float) and not isinstance(a, float):
            continue
        start = f"{shown} returned ({show(d)}, {show(a)}), expected {want}."
        if is_number(d) and is_number(a) and close(d, want[1]) and close(a, want[0]):
            raise Fail(f"{start} The two counts are swapped. The first is the number of damaged panels.")
        if is_number(d) and isinstance(d, float) and close(d, round(total * prev)) and d == want[0]:
            raise Fail(f"{start} The numbers are right, but they are floats. Panels are whole numbers: round(x) "
                       "without a second argument returns an int; round(x, 0) returns a float.")
        if is_number(d) and close(d, total * prev) and isinstance(d, float):
            raise Fail(f"{start} Panels are whole numbers. Round the damaged count with round(), then accepted = "
                       "total - damaged.")
        if total != 10000 and is_number(d) and d == round(10000 * prev):
            raise Fail(f"{start} Your function uses INCOMING from the top of the file. Use the parameter total: "
                       "the checks call the function with other stream sizes.")
        if is_number(d) and d == int(total * prev) and d != want[0]:
            raise Fail(f"{start} int() cuts off the decimals (100 x 0.29 is 28.999... in floating point). Use round().")
        raise Fail(f"{start} damaged = round(total x prevalence); accepted = total - damaged.")


def check_2(names):
    cases = [((10, 990, 0.5, 0.02), (5, 19.8)), ((1000, 9000, 0.9, 0.01), (900, 90)), ((100, 9900, 0.9, 0.01), (90, 99))]
    for (d, a, r, f), want in cases:
        got = call(names, "expected_queue", d, a, r, f)
        shown = f"expected_queue(damaged={d}, accepted={a}, recall={show(r)}, fp_rate={show(f)})"
        if not isinstance(got, (tuple, list)) or len(got) != 2 or not all(is_number(g) for g in got):
            raise Fail(f"{shown} returned {show(got)}. Return two numbers: (TP, FP).")
        tp, fp = got
        if close(tp, want[0]) and close(fp, want[1]):
            continue
        start = f"{shown} returned ({show(tp)}, {show(fp)}), expected ({show(want[0])}, {show(want[1])})."
        if isinstance(fp, int) and fp == round(want[1]) and fp != want[1]:
            raise Fail(f"{start} The result is rounded. Return the full values: the program rounds only when it "
                       "prints.")
        if close(fp, f * (d + a)):
            raise Fail(f"{start} The false-positive rate is a share of the ACCEPTED panels, FP / (FP + TN). "
                       "Multiply it by the accepted panels, not by all panels.")
        if close(fp, f * d):
            raise Fail(f"{start} False alarms come from the accepted panels. Multiply fp_rate by accepted.")
        if close(tp, r * (d + a)):
            raise Fail(f"{start} Recall is a share of the damaged panels. Multiply it by damaged.")
        if close(fp, (1 - r) * d):
            raise Fail(f"{start} (1 - recall) x damaged is the number of missed defects (FN), not false alarms.")
        raise Fail(f"{start} TP = recall x damaged; FP = fp_rate x accepted.")


def check_3(names):
    cases = [((900, 90), 900 / 990), ((90, 99), 90 / 189), ((9, 99.9), 9 / 108.9)]
    for (tp, fp), want in cases:
        got = call(names, "queue_precision", tp, fp)
        shown = f"queue_precision({show(tp)}, {show(fp)})"
        if close(got, want):
            continue
        start = f"{shown} returned {show(got, want)}, expected {show(want, got)}."
        if not is_number(got):
            raise Fail(f"{shown} returned {show(got)}. Return one number.")
        if close(got, fp / (tp + fp)):
            raise Fail(f"{start} This is FP / (TP + FP), the share of false alarms in the queue. Precision is "
                       "TP / (TP + FP).")
        if close(got, tp / fp):
            raise Fail(f"{start} You divided TP by FP. Divide by the whole queue: TP + FP.")
        if close(got, 100 * want):
            raise Fail(f"{start} Return a fraction, not a percent.")
        if any(close(got, round(want, k)) for k in (1, 2, 3, 4)):
            raise Fail(f"{start} The result is rounded. Return the full value: the program rounds only when it prints.")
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

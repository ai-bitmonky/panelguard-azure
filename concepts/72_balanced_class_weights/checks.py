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
TITLE = "Balanced class weights"
STEPS = [(1, 'balanced_weights'), (2, 'weighted_mean_loss'), (3, 'best_weighted_constant')]
NEEDS = {3: [(2, 'weighted_mean_loss')]}  # step -> earlier steps whose functions it may use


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
def _wm(p, n0, n1, a0, a1):
    l0, l1 = -math.log(1 - p), -math.log(p)
    return (n0 * a0 * l0 + n1 * a1 * l1) / (n0 * a0 + n1 * a1)


def check_1(names):
    for n0, n1 in ((990, 10), (95, 5), (14, 18)):
        n = n0 + n1
        want = (n / (2 * n0), n / (2 * n1))
        shown = f"balanced_weights({n0}, {n1})"
        got = call(names, "balanced_weights", n0, n1)
        if not isinstance(got, (tuple, list)) or len(got) != 2 or not all(is_number(g) for g in got):
            raise Fail(f"{shown} returned {show(got)}. Return two numbers: (a0, a1).")
        if close(got[0], want[0]) and close(got[1], want[1]):
            continue
        start = f"{shown} returned ({show(got[0])}, {show(got[1])}), expected ({show(want[0])}, {show(want[1])})."
        if close(got[0], want[1]) and close(got[1], want[0]):
            raise Fail(f"{start} a0 and a1 are swapped. a0 belongs to the accepted class (n0).")
        if close(got[0], n / n0) and close(got[1], n / n1):
            raise Fail(f"{start} The factor 2 (the number of classes) is missing: a_k = N / (2 * n_k).")
        if close(got[0], 1 / n0) and close(got[1], 1 / n1):
            raise Fail(f"{start} You used 1 / n_k. The balanced rule is a_k = N / (2 * n_k).")
        if close(got[0], n0 / (2 * n)) and close(got[1], n1 / (2 * n)):
            raise Fail(f"{start} The fraction is upside down. a_k = N / (2 * n_k): the smaller class gets the "
                       "larger weight.")
        if (n0, n1) != (990, 10) and close(got[0], 1000 / 1980) and close(got[1], 50.0):
            raise Fail(f"{start} Your function uses N0 and N1 from the top of the file. Use the parameters n0 and "
                       "n1: the checks call the function with other counts.")
        if any(close(got[0], round(want[0], k)) for k in (2, 3, 4, 5)):
            raise Fail(f"{start} The weight is rounded. Return the full value.")
        raise Fail(f"{start} a_k = N / (2 * n_k), with N = n0 + n1.")


def check_2(names):
    cases = [(0.01, 990, 10, 1000 / 1980, 50.0), (0.5, 990, 10, 1000 / 1980, 50.0), (0.01, 990, 10, 1.0, 5.0),
             (0.2, 3, 7, 2.0, 1.0)]
    for p, n0, n1, a0, a1 in cases:
        want = _wm(p, n0, n1, a0, a1)
        shown = f"weighted_mean_loss({show(p)}, {n0}, {n1}, {show(a0)}, {show(a1)})"
        got = call(names, "weighted_mean_loss", p, n0, n1, a0, a1)
        if close(got, want):
            continue
        start = f"{shown} returned {show(got, want)}, expected {show(want, got)}."
        if not is_number(got):
            raise Fail(f"{shown} returned {show(got)}. Return one number.")
        l0, l1 = -math.log(1 - p), -math.log(p)
        num = n0 * a0 * l0 + n1 * a1 * l1
        if close(got, num / (n0 + n1)):
            raise Fail(f"{start} You divided by the number of records. The weighted mean divides by the sum of the "
                       "weights, n0 * a0 + n1 * a1. With balanced weights both are 1000, so the mistake shows only "
                       "with other weights.")
        if close(got, num / (a0 + a1)):
            raise Fail(f"{start} You divided by a0 + a1. Each record has its weight: the sum of all weights is "
                       "n0 * a0 + n1 * a1.")
        if close(got, (n0 * l0 + n1 * l1) / (n0 + n1)):
            raise Fail(f"{start} The weights are not used. Multiply each record's loss by the weight of its class.")
        if close(got, (n0 * a0 * l1 + n1 * a1 * l0) / (n0 * a0 + n1 * a1)):
            raise Fail(f"{start} The losses of the two classes are swapped. An accepted record has -ln(1 - p).")
        raise Fail(f"{start} Weighted mean = (n0 * a0 * loss0 + n1 * a1 * loss1) / (n0 * a0 + n1 * a1).")


def check_3(names):
    grid = [k / 100 for k in range(1, 100)]
    cases = [((990, 10, 1000 / 1980, 50.0), 0.5), ((990, 10, 1.0, 1.0), 0.01), ((990, 10, 1.0, 5.0), 0.05),
             ((95, 5, 1.0, 19.0), 0.5), ((1, 1, 1.0, 1.0), 0.25)]
    for (n0, n1, a0, a1), want in cases:
        cand = [0.25, 0.75] if want == 0.25 else grid
        shown = (f"best_weighted_constant({n0}, {n1}, {show(a0)}, {show(a1)}, "
                 + ("[0.25, 0.75])" if want == 0.25 else "grid 0.01 ... 0.99)"))
        got = call(names, "best_weighted_constant", n0, n1, a0, a1, list(cand))
        if is_number(got) and close(got, want):
            continue
        start = f"{shown} returned {show(got, want)}, expected {show(want, got)}."
        if want == 0.25 and is_number(got) and close(got, 0.75):
            try:  # when your own arithmetic breaks the tie by a rounding error, 0.75 is right for your code
                if call(names, "weighted_mean_loss", 0.75, 1, 1, 1.0, 1.0) < \
                        call(names, "weighted_mean_loss", 0.25, 1, 1, 1.0, 1.0):
                    continue
            except (Fail, TypeError):
                pass
            raise Fail(f"{start} 0.25 and 0.75 have exactly the same weighted mean loss here. On a tie, return the "
                       "first candidate: a new best needs a strictly smaller loss.")
        if is_number(got) and close(got, max(cand, key=lambda c: _wm(c, n0, n1, a0, a1))) and \
                not close(got, n1 / (n0 + n1)):
            raise Fail(f"{start} This candidate has the LARGEST weighted mean loss. Return the one with the smallest.")
        if is_number(got) and any(close(got, _wm(c, n0, n1, a0, a1)) for c in grid):
            raise Fail(f"{start} This is a loss value. Return the candidate p with the smallest weighted mean loss.")
        if is_number(got) and close(got, n1 / (n0 + n1)):
            raise Fail(f"{start} This is the best p without weights. Use weighted_mean_loss with a0 and a1.")
        raise Fail(f"{start} Compute weighted_mean_loss for each candidate and return the candidate with the "
                   "smallest value.")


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

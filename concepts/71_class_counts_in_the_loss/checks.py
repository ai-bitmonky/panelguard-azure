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
TITLE = "Class counts in the loss"
STEPS = [(1, 'class_totals'), (2, 'mean_loss'), (3, 'best_constant')]
NEEDS = {2: [(1, 'class_totals')], 3: [(2, 'mean_loss')]}  # step -> earlier steps whose functions it may use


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
def _t(p, n0, n1):
    return n0 * -math.log(1 - p), n1 * -math.log(p)


def check_1(names):
    for p, n0, n1 in ((0.01, 990, 10), (0.5, 990, 10), (0.2, 3, 7)):
        want = _t(p, n0, n1)
        shown = f"class_totals({show(p)}, {n0}, {n1})"
        got = call(names, "class_totals", p, n0, n1)
        if not isinstance(got, (tuple, list)) or len(got) != 2 or not all(is_number(g) for g in got):
            raise Fail(f"{shown} returned {show(got)}. Return two numbers: (accepted total, damaged total).")
        if close(got[0], want[0]) and close(got[1], want[1]):
            continue
        start = f"{shown} returned ({show(got[0])}, {show(got[1])}), expected ({show(want[0])}, {show(want[1])})."
        if close(got[0], want[1]) and close(got[1], want[0]):
            raise Fail(f"{start} The two totals are swapped. The first is the accepted total.")
        if close(got[0], n0 * -math.log(p)) and close(got[1], n1 * -math.log(1 - p)):
            raise Fail(f"{start} Each class uses the probability of the other label. An accepted record (y = 0) "
                       "has the loss -ln(1 - p). Use record_loss(p, 0) and record_loss(p, 1).")
        if close(got[0], want[0] / n0) and close(got[1], want[1] / n1):
            raise Fail(f"{start} These are the losses of one record. Multiply each by the number of records in its class.")
        if (n0, n1) != (990, 10) and close(got[0], _t(p, 990, 10)[0]) and close(got[1], _t(p, 990, 10)[1]):
            raise Fail(f"{start} Your function uses N0 and N1 from the top of the file. Use the parameters n0 and "
                       "n1: the checks call the function with other counts.")
        if close(got[0], n0 * -math.log10(1 - p)):
            raise Fail(f"{start} You used log10. Cross-entropy uses the natural logarithm ln (math.log).")
        raise Fail(f"{start} Total of a class = number of records x loss of one record of that class.")


def check_2(names):
    for p, n0, n1 in ((0.01, 990, 10), (0.5, 990, 10), (0.2, 3, 7), (0.3, 5, 15)):
        t0, t1 = _t(p, n0, n1)
        want = (t0 + t1) / (n0 + n1)
        shown = f"mean_loss({show(p)}, {n0}, {n1})"
        got = call(names, "mean_loss", p, n0, n1)
        if close(got, want):
            continue
        start = f"{shown} returned {show(got, want)}, expected {show(want, got)}."
        if not is_number(got):
            raise Fail(f"{shown} returned {show(got)}. Return one number.")
        if close(got, (t0 + t1) / 2):
            raise Fail(f"{start} You divided by 2, the number of classes. The mean is over records: divide by n0 + n1.")
        if close(got, t0 + t1):
            raise Fail(f"{start} This is the sum. Divide by the number of records, n0 + n1.")
        if close(got, (t0 + t1) / 1000):
            raise Fail(f"{start} You divided by 1000. Use n0 + n1 from the parameters.")
        if close(got, t0 / n0 + t1 / n1) or close(got, (t0 / n0 + t1 / n1) / 2):
            raise Fail(f"{start} You averaged the two per-record losses. Each record counts once: (total accepted + "
                       "total damaged) / (n0 + n1).")
        raise Fail(f"{start} Mean loss = (accepted total + damaged total) / (n0 + n1).")


def check_3(names):
    def mean(p, n0, n1):
        t0, t1 = _t(p, n0, n1)
        return (t0 + t1) / (n0 + n1)

    cases = [((990, 10, [k / 100 for k in range(1, 100)]), 0.01), ((990, 10, [0.5, 0.05, 0.02]), 0.02),
             ((950, 50, [0.01, 0.05, 0.10, 0.50]), 0.05), ((1, 1, [0.4, 0.5, 0.6]), 0.5), ((1, 1, [0.25, 0.75]), 0.25)]
    for (n0, n1, cand), want in cases:
        shown = f"best_constant({n0}, {n1}, [{', '.join(show(c) for c in cand[:5])}{', ...' if len(cand) > 5 else ''}])"
        got = call(names, "best_constant", n0, n1, list(cand))
        if is_number(got) and close(got, want):
            continue
        start = f"{shown} returned {show(got, want)}, expected {show(want, got)}."
        if cand == [0.25, 0.75] and is_number(got) and close(got, 0.75):
            try:  # when your own arithmetic breaks the tie by a rounding error, 0.75 is right for your code
                if call(names, "mean_loss", 0.75, 1, 1) < call(names, "mean_loss", 0.25, 1, 1):
                    continue
            except (Fail, TypeError):
                pass
            raise Fail(f"{start} With 1 accepted and 1 damaged record, 0.25 and 0.75 have exactly the same mean loss. "
                       "On a tie, return the first candidate: a new best needs a strictly smaller loss.")
        if is_number(got) and any(close(got, mean(c, n0, n1)) for c in cand):
            raise Fail(f"{start} This is the smallest mean loss. Return the candidate p that gives it.")
        if is_number(got) and close(got, max(cand, key=lambda c: mean(c, n0, n1))):
            raise Fail(f"{start} This candidate has the LARGEST mean loss. Return the one with the smallest.")
        if is_number(got) and close(got, n1 / (n0 + n1)) and got not in cand:
            raise Fail(f"{start} {show(got)} is not one of the candidates. Compare the mean loss of the candidates "
                       "and return the best candidate.")
        raise Fail(f"{start} Compute mean_loss for each candidate and return the candidate with the smallest value.")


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

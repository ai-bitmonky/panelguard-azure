"""Automatic checks for the steps of this card.

    python checks.py              check starter.py (your file)
    python checks.py buggy.py     check another file
    python checks.py --json       print the result as JSON (the browser page uses this)

Do not change this file. When a check fails, its message says what is wrong. It does not show the code.
"""
import json
import math
import numbers
import sys
import textwrap
from pathlib import Path

HERE = Path(__file__).resolve().parent
TITLE = "Score, probability, action"
STEPS = [(1, "feature"), (2, "score"), (3, "probability"), (4, "decide_action"), (5, "judge")]
NEEDS = {}  # step -> earlier steps whose functions it may use


# ---- Check helpers (the same in every card) -----------------------------------------------------
class Fail(Exception):
    """A step check found a problem. The text says what is wrong."""


def load(path):
    """Run the file without starting main() and return its names (functions and given values)."""
    source = Path(path).read_text(encoding="utf-8")
    names = {"__name__": "checked_file", "__file__": str(path)}
    exec(compile(source, str(path), "exec"), names)
    return names


def show(value):
    """Short text for a value in a message: floats with at most 4 decimals."""
    if isinstance(value, float):
        text = f"{value:.4f}".rstrip("0")
        return text + "0" if text.endswith(".") else text
    if isinstance(value, tuple):
        return "(" + ", ".join(show(v) for v in value) + ("," if len(value) == 1 else "") + ")"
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
    except Exception as error:  # the student's code crashed: report it, do not crash the checks
        shown = ", ".join(show(a) for a in args)
        raise Fail(f"{func_name}({shown}) stopped with {type(error).__name__}: {error}") from None


def is_number(value):
    return isinstance(value, numbers.Real) and not isinstance(value, bool)


def close(got, want, tol=1e-9):
    return is_number(got) and math.isclose(got, want, rel_tol=tol, abs_tol=tol)


# ---- Step checks ---------------------------------------------------------------------------------
def check_1(names):
    cases = [((1, 3), 2.0), ((2, 4), 3.0), ((3, 5), 4.0), ((1, 2), 1.5), ((2, 4, 9), 5.0)]
    for readings, want in cases:
        got = call(names, "feature", readings)
        if close(got, want):
            continue
        start = f"feature({show(readings)}) returned {show(got)}, expected {show(want)}."
        if not is_number(got):
            raise Fail(f"feature({show(readings)}) returned {show(got)}. Return one number: the mean of the readings.")
        if len(readings) == 2 and close(got, readings[0] + readings[1] / 2):
            raise Fail(f"{start} Only the last reading was divided by 2. Add all readings first, then divide.")
        if want != int(want) and close(got, math.floor(want)):
            raise Fail(f"{start} The .5 is lost because integer division (//) rounds down. Use normal division (/).")
        if len(readings) == 3 and close(got, (readings[0] + readings[1]) / 2):
            raise Fail(f"{start} Your function uses only the first two readings. "
                       "Use all readings in the tuple: a panel can have more than two.")
        if len(readings) == 3 and close(got, sum(readings) / 2):
            raise Fail(f"{start} You divided by 2. Divide by the number of readings in the tuple.")
        raise Fail(f"{start} The feature is the mean: the sum of all readings divided by the number of readings.")


def check_2(names):
    cases = [((2.0, 0.5, -1.25), -0.25), ((3.0, 0.5, -1.25), 0.25), ((4.0, 0.5, -1.25), 0.75),
             ((4.0, 2.0, 1.0), 9.0), ((1.3, 0.37, 0.1), 0.581)]
    for (f, w, b), want in cases:
        got = call(names, "score", f, w, b)
        if close(got, want):
            continue
        start = f"score({show(f)}, {show(w)}, {show(b)}) returned {show(got)}, expected {show(want)}."
        if not is_number(got):
            raise Fail(f"score({show(f)}, {show(w)}, {show(b)}) returned {show(got)}. Return one number: the score z.")
        given_w, given_b = names.get("W"), names.get("B")
        if (w, b) != (0.5, -1.25) and is_number(given_w) and is_number(given_b) and close(got, given_w * f + given_b):
            raise Fail(f"{start} Your function uses W and B from the top of the file. "
                       "Use the parameters w and b: the checks call the function with other numbers.")
        if close(got, w * (f + b)):
            raise Fail(f"{start} The bias was added before the multiplication. The weight multiplies only f. Then add b.")
        if close(got, round(want, 2)) or close(got, round(want, 1)):
            raise Fail(f"{start} The score is rounded. Return the full value. The program rounds only when it prints.")
        if close(got, w * f - b):
            raise Fail(f"{start} The bias was subtracted. Add b (here b is already a negative number).")
        raise Fail(f"{start} The score is z = w * f + b.")


def check_3(names):
    for z in (0.0, -0.25, 0.25, 0.75, 2.0, -3.0):
        want = 1 / (1 + math.exp(-z))
        got = call(names, "probability", z)
        if close(got, want, 1e-6):
            continue
        start = f"probability({show(z)}) returned {show(got)}, expected {show(want)}."
        if not is_number(got):
            raise Fail(f"probability({show(z)}) returned {show(got)}. Return one number between 0 and 1.")
        if not 0 < got < 1:
            raise Fail(f"probability({show(z)}) returned {show(got)}. A probability must be between 0 and 1. "
                       "Check the brackets: 1 is divided by the whole sum (1 + exp(-z)).")
        if close(got, 1 - want, 1e-6):
            raise Fail(f"{start} Your result is 1 - p: here a higher score gives a lower probability. "
                       "A score above 0 must give a probability above 0.5. Check the sign of z inside exp.")
        if close(got, round(want, 2)) or close(got, round(want, 3)) or close(got, round(want, 4)):
            raise Fail(f"{start} The probability is rounded. Return the full value. "
                       "The program rounds only when it prints.")
        raise Fail(f"{start} The probability is p = 1 / (1 + exp(-z)).")


def check_4(names):
    import inspect

    func = names.get("decide_action")
    if callable(func):
        params = list(inspect.signature(func).parameters)
        if len(params) != 2:
            raise Fail(f"decide_action has the parameters ({', '.join(params)}). It must have exactly two: p and cutoff. "
                       "The action is decided from p and the cutoff only. The label is not used.")
    cases = [((0.44, 0.5), "NO REVIEW"), ((0.56, 0.5), "REVIEW"), ((0.68, 0.5), "REVIEW"),
             ((0.5, 0.5), "REVIEW"), ((0.45, 0.4), "REVIEW"), ((0.35, 0.4), "NO REVIEW")]
    got = {args: call(names, "decide_action", *args) for args, _ in cases}
    for args, value in got.items():
        shown = f"decide_action({show(args[0])}, {show(args[1])}) returned {show(value)}."
        if isinstance(value, bool):
            raise Fail(f"{shown} Return the text 'REVIEW' or 'NO REVIEW', not True or False.")
        if value not in ("REVIEW", "NO REVIEW"):
            raise Fail(f"{shown} Return exactly one of two texts: 'REVIEW' or 'NO REVIEW' (capital letters, one space).")
    if got[(0.56, 0.5)] == "NO REVIEW" and got[(0.44, 0.5)] == "REVIEW":
        raise Fail("The two actions are swapped: decide_action(0.56, 0.5) returned 'NO REVIEW' and "
                   "decide_action(0.44, 0.5) returned 'REVIEW'. A high probability must give REVIEW.")
    if got[(0.5, 0.5)] != "REVIEW":
        raise Fail("decide_action(0.5, 0.5) returned 'NO REVIEW'. A probability exactly equal to the cutoff "
                   "must give REVIEW: the rule is 'at or above the cutoff'.")
    if got[(0.45, 0.4)] != "REVIEW" or got[(0.35, 0.4)] != "NO REVIEW":
        raise Fail(f"decide_action(0.45, 0.4) returned {show(got[(0.45, 0.4)])} and decide_action(0.35, 0.4) returned "
                   f"{show(got[(0.35, 0.4)])}. With the cutoff 0.4, 0.45 is above it and 0.35 is below it. "
                   "It looks like your function does not use the parameter cutoff (for example, it uses CUTOFF "
                   "from the top of the file or the number 0.5).")
    for args, want in cases:
        if got[args] != want:
            raise Fail(f"decide_action({show(args[0])}, {show(args[1])}) returned {show(got[args])}, expected "
                       f"{show(want)}. REVIEW when p is at or above the cutoff, else NO REVIEW.")


def check_5(names):
    cases = [(("REVIEW", 1), "TP"), (("REVIEW", 0), "FP"), (("NO REVIEW", 0), "TN"), (("NO REVIEW", 1), "FN")]
    got = {args: call(names, "judge", *args) for args, _ in cases}
    for args, value in got.items():
        if isinstance(value, str) and value.upper() in ("TP", "FP", "TN", "FN") and value != value.upper():
            raise Fail(f"judge({show(args[0])}, {args[1]}) returned {show(value)}. "
                       "Use capital letters: 'TP', 'FP', 'TN' or 'FN'.")
        if value not in ("TP", "FP", "TN", "FN"):
            raise Fail(f"judge({show(args[0])}, {args[1]}) returned {show(value)}. "
                       "Return one of four texts: 'TP', 'FP', 'TN' or 'FN'.")
    if got[("REVIEW", 0)] == "FN" and got[("NO REVIEW", 1)] == "FP":
        raise Fail("judge('REVIEW', 0) returned 'FN' and judge('NO REVIEW', 1) returned 'FP': FP and FN are swapped. "
                   "The second letter is the action: P = REVIEW, N = NO REVIEW. "
                   "The first letter says if the action was right (T) or wrong (F).")
    for args, want in cases:
        if got[args] != want:
            raise Fail(f"judge({show(args[0])}, {args[1]}) returned {show(got[args])}, expected {show(want)}. "
                       "First letter: was the action right (T) or wrong (F)? "
                       "Second letter: the action, P = REVIEW, N = NO REVIEW. Label 1 means a defect.")


# ---- Runner (the same in every card) -------------------------------------------------------------
def run_checks(path):
    """Return one result per step: {"step", "name", "status": "pass" | "fail" | "todo", "message"}."""
    path = Path(path)
    try:
        names = load(path)
    except SyntaxError as error:
        message = f"{path.name} does not run: SyntaxError on line {error.lineno}: {error.msg}."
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
            status, message = "fail", str(problem)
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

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
TITLE = "Six input slots"
STEPS = [(1, 'raw_features'), (2, 'scale_inputs'), (3, 'score')]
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
REC = {"id": "R606", "s1": 2.3, "s2": 3.3, "length_mm": 8.0, "area_mm2": 0.08, "texture": 0.14}
W6 = [7.4325, 8.2377, 3.0041, 7.9456, 8.8704, 7.7853]


def _fhd(s1, s2):
    return [(s1 + s2) / 2, abs(s1 - s2), s1 - s2]


def check_1(names):
    other = {"length_mm": 0.4, "texture": 0.78, "id": "R508", "area_mm2": 0.10, "s2": 3.2, "s1": 3.2}
    third = {"id": "X1", "s1": 4.0, "s2": 2.0, "length_mm": 7.5, "area_mm2": 3.5, "texture": 0.12}
    for rec in (REC, other, third):
        got = call(names, "raw_features", dict(rec))
        want = _fhd(rec["s1"], rec["s2"]) + [rec["length_mm"], rec["area_mm2"], rec["texture"]]
        shown = f"raw_features({rec['id']})"
        if not isinstance(got, (list, tuple)) or len(got) != 6:
            raise Fail(f"{shown} returned {show(got)}. Return a list of six numbers: f, h, d, L, A, T.")
        if not all(is_number(g) for g in got):
            raise Fail(f"{shown} returned {show(got)}. Each of the six slots must hold a number. Read L, A and T "
                       "from the keys length_mm, area_mm2 and texture of the record.")
        if all(close(g, w) for g, w in zip(got, want)):
            if not isinstance(got, list):
                raise Fail(f"{shown} returned a {type(got).__name__}. Return a list (square brackets).")
            continue
        got = list(got)
        start = f"{shown} returned [{', '.join(show(g) for g in got)}], expected [{', '.join(show(w) for w in want)}]."
        if sorted(round(g, 9) for g in got) == sorted(round(w, 9) for w in want):
            raise Fail(f"{start} The numbers are right but some are in the wrong slots. The order is fixed: "
                       "f, h, d, L, A, T. Each weight belongs to one slot.")
        if close(got[3], rec["length_mm"] / 10) or close(got[0], want[0] / 5):
            raise Fail(f"{start} Your list is already divided. Step 1 returns the raw features. "
                       "Step 2 divides them.")
        if close(got[1], want[2]) and want[1] != want[2]:
            raise Fail(f"{start} h is the contrast |s1 - s2|. It is never negative. d = s1 - s2 keeps the sign.")
        raise Fail(f"{start} Use three_features(s1, s2) for f, h, d. Then add length_mm, area_mm2 and texture "
                   "from the record.")


def check_2(names):
    cases = [([2.8, 1.0, -1.0, 8.0, 0.08, 0.14], [5.0, 5.0, 5.0, 10.0, 5.0, 1.0], [0.56, 0.2, -0.2, 0.8, 0.016, 0.14]),
             ([10.0, 4.0], [2.0, 8.0], [5.0, 0.5])]
    for raw, div, want in cases:
        before = list(raw)
        try:
            got = call(names, "scale_inputs", raw, list(div))
        except Fail as problem:
            if len(raw) == 6:
                raise
            raise Fail(f"{problem}. The checks also call the function with other lists. Use the parameters raw "
                       "and divisors, not DIVISORS from the top of the file.") from None
        shown = f"scale_inputs([{', '.join(show(v) for v in before)}], [{', '.join(show(v) for v in div)}])"
        if raw != before:
            raise Fail(f"{shown} changed the input list. Return a new list.")
        if not isinstance(got, list) or len(got) != len(want):
            raise Fail(f"{shown} returned {show(got)}. Return a list with one input per raw feature.")
        if all(close(g, w) for g, w in zip(got, want)):
            continue
        start = f"{shown} returned [{', '.join(show(g) for g in got)}], expected [{', '.join(show(w) for w in want)}]."
        if all(close(g, d / r) for g, r, d in zip(got, before, div) if r):
            raise Fail(f"{start} The division is upside down. Divide the raw feature by its divisor.")
        if all(close(g, r * d) for g, r, d in zip(got, before, div)):
            raise Fail(f"{start} You multiplied. Divide each raw feature by its divisor.")
        raise Fail(f"{start} Divide the raw feature in each position by the divisor in the same position.")
    func = names.get("scale_inputs")
    try:
        got = func([2.8, 1.0, -1.0, 8.0, 0.08, 0.14], [5.0, 5.0, 5.0, 10.0, 5.0])
    except NotImplementedError:
        raise
    except ValueError:
        return
    except Exception as error:
        raise Fail(f"scale_inputs(6 values, 5 divisors) stopped with {type(error).__name__}. Raise ValueError when "
                   "the two lists have different lengths.")
    raise Fail(f"scale_inputs(6 values, 5 divisors) returned {show(got)}. With 5 divisors one slot has no divisor. "
               "zip() stops at the shorter list and drops that slot without a word. Raise ValueError instead.")


def check_3(names):
    x6 = [0.56, 0.2, -0.2, 0.8, 0.016, 0.14]
    cases = [((x6, W6, -8.4208), 4.3764684), (([1.0, 2.0], [3.0, 4.0], 0.5), 11.5), (([2.0], [0.5], -1.25), -0.25)]
    for (x, w, b), want in cases:
        try:
            got = call(names, "score", list(x), list(w), b)
        except Fail as problem:
            if len(x) == 6:
                raise
            raise Fail(f"{problem}. The checks also call the function with other lists. Use the parameters x, "
                       "weights and bias, not WEIGHTS and BIAS from the top of the file.") from None
        if close(got, want, 1e-7):
            continue
        shown = f"score([{', '.join(show(v) for v in x)}], [{', '.join(show(v) for v in w)}], {show(b)})"
        start = f"{shown} returned {show(got, want)}, expected {show(want, got)}."
        if not is_number(got):
            raise Fail(f"{shown} returned {show(got)}. Return one number: the score z.")
        if close(got, want - b):
            raise Fail(f"{start} The bias is missing. Add it once, after the sum.")
        if len(x) > 1 and close(got, sum(w) * sum(x) + b):
            raise Fail(f"{start} You multiplied the two sums. Multiply each input by its own weight, then add.")
        if close(got, want + (len(x) - 1) * b):
            raise Fail(f"{start} The bias is added once per input. Add it only once.")
        raise Fail(f"{start} z = w1*x1 + w2*x2 + ... + bias, with each weight in the same position as its input.")
    func = names.get("score")
    try:
        got = func([0.56, 0.2, -0.2, 0.8, 0.016], W6, -8.4208)
    except NotImplementedError:
        raise
    except ValueError:
        return
    except Exception as error:
        raise Fail(f"score(5 inputs, 6 weights, b) stopped with {type(error).__name__}. Raise ValueError when "
                   "the two lists have different lengths.")
    raise Fail(f"score(5 inputs, 6 weights, b) returned {show(got)}. One weight has no input. zip() drops it "
               "without a word. Raise ValueError when the lengths differ.")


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

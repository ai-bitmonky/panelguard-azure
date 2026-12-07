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
TITLE = "Contrast and direction"
STEPS = [(1, 'contrast'), (2, 'direction'), (3, 'readings_from')]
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
PAIRS = [(2, 4), (1, 5), (4, 2), (2, 2), (5.5, 2.5), (2.5, 3.5), (0, 6)]


def check_1(names):
    for s1, s2 in PAIRS:
        want = abs(s1 - s2)
        got = call(names, "contrast", s1, s2)
        if close(got, want):
            continue
        start = f"contrast({show(s1)}, {show(s2)}) returned {show(got, want)}, expected {show(want, got)}."
        if not is_number(got):
            raise Fail(f"contrast({show(s1)}, {show(s2)}) returned {show(got)}. Return one number.")
        if close(got, s1 - s2):
            raise Fail(f"{start} The contrast is a magnitude: it is never negative. Use the absolute value.")
        if close(got, s2 - s1):
            raise Fail(f"{start} This is s2 - s1, which can be negative. The contrast is |s1 - s2|.")
        if close(got, (s1 - s2) ** 2):
            raise Fail(f"{start} The difference is squared. The contrast is the absolute value |s1 - s2|.")
        raise Fail(f"{start} h = |s1 - s2|.")


def check_2(names):
    every = [(s1, s2, call(names, "direction", s1, s2)) for s1, s2 in PAIRS]
    if all(close(g, s2 - s1) for s1, s2, g in every):
        raise Fail("direction(2, 4) returned 2 and direction(4, 2) returned -2: the sign is reversed. This is "
                   "s2 - s1. The direction is the first reading minus the second: s1 - s2.")
    for s1, s2 in PAIRS:
        want = s1 - s2
        got = call(names, "direction", s1, s2)
        if close(got, want):
            continue
        start = f"direction({show(s1)}, {show(s2)}) returned {show(got, want)}, expected {show(want, got)}."
        if not is_number(got):
            raise Fail(f"direction({show(s1)}, {show(s2)}) returned {show(got)}. Return one number.")
        if close(got, abs(want)):
            raise Fail(f"{start} The sign is lost. d keeps the sign: then (4, 2) gives +2 and (2, 4) gives -2. "
                       "Without the sign, d is the same as h.")
        if close(got, -want):
            raise Fail(f"{start} This is s2 - s1. The direction is the first reading minus the second: s1 - s2.")
        raise Fail(f"{start} d = s1 - s2.")


def check_3(names):
    for f, d, want in [(3.0, -2.0, (2.0, 4.0)), (3.0, 2.0, (4.0, 2.0)), (3.0, -4.0, (1.0, 5.0)),
                       (2.0, 0.0, (2.0, 2.0)), (4.0, 3.0, (5.5, 2.5))]:
        got = call(names, "readings_from", f, d)
        if isinstance(got, list):
            got = tuple(got)
        if isinstance(got, tuple) and len(got) == 2 and close(got[0], want[0]) and close(got[1], want[1]):
            continue
        start = f"readings_from({show(f)}, {show(d)}) returned {show(got, want)}, expected {show(want, got)}."
        if not isinstance(got, tuple) or len(got) != 2:
            raise Fail(f"readings_from({show(f)}, {show(d)}) returned {show(got)}. Return two numbers: (s1, s2).")
        if close(got[0], want[1]) and close(got[1], want[0]) and d != 0:
            raise Fail(f"{start} s1 and s2 are swapped. d = s1 - s2, so s1 is the larger one when d > 0: "
                       "s1 = f + d/2.")
        if close(got[0], f + d) or close(got[1], f - d):
            raise Fail(f"{start} Half of d goes to each side of the mean: s1 = f + d/2 and s2 = f - d/2.")
        raise Fail(f"{start} From f = (s1 + s2) / 2 and d = s1 - s2: s1 = f + d/2, s2 = f - d/2.")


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

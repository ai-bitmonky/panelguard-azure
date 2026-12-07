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
TITLE = "Scaling with a declared recipe"
STEPS = [(1, 'scaled'), (2, 'scale_record'), (3, 'outside_unit_range')]
NEEDS = {2: [(1, "scaled")]}  # step -> earlier steps whose functions it may use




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
    for (v, ref), want in [((8, 10), 0.8), ((0.008, 0.010), 0.8), ((6, 5), 1.2), ((-6, 5), -1.2), ((0.85, 1), 0.85),
                           ((0, 5), 0.0)]:
        got = call(names, "scaled", v, ref)
        if close(got, want):
            continue
        start = f"scaled({show(v)}, {show(ref)}) returned {show(got, want)}, expected {show(want, got)}."
        if not is_number(got):
            raise Fail(f"scaled returned {show(got)}. Return one number.")
        if want > 1 and close(got, 1.0):
            raise Fail(f"{start} The value is clipped to 1. Scaling does not clip: 6 / 5 = 1.2 is a valid scaled "
                       "value.")
        if want < 0 and close(got, abs(want)):
            raise Fail(f"{start} The sign is lost. A signed difference stays negative after scaling.")
        if want < -1 and close(got, -1.0):
            raise Fail(f"{start} The value is clipped to -1. Scaling does not clip.")
        if close(got, v * ref):
            raise Fail(f"{start} Divide by the reference; do not multiply.")
        if close(got, ref / v if v else 0):
            raise Fail(f"{start} The division is upside down: value / reference.")
        raise Fail(f"{start} scaled = value / reference.")


def _scaled(v, r):
    return v / r


def check_2(names):
    func = names.get("scale_record")
    if callable(func) and hasattr(func, "__globals__"):
        func.__globals__["scaled"] = _scaled  # this check tests Step 2 only
    recipe = {"f": 5, "h": 5, "d": 5, "L": 10, "A": 5, "T": 1}
    for record, rec in [({"f": 4.0, "h": 6, "d": -6, "L": 8.0, "A": 3.2, "T": 0.8, "id": "X"}, recipe),
                        ({"a": 3, "b": 9}, {"b": 3})]:
        want = {k: record[k] / d for k, d in rec.items()}
        given = dict(record)
        got = call(names, "scale_record", given, dict(rec))
        if given != record:
            raise Fail(f"scale_record({record}, {rec}) changed the record that it received. Return a NEW dict: "
                       "the program still prints the original values.")
        if isinstance(got, dict) and set(got) == set(want) and all(close(got[k], want[k]) for k in want):
            continue
        start = f"scale_record({record}, {rec}) returned {show(got)}, expected {want}."
        if not isinstance(got, dict):
            raise Fail(f"scale_record returned {show(got)}. Return a dict: feature name -> scaled value.")
        if set(got) != set(want):
            raise Fail(f"{start} Use exactly the feature names of the recipe: names that are not in the recipe "
                       "(like 'id') are left out.")
        if record.get("A") == 3.2 and close(got.get("L", 0), 8.0 / 5):
            raise Fail(f"{start} Each feature has its own divisor: L is divided by 10, not by 5.")
        raise Fail(f"{start} For each name in the recipe: scaled(record[name], recipe[name]).")


def check_3(names):
    cases = [({"f": 0.8, "h": 1.2, "d": -1.2, "L": 0.8, "A": 0.64, "T": 0.8}, ["d", "h"]),
             ({"x": 1.0, "y": -1.0, "z": 0.5}, []), ({"b": 2.5, "a": -3.0}, ["a", "b"])]
    for values, want in cases:
        got = call(names, "outside_unit_range", dict(values))
        if isinstance(got, tuple):
            got = list(got)
        if got == want:
            continue
        start = f"outside_unit_range({values}) returned {show(got)}, expected {want}."
        if not isinstance(got, list):
            raise Fail(f"outside_unit_range returned {show(got)}. Return a list of feature names.")
        if any(not isinstance(g, str) for g in got):
            raise Fail(f"{start} Return the feature NAMES, not the values.")
        if sorted(got) == want:
            raise Fail(f"{start} Sort the names.")
        if "d" in want and "d" not in got or "a" in want and "a" not in got:
            raise Fail(f"{start} A value below -1 is outside the range too. Use abs(v) > 1.")
        if "x" in got or "y" in got:
            raise Fail(f"{start} 1.0 and -1.0 are inside the range -1 to 1. Use > 1, not >= 1.")
        raise Fail(f"{start} Keep the names with a value below -1 or above 1, sorted.")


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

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
TITLE = "One training record"
STEPS = [(1, "feature"), (2, "make_record"), (3, "make_records")]
NEEDS = {2: [(1, "feature")], 3: [(2, "make_record")]}  # step -> earlier steps whose functions it may use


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


# ---- Step checks -----------------------------------------------------------------------------------
def check_1(names):
    cases = [((1, 3), 2.0), ((2, 4), 3.0), ((4, 4), 4.0), ((1, 2), 1.5), ((2, 4, 9), 5.0)]
    for readings, want in cases:
        got = call(names, "feature", readings)
        if close(got, want):
            continue
        start = f"feature({show(readings)}) returned {show(got, want)}, expected {show(want, got)}."
        if not is_number(got):
            raise Fail(f"feature({show(readings)}) returned {show(got)}. Return one number: the mean of the readings.")
        if want != int(want) and close(got, round(want)) and not close(got, math.floor(want)):
            raise Fail(f"{start} The mean is rounded to a whole number. Return the mean as it is, with its decimals.")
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
    cases = [(("P101", (1, 3), 0), 2.0), (("P777", (5, 5), 0), 5.0), (("P778", (0, 2), 1), 1.0)]
    for (panel_id, readings, label), f in cases:
        got = call(names, "make_record", panel_id, readings, label)
        shown = f"make_record({show(panel_id)}, {show(readings)}, {label}) returned {show(got)}."
        if not isinstance(got, dict):
            raise Fail(f"{shown} Return a dict with the keys 'panel', 'f' and 'y'.")
        if set(got) != {"panel", "f", "y"}:
            raise Fail(f"{shown} The dict must have exactly the keys 'panel', 'f' and 'y'. "
                       f"It has: {', '.join(repr(k) for k in got)}.")
        if got["panel"] != panel_id:
            raise Fail(f"{shown} 'panel' must be the panel id that the function gets.")
        if got["f"] == readings or isinstance(got["f"], (tuple, list)):
            raise Fail(f"{shown} 'f' holds the readings. 'f' must be the feature: call feature(readings).")
        if not close(got["f"], f):
            raise Fail(f"{shown} 'f' must be the feature of the readings, here {show(f)}. Call feature from Step 1.")
        if got["y"] != label or isinstance(got["y"], bool) or not isinstance(got["y"], int):
            raise Fail(f"{shown} 'y' must be the label exactly as recorded ({label}). "
                       "Do not compute y from f: the model never makes the label.")


def check_3(names):
    sensor = [("P101", (1, 3)), ("P102", (2, 4)), ("P103", (3, 5)), ("P104", (4, 4))]
    inspector = [("P103", 1), ("P101", 0), ("P102", 0)]
    want = [("P101", 2.0, 0), ("P102", 3.0, 0), ("P103", 4.0, 1)]
    sensor2 = [("P205", (6, 2)), ("P201", (0, 2)), ("P203", (5, 5))]
    inspector2 = [("P999", 1), ("P201", 1), ("P205", 0), ("P203", 0)]
    want2 = [("P205", 4.0, 0), ("P201", 1.0, 1), ("P203", 5.0, 0)]
    for s_log, i_log, expected in ((sensor, inspector, want), (sensor2, inspector2, want2)):
        got = call(names, "make_records", s_log, i_log)
        if not isinstance(got, list) or not all(isinstance(r, dict) and {"panel", "f", "y"} <= set(r) for r in got):
            raise Fail(f"make_records returned {show(got)}. Return a list of records made with make_record.")
        rows = [(r["panel"], r["f"], r["y"]) for r in got]
        if rows == expected or (len(rows) == len(expected) and all(
                a[0] == b[0] and close(a[1], b[1]) and a[2] == b[2] for a, b in zip(rows, expected))):
            continue
        ids = [r[0] for r in rows]
        start = f"With the sensor ids {[p for p, _ in s_log]} and the inspector ids {[p for p, _ in i_log]}, " \
                f"your records are {[(r[0], r[2]) for r in rows]} (panel, y)."
        by_position = [(p, lab) for (p, _), (_, lab) in zip(s_log, i_log)]
        if [(r[0], r[2]) for r in rows] == by_position:
            raise Fail(f"{start} The labels are taken by their position in the inspector log. The two logs have "
                       "different orders: find each label by the panel id.")
        missing = [p for p, _, _ in expected if p not in ids]
        extra = [p for p in ids if p not in [e[0] for e in expected]]
        if extra:
            raise Fail(f"{start} {extra[0]} has no label in the inspector log, so it gets no record. "
                       "Do not guess a label.")
        if missing:
            raise Fail(f"{start} {missing[0]} is missing, but it has a label in the inspector log.")
        if sorted(ids) == sorted(e[0] for e in expected) and ids != [e[0] for e in expected]:
            raise Fail(f"{start} The order is wrong. Return the records in the order of the sensor log.")
        raise Fail(f"{start} Expected {[(e[0], e[2]) for e in expected]}. Each record needs the label of its own "
                   "panel id.")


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

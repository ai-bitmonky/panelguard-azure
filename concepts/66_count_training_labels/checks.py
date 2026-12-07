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
TITLE = "Count the training labels"
STEPS = [(1, 'count_labels'), (2, 'class_shares'), (3, 'counts_by_tray')]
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
def _recs(labels, trays=None):
    trays = trays or [1] * len(labels)
    return [{"id": f"X{i}", "tray": t, "label": y} for i, (y, t) in enumerate(zip(labels, trays))]


def check_1(names):
    tray1 = [0, 0, 1, 0, 1, 1, 0, 1, 0, 1, 0, 1]
    cases = [(_recs(tray1 + [0] * 8 + [1] * 12, [1] * 12 + [2] * 8 + [3] * 12), {0: 14, 1: 18}), (_recs([0, 0, 0]), {0: 3, 1: 0}),
             (_recs([1]), {0: 0, 1: 1})]
    for records, want in cases:
        got = call(names, "count_labels", records)
        shown = f"count_labels({len(records)} records with {want[0]} labels 0 and {want[1]} labels 1)"
        if not isinstance(got, dict):
            raise Fail(f"{shown} returned {show(got)}. Return a dict with the keys 0 and 1.")
        if got == want:
            continue
        if set(got) != {0, 1}:
            if set(map(str, got)) == {"0", "1"} or "accepted" in got or "damaged" in got:
                raise Fail(f"{shown} returned {got}. Use the keys 0 and 1 (the label values), not texts.")
            raise Fail(f"{shown} returned {got}. The dict must have both keys 0 and 1, also when a class has "
                       "no records: then its count is 0.")
        if got == {0: 20, 1: 12}:
            raise Fail(f"{shown} returned {got}. This is the count from the tray descriptions: it treats all of "
                       "tray 1 as accepted. Count the label of each record, not its tray.")
        if got == {0: want[1], 1: want[0]}:
            raise Fail(f"{shown} returned {got}. The two counts are swapped: key 0 is accepted, key 1 is damaged.")
        raise Fail(f"{shown} returned {got}, expected {want}. Count the label of each record.")


def check_2(names):
    cases = [({0: 14, 1: 18}, (0.4375, 0.5625)), ({0: 990, 1: 10}, (0.99, 0.01)), ({0: 3, 1: 1}, (0.75, 0.25))]
    for counts, want in cases:
        got = call(names, "class_shares", dict(counts))
        shown = f"class_shares({counts})"
        if not isinstance(got, (tuple, list)) or len(got) != 2:
            raise Fail(f"{shown} returned {show(got)}. Return two numbers: (share accepted, share damaged).")
        if close(got[0], want[0]) and close(got[1], want[1]):
            continue
        start = f"{shown} returned ({show(got[0])}, {show(got[1])}), expected ({show(want[0])}, {show(want[1])})."
        if close(got[0], want[1]) and close(got[1], want[0]):
            raise Fail(f"{start} The two shares are swapped. The first is the share of accepted records (label 0).")
        if close(got[0], 100 * want[0]):
            raise Fail(f"{start} Return fractions between 0 and 1, not percents. The program prints the percents.")
        if counts[1] and close(got[0], counts[0] / counts[1]):
            raise Fail(f"{start} You divided one class by the other. Divide each class by the total of both classes.")
        if any(close(g, round(w, 2)) for g, w in zip(got, want)) and not all(close(g, w) for g, w in zip(got, want)):
            raise Fail(f"{start} The shares are rounded. Return the full values.")
        raise Fail(f"{start} Share = count of the class / number of all records.")


def check_3(names):
    labels = [0, 1, 1, 0, 0, 1, 1]
    trays = [1, 1, 2, 2, 2, 3, 3]
    want = {1: {0: 1, 1: 1}, 2: {0: 2, 1: 1}, 3: {0: 0, 1: 2}}
    got = call(names, "counts_by_tray", _recs(labels, trays))
    shown = "counts_by_tray(7 records in trays 1, 2 and 3)"
    if not isinstance(got, dict):
        raise Fail(f"{shown} returned {show(got)}. Return a dict: tray -> {{0: accepted, 1: damaged}}.")
    if got == want:
        return
    if set(got) != {1, 2, 3}:
        raise Fail(f"{shown} returned the keys {sorted(got, key=str)}. Use the tray numbers 1, 2, 3 as keys.")
    inner = [got[t] for t in (1, 2, 3)]
    if all(isinstance(c, dict) for c in inner) and inner[0] is inner[1]:
        raise Fail(f"{shown} returned {got}. All trays share one counting dict, so every tray shows the totals. "
                   "Create a new dict {0: 0, 1: 0} for each tray. dict.fromkeys(trays, {0: 0, 1: 0}) uses the same "
                   "dict for every key.")
    if all(isinstance(c, dict) for c in inner) and got[3].get(0) is None:
        raise Fail(f"{shown} returned {got}. Tray 3 has no accepted record, but its count dict must still have "
                   "the key 0 with the value 0.")
    raise Fail(f"{shown} returned {got}, expected {want}.")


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

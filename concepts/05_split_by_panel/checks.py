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
TITLE = "Split by physical panel"
STEPS = [(1, "group_by_panel"), (2, "assign_splits"), (3, "leaked_panels")]
NEEDS = {3: [(1, "group_by_panel")]}  # step -> earlier steps whose functions it may use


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
PHOTOS_A = [
    {"photo": "IMG-1", "panel": "P101", "view": "A"},
    {"photo": "IMG-2", "panel": "P101", "view": "B"},
    {"photo": "IMG-3", "panel": "P201", "view": "A"},
    {"photo": "IMG-4", "panel": "P301", "view": "A"},
    {"photo": "IMG-5", "panel": "P301", "view": "B"},
]
PHOTOS_B = [  # panels in mixed order, one panel with three photos
    {"photo": "X7", "panel": "P305", "view": "A"},
    {"photo": "X2", "panel": "P102", "view": "A"},
    {"photo": "X9", "panel": "P305", "view": "B"},
    {"photo": "X4", "panel": "P102", "view": "B"},
    {"photo": "X5", "panel": "P305", "view": "A-rotated"},
]


def check_1(names):
    for photos, want in ((PHOTOS_A, {"P101": ["IMG-1", "IMG-2"], "P201": ["IMG-3"], "P301": ["IMG-4", "IMG-5"]}),
                         (PHOTOS_B, {"P305": ["X7", "X9", "X5"], "P102": ["X2", "X4"]})):
        got = call(names, "group_by_panel", [dict(p) for p in photos])
        if got == want:
            continue
        start = f"group_by_panel returned {show(got, want)}, expected {show(want, got)}."
        if not isinstance(got, dict):
            raise Fail(f"group_by_panel returned {show(got)}. Return a dict: panel id -> list of photo ids.")
        if set(got) == {p["photo"] for p in photos}:
            raise Fail(f"{start} The keys are photo ids. The keys must be the panel ids.")
        if set(got) != set(want):
            raise Fail(f"{start} The keys must be the panel ids: {', '.join(sorted(want))}.")
        if all(isinstance(v, (set, tuple)) for v in got.values()):
            raise Fail(f"{start} Each value must be a list of photo ids, in the order of the photos.")
        if all(isinstance(v, list) and len(v) == 1 for v in got.values()):
            raise Fail(f"{start} Each panel has only one photo id: the list is replaced for every photo. "
                       "Append to the list of the panel.")
        if all(sorted(map(str, got[k])) == sorted(want[k]) for k in want):
            raise Fail(f"{start} The photo ids are right, but their order is not the order of the photos.")
        raise Fail(f"{start} Each list must hold all photo ids of that panel.")


def check_2(names):
    split_of_panel = {"P305": "test", "P102": "validation"}
    for photos, splits, want in (
            (PHOTOS_A, {"P101": "train", "P201": "validation", "P301": "test"},
             {"IMG-1": "train", "IMG-2": "train", "IMG-3": "validation", "IMG-4": "test", "IMG-5": "test"}),
            (PHOTOS_B, split_of_panel, {"X7": "test", "X2": "validation", "X9": "test", "X4": "validation",
                                        "X5": "test"})):
        got = call(names, "assign_splits", [dict(p) for p in photos], dict(splits))
        if got == want:
            continue
        start = f"assign_splits returned {show(got, want)}, expected {show(want, got)}."
        if not isinstance(got, dict):
            raise Fail(f"assign_splits returned {show(got)}. Return a dict: photo id -> split.")
        if set(got) == set(splits):
            raise Fail(f"{start} The keys are panel ids. The keys must be the photo ids: every photo gets a split.")
        if set(got) != set(want):
            raise Fail(f"{start} The dict must have one key for every photo id.")
        by_panel = {}
        for p in photos:
            by_panel.setdefault(p["panel"], set()).add(got[p["photo"]])
        if any(len(s) > 1 for s in by_panel.values()):
            raise Fail(f"{start} Two photos of the same physical panel got different splits. "
                       "Look up the split with the panel id of the photo.")
        raise Fail(f"{start} The split of a photo is split_of_panel[panel id of the photo].")


def check_3(names):
    cases = [
        (PHOTOS_A, {"IMG-1": "train", "IMG-2": "train", "IMG-3": "validation", "IMG-4": "test", "IMG-5": "test"},
         []),
        (PHOTOS_A, {"IMG-1": "train", "IMG-2": "test", "IMG-3": "validation", "IMG-4": "test", "IMG-5": "test"},
         ["P101"]),
        (PHOTOS_B, {"X7": "train", "X2": "test", "X9": "train", "X4": "validation", "X5": "validation"},
         ["P102", "P305"]),
    ]
    for photos, photo_splits, want in cases:
        got = call(names, "leaked_panels", [dict(p) for p in photos], dict(photo_splits))
        if isinstance(got, (set, tuple)):
            raise Fail(f"leaked_panels returned {show(got)}. Return a sorted list of panel ids.")
        if got == want:
            continue
        shown = ", ".join(f"{p['photo']} ({p['panel']}) {photo_splits[p['photo']]}" for p in photos)
        start = f"For the photos {shown}, leaked_panels returned {show(got, want)}, expected {show(want, got)}."
        if not isinstance(got, list):
            raise Fail(f"leaked_panels returned {show(got)}. Return a sorted list of panel ids.")
        if any(g in photo_splits for g in got):
            raise Fail(f"{start} Return panel ids, not photo ids.")
        if sorted(got) == want:
            raise Fail(f"{start} Sort the list of panel ids.")
        if set(want) - set(got) and photos is PHOTOS_B:
            raise Fail(f"{start} A panel with photos in validation and another split is not reported. Any two "
                       "different splits are leakage, not only train and test.")
        if set(got) - set(want):
            raise Fail(f"{start} A panel with several photos in the SAME split does not leak. "
                       "Count the different splits of a panel, not its photos.")
        raise Fail(f"{start} A panel leaks when its photos are in more than one split.")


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

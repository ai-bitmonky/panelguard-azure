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
TITLE = "Same mean, different labels"
STEPS = [(1, 'group_by_feature'), (2, 'label_counts'), (3, 'colliding_features')]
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
REVISED = [{"id": "P201", "readings": (2, 4), "label": 0}, {"id": "P202", "readings": (2.5, 3.5), "label": 0},
           {"id": "P203", "readings": (2, 2), "label": 0}, {"id": "P204", "readings": (1, 5), "label": 1},
           {"id": "P205", "readings": (4, 2), "label": 1}, {"id": "P206", "readings": (5.5, 2.5), "label": 1}]
OTHER = [{"id": "Q1", "readings": (1, 1, 4), "label": 1}, {"id": "Q2", "readings": (6, 0), "label": 0},
         {"id": "Q3", "readings": (2, 2, 2), "label": 0}, {"id": "Q4", "readings": (0, 4), "label": 0}]


def check_1(names):
    for panels, want in [(REVISED, {3.0: ["P201", "P202", "P204", "P205"], 2.0: ["P203"], 4.0: ["P206"]}),
                         (OTHER, {2.0: ["Q1", "Q3", "Q4"], 3.0: ["Q2"]})]:
        got = call(names, "group_by_feature", panels)
        if isinstance(got, dict) and got == want:
            continue
        ids = [p["id"] for p in panels]
        start = f"For the panels {', '.join(ids)}, group_by_feature returned {show(got)}, expected {want}."
        if not isinstance(got, dict):
            raise Fail(f"group_by_feature returned {show(got)}. Return a dict: f -> list of panel ids.")
        keys = list(got)
        if keys and all(isinstance(k, tuple) for k in keys):
            raise Fail(f"{start} The keys are the readings. The model does not see the readings: group by "
                       "the feature f.")
        if keys and set(keys) <= set(ids):
            raise Fail(f"{start} The keys are panel ids. The model does not see the panel id: group by f.")
        if any(isinstance(v, (str, dict)) for v in got.values()):
            raise Fail(f"{start} Each value must be a list of ids, because several panels can share one f.")
        if sorted(len(v) for v in got.values()) == sorted(1 for _ in panels):
            raise Fail(f"{start} Each group has only one panel. Panels with the same f go into one list.")
        if panels is OTHER and got.get(1.0) == ["Q1"]:
            raise Fail(f"{start} Use all readings of a panel for f: a panel can have more than two.")
        raise Fail(f"{start} Key = feature(readings). Value = the ids with this f, in the order of the panels.")


def check_2(names):
    for panels, want in [(REVISED, {3.0: (2, 2), 2.0: (1, 0), 4.0: (0, 1)}),
                         (OTHER, {2.0: (2, 1), 3.0: (1, 0)})]:
        got = call(names, "label_counts", panels)
        if isinstance(got, dict) and {k: tuple(v) if isinstance(v, list) else v for k, v in got.items()} == want:
            continue
        ids = [p["id"] for p in panels]
        start = f"For the panels {', '.join(ids)}, label_counts returned {show(got)}, expected {want}."
        if not isinstance(got, dict):
            raise Fail(f"label_counts returned {show(got)}. Return a dict: f -> (accepted, damaged).")
        swapped = {k: (v[1], v[0]) for k, v in want.items()}
        if {k: tuple(v) for k, v in got.items() if isinstance(v, (tuple, list))} == swapped:
            raise Fail(f"{start} The two counts are swapped. First the accepted panels (label 0), "
                       "then the damaged panels (label 1).")
        if any(not isinstance(v, (tuple, list)) or len(v) != 2 for v in got.values()):
            raise Fail(f"{start} Each value must be a pair: (number of accepted, number of damaged).")
        if panels is OTHER and 1.0 in got:
            raise Fail(f"{start} Use all readings of a panel for f, with the given function feature(readings): "
                       "a panel can have more than two.")
        if any(sum(v) == 1 for k, v in got.items() if k in want and sum(want[k]) > 1):
            raise Fail(f"{start} Each f group counts only one panel. Add 1 for every panel with this f; "
                       "do not overwrite the counts.")
        raise Fail(f"{start} For each panel: find its f, then add 1 to the accepted count (label 0) or to the "
                   "damaged count (label 1).")


def check_3(names):
    cases = [({3.0: (2, 2), 2.0: (1, 0), 4.0: (0, 1)}, [3.0]),
             ({5.0: (1, 1), 1.0: (3, 0), 2.0: (2, 4)}, [2.0, 5.0]),
             ({1.0: (2, 0), 2.0: (0, 3)}, []),
             ({7.0: (1, 3), 6.0: (4, 1)}, [6.0, 7.0])]
    for counts, want in cases:
        got = call(names, "colliding_features", counts)
        if isinstance(got, tuple):
            got = list(got)
        if got == want:
            continue
        start = f"colliding_features({counts}) returned {show(got)}, expected {want}."
        if not isinstance(got, list):
            raise Fail(f"colliding_features({counts}) returned {show(got)}. Return a list of f values.")
        if sorted(got) == want:
            raise Fail(f"{start} Sort the list from small to large.")
        if set(got) == set(counts):
            raise Fail(f"{start} Every f is in the list. Keep only an f that has BOTH labels: "
                       "at least one accepted AND at least one damaged panel.")
        if got == sorted(f for f, (a, d) in counts.items() if a > 1 and d > 1):
            raise Fail(f"{start} A group with 1 accepted and 1 damaged panel is also a collision. "
                       "One panel of each label is enough: use > 0, not > 1.")
        raise Fail(f"{start} Keep the f values where accepted > 0 and damaged > 0.")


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

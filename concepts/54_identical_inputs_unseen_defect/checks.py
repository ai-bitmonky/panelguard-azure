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
TITLE = "Identical inputs, unseen defect"
STEPS = [(1, 'identical_input_pairs'), (2, 'cutoff_to_catch'), (3, 'false_alarms')]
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
TEST = [{"id": "P301", "readings": (1, 2), "label": 0}, {"id": "P302", "readings": (2, 3), "label": 0},
        {"id": "P303", "readings": (2, 4), "label": 0}, {"id": "P304", "readings": (2, 4), "label": 1},
        {"id": "P305", "readings": (3, 3), "label": 0}, {"id": "P306", "readings": (2, 3), "label": 1},
        {"id": "P307", "readings": (1, 5), "label": 1}, {"id": "P308", "readings": (3, 3), "label": 1}]
TP = [0.016421767257110816, 0.08557067515145006, 0.40603661158460436, 0.40603661158460436, 0.06698773463733058,
      0.08557067515145006, 0.8668235052078275, 0.06698773463733058]
OTHER = [{"id": "A", "readings": (2, 4), "label": 1}, {"id": "B", "readings": (4, 2), "label": 0},
         {"id": "C", "readings": (2, 4), "label": 0}, {"id": "D", "readings": (2, 4), "label": 1}]


def check_1(names):
    for panels, want in [(TEST, [("P302", "P306"), ("P303", "P304"), ("P305", "P308")]),
                         (OTHER, [("C", "A"), ("C", "D")])]:
        got = call(names, "identical_input_pairs", [dict(p) for p in panels])
        got_l = [tuple(g) if isinstance(g, list) else g for g in got] if isinstance(got, (list, tuple)) else got
        if got_l == want:
            continue
        start = f"identical_input_pairs returned {show(got)}, expected {want}."
        if not isinstance(got_l, list):
            raise Fail(f"identical_input_pairs returned {show(got)}. Return a list of (accepted id, damaged id) pairs.")
        if sorted(got_l) == sorted(want):
            raise Fail(f"{start} Keep the order of the panels: go through the accepted panels in order, and for "
                       "each one through the damaged panels in order.")
        flipped = [(b, a) for a, b in want]
        if sorted(got_l) == sorted(flipped):
            raise Fail(f"{start} Put the accepted id first and the damaged id second.")
        if panels is OTHER and ("B", "A") in got_l:
            raise Fail(f"{start} (2, 4) and (4, 2) are different inputs: their d differs (-2 and +2). "
                       "Compare features(readings), not only the mean or the sorted readings.")
        if any(a == b for a, b in got_l if True):
            raise Fail(f"{start} A panel is paired with itself.")
        if len(got_l) > len(want):
            raise Fail(f"{start} Some pairs have the same label. Pair an accepted panel (label 0) with a damaged "
                       "panel (label 1).")
        raise Fail(f"{start} Pair each accepted panel with each damaged panel that has the same features(readings).")


def check_2(names):
    cases = [((TEST, TP, ["P304", "P306", "P307", "P308"]), TP[7]), ((TEST, TP, ["P304", "P307"]), TP[3]),
             ((TEST, TP, ["P307"]), TP[6])]
    for (panels, probs, ids), want in cases:
        got = call(names, "cutoff_to_catch", [dict(p) for p in panels], list(probs), list(ids))
        if close(got, want, 1e-12):
            continue
        start = f"cutoff_to_catch(..., {ids}) returned {show(got)}, expected {want!r}."
        if not is_number(got):
            raise Fail(f"cutoff_to_catch returned {show(got)}. Return one number: a cutoff.")
        if any(close(got, round(want, k), 1e-12) for k in (2, 3, 4)):
            raise Fail(f"{start} The cutoff is rounded. The exact p of P308 is 0.066987..., so the rounded cutoff "
                       "0.067 is ABOVE it and P308 gets no review. Decisions use unrounded scores.")
        if close(got, min(probs)):
            raise Fail(f"{start} This is the lowest p of ALL panels. Use only the panels whose id is in ids.")
        if close(got, max(p for pn, p in zip(panels, probs) if pn["id"] in ids)):
            raise Fail(f"{start} This is the highest p of the panels to catch: the others would be missed. "
                       "Every panel in ids needs p >= cutoff, so take their LOWEST p.")
        raise Fail(f"{start} Return the lowest p among the panels whose id is in ids.")


def check_3(names):
    cases = [((TEST, TP, TP[7]), 3), ((TEST, TP, TP[3]), 1), ((TEST, TP, 0.5), 0), ((TEST, TP, 0.01), 4),
             ((TEST, TP, TP[1]), 2)]
    for (panels, probs, c), want in cases:
        got = call(names, "false_alarms", [dict(p) for p in panels], list(probs), c)
        if is_number(got) and got == want:
            continue
        start = f"false_alarms(..., cutoff={c!r}) returned {show(got)}, expected {want}."
        if not is_number(got):
            raise Fail(f"false_alarms returned {show(got)}. Return a whole number.")
        if got == sum(1 for p in probs if p >= c):
            raise Fail(f"{start} You counted every reviewed panel. A false alarm is an ACCEPTED panel (label 0) "
                       "with p >= cutoff.")
        if got == sum(1 for pn, p in zip(panels, probs) if pn["label"] == 0 and p > c):
            raise Fail(f"{start} A panel with p exactly at the cutoff gets REVIEW: use p >= cutoff. P305 has the "
                       "same p as P308, so it is reviewed too.")
        if got == sum(1 for pn, p in zip(panels, probs) if pn["label"] == 0 and p < c):
            raise Fail(f"{start} You counted the accepted panels BELOW the cutoff (TN). Count those at or above it.")
        raise Fail(f"{start} Count the panels with label 0 and p >= cutoff.")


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

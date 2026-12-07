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
TITLE = "The frozen test fails"
STEPS = [(1, 'missed_defects'), (2, 'recall'), (3, 'release_decision')]
NEEDS = {2: [(1, "missed_defects")]}  # step -> earlier steps whose functions it may use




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
TEST = [{"id": "P301", "label": 0}, {"id": "P302", "label": 0}, {"id": "P303", "label": 0}, {"id": "P304", "label": 1},
        {"id": "P305", "label": 0}, {"id": "P306", "label": 1}, {"id": "P307", "label": 1}, {"id": "P308", "label": 1}]
TPROBS = [0.0164, 0.0856, 0.4060, 0.4060, 0.0670, 0.0856, 0.8668, 0.0670]
SMALL = [{"id": "A", "label": 1}, {"id": "B", "label": 0}, {"id": "C", "label": 1}]


def check_1(names):
    cases = [((TEST, TPROBS, 0.5), ["P304", "P306", "P308"]), ((TEST, TPROBS, 0.3), ["P306", "P308"]),
             ((SMALL, [0.5, 0.9, 0.49], 0.5), ["C"]), ((SMALL, [0.7, 0.1, 0.8], 0.5), [])]
    for (panels, probs, c), want in cases:
        got = call(names, "missed_defects", [dict(p) for p in panels], list(probs), c)
        if isinstance(got, tuple):
            got = list(got)
        if got == want:
            continue
        start = f"missed_defects(..., cutoff={show(c)}) returned {show(got)}, expected {want}."
        if not isinstance(got, list):
            raise Fail(f"missed_defects returned {show(got)}. Return a list of panel ids.")
        ids = {p["id"]: p for p in panels}
        if any(g in ids and ids[g]["label"] == 0 for g in got):
            raise Fail(f"{start} The list has accepted panels. A missed defect is a DAMAGED panel (label 1) "
                       "that is not reviewed.")
        if any(g in ids and probs[panels.index(ids[g])] >= c for g in got):
            raise Fail(f"{start} The list has a panel with p at or above the cutoff: that panel gets REVIEW. "
                       "Missed means p < cutoff.")
        if probs == [0.5, 0.9, 0.49] and got == []:
            raise Fail(f"{start} p = 0.49 is below the cutoff 0.5, so C is missed.")
        if sorted(got) == sorted(want):
            raise Fail(f"{start} Keep the order of the panels.")
        raise Fail(f"{start} Keep the id of each panel with label 1 and p < cutoff.")


def check_2(names):
    cases = [((TEST, TPROBS, 0.5), 0.25), ((TEST, TPROBS, 0.3), 0.5), ((TEST, TPROBS, 0.06), 1.0),
             ((SMALL, [0.5, 0.9, 0.49], 0.5), 0.5)]
    for (panels, probs, c), want in cases:
        got = call(names, "recall", [dict(p) for p in panels], list(probs), c)
        if close(got, want):
            continue
        start = f"recall(..., cutoff={show(c)}) returned {show(got, want)}, expected {show(want, got)}."
        if not is_number(got):
            raise Fail(f"recall returned {show(got)}. Return one number from 0 to 1.")
        reviewed = [p for p in probs if p >= c]
        tp = sum(1 for pnl, p in zip(panels, probs) if pnl["label"] == 1 and p >= c)
        if reviewed and close(got, tp / len(reviewed)):
            raise Fail(f"{start} This is TP / (all reviewed panels), the precision. Recall divides by all "
                       "DAMAGED panels: TP / (TP + FN).")
        if close(got, tp / len(panels)):
            raise Fail(f"{start} You divided by all panels. Recall divides by the damaged panels only.")
        if close(got, want * 100):
            raise Fail(f"{start} Return a fraction from 0 to 1, not a percent.")
        if probs == [0.5, 0.9, 0.49] and close(got, 0.0):
            raise Fail(f"{start} p = 0.5 is at the cutoff 0.5, so it gets REVIEW: use p >= cutoff.")
        raise Fail(f"{start} Recall = (damaged panels with p >= cutoff) / (all damaged panels).")


def check_3(names):
    cases = [((0.25, 0, 1), "FAIL"), ((1.0, 1, 1), "PASS"), ((1.0, 0, 1), "PASS"), ((1.0, 3, 1), "FAIL"),
             ((0.5, 1, 1), "FAIL"), ((1.0, 2, 2), "PASS"), ((0.75, 0, 3), "FAIL")]
    for (r, fp, max_fp), want in cases:
        got = call(names, "release_decision", r, fp, max_fp)
        if got == want:
            continue
        start = f"release_decision({show(r)}, {fp}, {max_fp}) returned {show(got)}, expected {want!r}."
        if got not in ("PASS", "FAIL"):
            raise Fail(f"release_decision({show(r)}, {fp}, {max_fp}) returned {show(got)}. Return the text 'PASS' "
                       "or 'FAIL'.")
        if want == "FAIL" and r < 1.0 and fp <= max_fp:
            raise Fail(f"{start} FP is within the target, but recall is {r:.0%}. The gate needs BOTH targets: recall 100% AND "
                       f"FP <= {max_fp}. One target alone is not enough.")
        if want == "FAIL" and fp > max_fp:
            raise Fail(f"{start} FP = {fp} is more than {max_fp}. The gate needs both targets.")
        if want == "PASS" and max_fp != 1:
            raise Fail(f"{start} Use the parameter max_fp, not MAX_FP or the number 1.")
        if want == "PASS" and fp == max_fp:
            raise Fail(f"{start} FP = {max_fp} is allowed: the target is FP <= {max_fp}.")
        raise Fail(f"{start} PASS only when recall == 1.0 and fp <= max_fp.")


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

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
TITLE = "Re-score the saved checkpoints"
STEPS = [(1, 'rescore'), (2, 'validation_loss_sum'), (3, 'best_checkpoint')]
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
PANELS_REF = [{"id": "P201", "readings": (2, 4), "label": 0}, {"id": "P202", "readings": (2.5, 3.5), "label": 0},
              {"id": "P203", "readings": (2, 2), "label": 0}, {"id": "P204", "readings": (1, 5), "label": 1},
              {"id": "P205", "readings": (4, 2), "label": 1}, {"id": "P206", "readings": (5.5, 2.5), "label": 1}]


def _sig(z):
    return 1 / (1 + math.exp(-z))


def shl(value):
    """show() for a list: floats with at most 4 decimals."""
    return show(tuple(value)).replace("(", "[").replace(")", "]") if isinstance(value, list) else show(value)


def check_1(names):
    for w, b, panels in [(1.98, -6.79, PANELS_REF), (0.5, -1.25, PANELS_REF[:3]),
                         (1.0, 0.0, [{"id": "X", "readings": (1, 2, 6), "label": 0}])]:
        want = [_sig(w * sum(p["readings"]) / len(p["readings"]) + b) for p in panels]
        got = call(names, "rescore", w, b, [dict(p) for p in panels])
        if isinstance(got, tuple):
            got = list(got)
        if isinstance(got, list) and len(got) == len(want) and all(close(g, x, 1e-6) for g, x in zip(got, want)):
            continue
        start = f"rescore({show(w)}, {show(b)}, ...) returned {shl(got)}, expected {shl(want)}."
        if not isinstance(got, list) or len(got) != len(want):
            raise Fail(f"rescore({show(w)}, {show(b)}, ...) returned {shl(got)}. "
                       f"Return a list with one probability per panel ({len(want)} panels).")
        if all(is_number(g) for g in got):
            if all(close(g, w * sum(p["readings"]) / len(p["readings"]) + b) for g, p in zip(got, panels)):
                raise Fail(f"{start} These are the scores z. Turn each score into a probability with probability(z).")
            if all(close(g, round(x, 4)) or close(g, round(x, 2)) for g, x in zip(got, want)):
                raise Fail(f"{start} The probabilities are rounded. Return the full values.")
            if w != 1.98 and all(close(g, _sig(1.98 * sum(p["readings"]) / len(p["readings"]) - 6.79), 1e-6)
                                 for g, p in zip(got, panels)):
                raise Fail(f"{start} Your function uses SAVED_W and SAVED_B. Use the parameters w and b.")
            if all(close(g, 1 - x, 1e-6) for g, x in zip(got, want)):
                raise Fail(f"{start} The values are 1 - p. Check the sign of z inside probability.")
        raise Fail(f"{start} For each panel: f = feature(readings), z = w * f + b, p = probability(z).")


def check_2(names):
    cases = [([0.2994, 0.0557, 0.7558], [0, 0, 1]), ([0.5], [1]), ([0.9, 0.1, 0.3, 0.6], [1, 0, 1, 0])]
    for probs, labels in cases:
        want = sum(-math.log(p) if y == 1 else -math.log(1 - p) for p, y in zip(probs, labels))
        got = call(names, "validation_loss_sum", list(probs), list(labels))
        if close(got, want, 1e-6):
            continue
        start = f"validation_loss_sum({probs}, {labels}) returned {show(got, want)}, expected {show(want, got)}."
        if not is_number(got):
            raise Fail(f"validation_loss_sum({probs}, {labels}) returned {show(got)}. Return one number: the sum S.")
        if close(got, want / len(probs), 1e-6):
            raise Fail(f"{start} This is the mean loss. The table compares sums: return the SUM of the losses.")
        if close(got, -want, 1e-6):
            raise Fail(f"{start} The sign is wrong. The loss is MINUS the logarithm: -ln(p) or -ln(1 - p).")
        swapped = sum(-math.log(1 - p) if y == 1 else -math.log(p) for p, y in zip(probs, labels))
        if close(got, swapped, 1e-6):
            raise Fail(f"{start} The two labels are swapped. For a damaged panel (label 1) the loss is -ln(p); "
                       "for an accepted panel (label 0) it is -ln(1 - p).")
        if close(got, sum(-math.log(p) for p in probs), 1e-6):
            raise Fail(f"{start} Every panel uses -ln(p). An accepted panel (label 0) uses -ln(1 - p).")
        raise Fail(f"{start} S = sum of -ln(p) for label 1 and -ln(1 - p) for label 0.")


def check_3(names):
    table = {(0.10, 10): 3.902, (0.10, 100): 3.767, (0.50, 100): 3.494, (1.00, 100): 3.461, (1.00, 10): 4.235,
             (2.00, 5000): 5.969}
    tie = {(0.50, 300): 2.5, (2.00, 100): 2.5, (0.10, 10): 3.0}
    tie_first = {(0.10, 10): 3.0, (1.00, 10): 2.5, (0.50, 300): 2.5}  # the fewer updates come first here
    for t, want in [(table, (1.00, 100)), (tie, (2.00, 100)), (tie_first, (1.00, 10)), ({(0.1, 5): 1.0}, (0.1, 5))]:
        got = call(names, "best_checkpoint", dict(t))
        if isinstance(got, list):
            got = tuple(got)
        if got == want:
            continue
        start = f"best_checkpoint returned {show(got)}, expected {want}."
        if is_number(got):
            raise Fail(f"{start} This is a loss value. Return the KEY (rate, updates) of the lowest loss.")
        if got == max(t, key=t.get):
            raise Fail(f"{start} This is the HIGHEST loss. Lower is better: choose the lowest S.")
        if t in (tie, tie_first) and got in t and t[got] == 2.5:
            raise Fail(f"{start} Two checkpoints have the same S = 2.5. The declared tie rule: choose the one with "
                       "fewer updates.")
        raise Fail(f"{start} Return the key with the lowest S.")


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

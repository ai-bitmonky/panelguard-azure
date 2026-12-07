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
TITLE = "Same action, different loss"
STEPS = [(1, "panel_result"), (2, "missed_defects"), (3, "rank_by_loss")]
NEEDS = {2: [(1, "panel_result")], 3: [(1, "panel_result")]}  # step -> earlier steps whose functions it may use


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
def fmt(value):
    """Like show(), also inside dicts and lists: floats with at most 4 decimals."""
    if isinstance(value, dict):
        return "{" + ", ".join(f"{k!r}: {fmt(v)}" for k, v in value.items()) + "}"
    if isinstance(value, list):
        return "[" + ", ".join(fmt(v) for v in value) + "]"
    if isinstance(value, tuple):
        return "(" + ", ".join(fmt(v) for v in value) + ("," if len(value) == 1 else "") + ")"
    return show(value)


def check_1(names):
    cases = [(0.49, 1, 0.5), (0.01, 1, 0.5), (0.44, 0, 0.5), (0.44, 1, 0.5), (0.7, 1, 0.5), (0.9, 0, 0.5), (0.47, 1, 0.45)]
    for p, y, cutoff in cases:
        got = call(names, "panel_result", p, y, cutoff)
        q = p if y == 1 else 1 - p
        want = {"action": "REVIEW" if p >= cutoff else "NO REVIEW", "q": q, "loss": -math.log(q)}
        shown = f"panel_result({show(p)}, {y}, {show(cutoff)}) returned {fmt(got)}."
        if not isinstance(got, dict) or set(got) != set(want):
            raise Fail(f"{shown} Return a dict with exactly the keys 'action', 'q' and 'loss'.")
        if got["action"] != want["action"]:
            if got["action"] == ("REVIEW" if y == 1 else "NO REVIEW"):
                raise Fail(f"{shown} The action follows the label. The action uses only p and the cutoff: "
                           "decide_action(p, cutoff).")
            raise Fail(f"{shown} 'action' must be decide_action(p, cutoff) = {show(want['action'])}.")
        if not close(got["q"], q):
            if close(got["q"], max(p, 1 - p)):
                raise Fail(f"{shown} q is the larger side of the bar. q is the probability of the recorded label: "
                           "q_for_label(p, y). Here that is the smaller side.")
            if close(got["q"], 1 - q):
                raise Fail(f"{shown} q is the other side of the bar. y = 1 gives q = p, y = 0 gives q = 1 - p.")
            raise Fail(f"{shown} 'q' must be q_for_label(p, y) = {show(q)}.")
        if not close(got["loss"], -math.log(q), 1e-7):
            if close(got["loss"], -math.log(p)):
                raise Fail(f"{shown} The loss was computed from p. The loss is loss(q).")
            raise Fail(f"{shown} 'loss' must be loss(q) = {show(-math.log(q))}, not rounded.")


def check_2(names):
    panels = [{"panel": "P101", "p": 0.44, "y": 0}, {"panel": "A", "p": 0.49, "y": 1}, {"panel": "B", "p": 0.01, "y": 1},
              {"panel": "C", "p": 0.7, "y": 1}, {"panel": "D", "p": 0.8, "y": 0}]
    for order, cutoff, want in ((panels, 0.5, ["A", "B"]), (panels, 0.45, ["B"]), (panels, 0.49, ["B"]),
                                (panels[::-1], 0.5, ["B", "A"])):
        got = call(names, "missed_defects", [dict(p) for p in order], cutoff)
        if got == want:
            continue
        start = f"missed_defects(..., {show(cutoff)}) returned {show(got, want)}, expected {show(want, got)}."
        if not isinstance(got, list):
            raise Fail(f"missed_defects returned {show(got)}. Return a list of panel names.")
        if "P101" in got:
            raise Fail(f"{start} P101 is accepted (y = 0). NO REVIEW for an accepted panel is right, not a miss.")
        if "D" in got or "C" in got:
            raise Fail(f"{start} A missed defect is damaged (y = 1) AND gets NO REVIEW.")
        if cutoff == 0.49 and got == ["A", "B"]:
            raise Fail(f"{start} A has p = 0.49, equal to the cutoff 0.49. p >= cutoff gives REVIEW, so A is not "
                       "a missed defect. Use the action from Step 1 or decide_action.")
        if cutoff != 0.5 and got == ["A", "B"]:
            raise Fail(f"{start} With the cutoff 0.45, A (p = 0.49) gets REVIEW. Use the parameter cutoff.")
        if sorted(got) == sorted(want):
            raise Fail(f"{start} Keep the order of the panels.")
        raise Fail(f"{start} Return the damaged panels (y = 1) whose action is NO REVIEW.")


def check_3(names):
    panels = [{"panel": "P101", "p": 0.44, "y": 0}, {"panel": "A", "p": 0.49, "y": 1}, {"panel": "B", "p": 0.01, "y": 1},
              {"panel": "C", "p": 0.7, "y": 1}]
    got = call(names, "rank_by_loss", [dict(p) for p in panels], 0.5)
    own = {p["panel"]: call(names, "panel_result", p["p"], p["y"], 0.5)["loss"] for p in panels}
    want = sorted(own.items(), key=lambda pair: pair[1], reverse=True)
    if not isinstance(got, list) or not all(isinstance(x, (tuple, list)) and len(x) == 2 for x in got):
        raise Fail(f"rank_by_loss returned {fmt(got)}. Return a list of (panel name, loss) pairs.")
    names_got = [x[0] for x in got]
    if names_got == [x[0] for x in reversed(want)]:
        raise Fail(f"rank_by_loss returned the order {names_got}: the smallest loss first. Sort the largest loss first.")
    if len(got) != len(panels):
        raise Fail(f"rank_by_loss returned {len(got)} pairs for {len(panels)} panels. Rank all panels.")
    if names_got != [x[0] for x in want]:
        raise Fail(f"rank_by_loss returned the order {names_got}, expected {[x[0] for x in want]}: sorted by the loss, "
                   "largest first.")
    for (name, value), (_, expected) in zip(got, want):
        if not close(value, expected):
            raise Fail(f"The loss of {name} is {show(value, expected)}, expected {show(expected, value)} from panel_result. "
                       "Do not round.")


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

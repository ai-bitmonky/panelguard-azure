"""Automatic checks for the steps of this card.

    python checks.py              check starter.py (your file)
    python checks.py buggy.py     check another file
    python checks.py --json       print the result as JSON (the browser page uses this)

Do not change this file. When a check fails, its message says what is wrong. It does not show the code.
"""
import json
import inspect
import math
import numbers
import re
import sys
import textwrap
from pathlib import Path

HERE = Path(__file__).resolve().parent
TITLE = "Probability, label, action"
STEPS = [(1, "decide_action"), (2, "predict"), (3, "judge_after")]
NEEDS = {2: [(1, "decide_action")], 3: [(2, "predict")]}  # step -> earlier steps whose functions it may use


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
    func = names.get("decide_action")
    if callable(func):
        params = list(inspect.signature(func).parameters)
        if len(params) != 2:
            raise Fail(f"decide_action has the parameters ({', '.join(params)}). It must have exactly two: p and "
                       "cutoff. The action is decided from p and the cutoff only. The label is not used.")
    cases = [((0.44, 0.5), "NO REVIEW"), ((0.56, 0.5), "REVIEW"), ((0.68, 0.5), "REVIEW"),
             ((0.5, 0.5), "REVIEW"), ((0.45, 0.4), "REVIEW"), ((0.35, 0.4), "NO REVIEW")]
    got = {args: call(names, "decide_action", *args) for args, _ in cases}
    for args, value in got.items():
        shown = f"decide_action({show(args[0])}, {show(args[1])}) returned {show(value)}."
        if isinstance(value, bool):
            raise Fail(f"{shown} Return the text 'REVIEW' or 'NO REVIEW', not True or False.")
        if value not in ("REVIEW", "NO REVIEW"):
            raise Fail(f"{shown} Return exactly one of two texts: 'REVIEW' or 'NO REVIEW' (capital letters, one space).")
    if got[(0.56, 0.5)] == "NO REVIEW" and got[(0.44, 0.5)] == "REVIEW":
        raise Fail("The two actions are swapped: decide_action(0.56, 0.5) returned 'NO REVIEW' and "
                   "decide_action(0.44, 0.5) returned 'REVIEW'. A high probability must give REVIEW.")
    if got[(0.5, 0.5)] != "REVIEW":
        raise Fail("decide_action(0.5, 0.5) returned 'NO REVIEW'. A probability exactly equal to the cutoff "
                   "must give REVIEW: the rule is 'at or above the cutoff'.")
    if got[(0.45, 0.4)] != "REVIEW" or got[(0.35, 0.4)] != "NO REVIEW":
        raise Fail(f"decide_action(0.45, 0.4) returned {show(got[(0.45, 0.4)])} and decide_action(0.35, 0.4) returned "
                   f"{show(got[(0.35, 0.4)])}. With the cutoff 0.4, 0.45 is above it and 0.35 is below it. "
                   "It looks like your function does not use the parameter cutoff (for example, it uses CUTOFF "
                   "from the top of the file or the number 0.5).")
    for args, want in cases:
        if got[args] != want:
            raise Fail(f"decide_action({show(args[0])}, {show(args[1])}) returned {show(got[args])}, expected "
                       f"{show(want)}. REVIEW when p is at or above the cutoff, else NO REVIEW.")


def check_2(names):
    func = names.get("predict")
    if callable(func):
        params = list(inspect.signature(func).parameters)
        if len(params) != 4:
            raise Fail(f"predict has the parameters ({', '.join(params)}). It must have exactly four: readings, w, b "
                       "and cutoff. The prediction does not use the label.")
    for readings, w, b, cutoff in (((1, 3), 0.5, -1.25, 0.5), ((2, 4), 0.5, -1.25, 0.5), ((2, 4), 1.0, -3.0, 0.3),
                                   ((0, 2, 4), 2.0, -3.0, 0.9)):
        got = call(names, "predict", readings, w, b, cutoff)
        f = sum(readings) / len(readings)
        z = w * f + b
        p = 1 / (1 + math.exp(-z))
        shown = f"predict({show(readings)}, {show(w)}, {show(b)}, {show(cutoff)}) returned {fmt(got)}."
        if not isinstance(got, dict) or set(got) != {"f", "z", "p", "action"}:
            raise Fail(f"{shown} Return a dict with exactly the keys 'f', 'z', 'p' and 'action'.")
        if not close(got["f"], f):
            raise Fail(f"{shown} 'f' must be feature(readings) = {show(f)}.")
        if not close(got["z"], z):
            raise Fail(f"{shown} 'z' must be score(f, w, b) = {show(z)}. Use the parameters w and b, not W and B.")
        if not close(got["p"], p, 1e-7):
            raise Fail(f"{shown} 'p' must be probability(z) = {show(p)}, not rounded.")
        own = call(names, "decide_action", p, cutoff)
        if got["action"] != own:
            given = names.get("CUTOFF")
            if is_number(given) and given != cutoff and got["action"] == call(names, "decide_action", p, given):
                raise Fail(f"{shown} 'action' must be decide_action(p, cutoff) = {show(own)}. Use the parameter "
                           "cutoff, not CUTOFF.")
            if got["action"] == call(names, "decide_action", z, cutoff):
                raise Fail(f"{shown} 'action' was decided from z. The cutoff is compared with the probability p: "
                           "decide_action(p, cutoff).")
            raise Fail(f"{shown} 'action' must be decide_action(p, cutoff) = {show(own)}.")


def check_3(names):
    panels = [{"id": "P101", "readings": (1, 3), "label": 0}, {"id": "P102", "readings": (2, 4), "label": 0},
              {"id": "P103", "readings": (3, 5), "label": 1}, {"id": "P104", "readings": (0, 1), "label": 1}]
    flipped = [dict(p, label=1 - p["label"]) for p in panels]
    for w, b, cutoff in ((0.5, -1.25, 0.5), (0.5, -1.25, 0.4)):
        rows = call(names, "judge_after", [dict(p) for p in panels], w, b, cutoff)
        rows_flipped = call(names, "judge_after", [dict(p) for p in flipped], w, b, cutoff)
        if not isinstance(rows, list) or len(rows) != len(panels) or not all(isinstance(r, dict) for r in rows):
            raise Fail(f"judge_after returned {fmt(rows)}. Return a list with one dict per panel.")
        for panel, row, row_f in zip(panels, rows, rows_flipped):
            shown = f"For {panel['id']} (cutoff {show(cutoff)}) your row is {fmt(row)}."
            if set(row) != {"panel", "action", "label", "outcome"}:
                raise Fail(f"{shown} Each dict must have exactly the keys 'panel', 'action', 'label' and 'outcome'.")
            if row["panel"] != panel["id"] or row["label"] != panel["label"]:
                raise Fail(f"{shown} 'panel' and 'label' must be the id and the label of the panel, in the order of "
                           "the panels.")
            own_action = call(names, "predict", panel["readings"], w, b, cutoff)["action"]
            if row_f["action"] != row["action"]:
                raise Fail(f"{shown} When the label of {panel['id']} changes, its action changes too: the label is "
                           "used to decide. The action must come from predict only.")
            if row["action"] != own_action:
                raise Fail(f"{shown} 'action' must be predict(readings, w, b, cutoff)['action'] = {show(own_action)}. "
                           "Use the parameters w, b and cutoff.")
            want = call(names, "outcome", row["action"], panel["label"])
            if row["outcome"] != want:
                raise Fail(f"{shown} 'outcome' must be outcome(action, label) = {show(want)}.")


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

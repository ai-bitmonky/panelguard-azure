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
TITLE = "Weight and bias move the score"
STEPS = [(1, "scores_for_weights"), (2, "scores_for_biases"), (3, "predicted_change")]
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


def _list_message(func, args, got, want):
    start = f"{func}({', '.join(fmt(a) for a in args)}) returned {fmt(got)}, expected {fmt(want)}."
    if not isinstance(got, list):
        return f"{func} returned {fmt(got)}. Return a list with one score per value."
    if len(got) != len(want):
        return f"{start} Return one score for each value in the list."
    return start


def check_1(names):
    for f, b, weights in ((2.0, -1.25, [-1, -0.5, 0, 0.5, 1]), (3.0, 0.5, [2, -1]), (0.0, 1.0, [5, 7])):
        want = [w * f + b for w in weights]
        given = list(weights)
        got = call(names, "scores_for_weights", f, b, given)
        if given != weights:
            raise Fail(f"scores_for_weights changed the list of weights to {show(given)}. Do not change the input "
                       "list: return a new list of scores.")
        if isinstance(got, list) and len(got) == len(want) and all(close(g, x) for g, x in zip(got, want)):
            continue
        message = _list_message("scores_for_weights", (f, b, weights), got, want)
        if isinstance(got, list) and len(got) == len(want):
            if all(close(g, w * (f + b)) for g, w in zip(got, weights)):
                message += " The bias was multiplied by the weight. The score is w * f + b."
            elif all(close(g, w * f) for g, w in zip(got, weights)):
                message += " The bias is missing. The score is w * f + b."
            elif all(close(g, w + f + b) for g, w in zip(got, weights)):
                message += " The weight was added to f. The weight multiplies f."
            else:
                message += " Each score is w * f + b with the fixed f and b."
        raise Fail(message)


def check_2(names):
    for f, w, biases in ((2.0, 0.5, [-2, -1, 0, 1, 2]), (3.0, -1.0, [0.5, 4]), (0.0, 2.0, [1, -1])):
        want = [w * f + b for b in biases]
        given = list(biases)
        got = call(names, "scores_for_biases", f, w, given)
        if given != biases:
            raise Fail(f"scores_for_biases changed the list of biases to {show(given)}. Do not change the input "
                       "list: return a new list of scores.")
        if isinstance(got, list) and len(got) == len(want) and all(close(g, x) for g, x in zip(got, want)):
            continue
        message = _list_message("scores_for_biases", (f, w, biases), got, want)
        if isinstance(got, list) and len(got) == len(want):
            if all(close(g, w * (f + b)) for g, b in zip(got, biases)):
                message += " The bias was multiplied by the weight. The bias is only added: w * f + b."
            elif all(close(g, b * f + w) for g, b in zip(got, biases)):
                message += " The bias multiplies f here, and w is added. The score is w * f + b."
            elif all(close(g, 0.5 * f + b) for g, b in zip(got, biases)) and w != 0.5:
                message += " Your function uses W = 0.50 from the top of the file. Use the parameter w."
            else:
                message += " Each score is w * f + b with the fixed f and w."
        raise Fail(message)


def check_3(names):
    cases = [((2.0, 1.0, 0.0), 2.0), ((3.0, 0.0, 0.1), 0.1), ((4.0, 0.0, 0.1), 0.1), ((4.0, 1.0, 0.0), 4.0),
             ((2.0, 0.5, -0.25), 0.75), ((5.0, -0.2, 0.3), -0.7)]
    for (f, dw, db), want in cases:
        got = call(names, "predicted_change", f, dw, db)
        if close(got, want):
            continue
        start = f"predicted_change({show(f)}, {show(dw)}, {show(db)}) returned {show(got, want)}, expected {show(want, got)}."
        if not is_number(got):
            raise Fail(f"predicted_change returned {show(got)}. Return one number: the change of z.")
        if close(got, f * (dw + db)):
            raise Fail(f"{start} The bias change was multiplied by f. Only the weight multiplies f: "
                       "dz = f * dw + db.")
        if close(got, dw + db):
            raise Fail(f"{start} The weight change was not multiplied by f. dz = f * dw + db.")
        if close(got, f * dw):
            raise Fail(f"{start} The bias change is missing. dz = f * dw + db.")
        raise Fail(f"{start} dz = f * dw + db.")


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

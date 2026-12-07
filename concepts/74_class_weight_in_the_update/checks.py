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
TITLE = "A class weight in the update"
STEPS = [(1, 'record_weights'), (2, 'weighted_gradient'), (3, 'one_update')]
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
def check_1(names):
    cases = [(([0, 1], {0: 1.0, 1: 99.0}), [1.0, 99.0]), (([1, 0, 0, 1], {0: 0.5, 1: 50.0}), [50.0, 0.5, 0.5, 50.0]),
             (([0, 0], {0: 2.0, 1: 3.0}), [2.0, 2.0])]
    for (labels, cw), want in cases:
        got = call(names, "record_weights", list(labels), dict(cw))
        shown = f"record_weights({labels}, {cw})"
        if not isinstance(got, list):
            raise Fail(f"{shown} returned {show(got)}. Return a list with one weight per record.")
        if len(got) == len(want) and all(close(g, w) for g, w in zip(got, want)):
            continue
        if len(got) != len(labels):
            raise Fail(f"{shown} returned {got}. Return one weight per record ({len(labels)} records), not one per class.")
        if got == [cw[1 - y] for y in labels]:
            raise Fail(f"{shown} returned {got}, expected {want}. Each record got the weight of the other class. "
                       "Use the record's own label as the key.")
        raise Fail(f"{shown} returned {got}, expected {want}. The weight of a record is class_weights[its label].")


def check_2(names):
    cases = [(([0.5, -1.0], [1.0, 1.0]), -0.25), (([0.5, -1.0], [1.0, 99.0]), -0.985), (([0.5, -1.0], [2.0, 198.0]), -0.985),
             (([0.2, 0.4, -0.6], [1.0, 1.0, 2.0]), -0.15)]
    for (grads, weights), want in cases:
        got = call(names, "weighted_gradient", list(grads), list(weights))
        shown = f"weighted_gradient({grads}, {weights})"
        if close(got, want):
            continue
        start = f"{shown} returned {show(got, want)}, expected {show(want, got)}."
        if not is_number(got):
            raise Fail(f"{shown} returned {show(got)}. Return one number.")
        num = sum(a * g for a, g in zip(weights, grads))
        if close(got, num / len(grads)):
            raise Fail(f"{start} You divided by the number of records. Divide by the sum of the weights: "
                       "sum(a_i * g_i) / sum(a_i).")
        if close(got, num):
            raise Fail(f"{start} This is the weighted sum. Divide it by the sum of the weights.")
        if close(got, sum(grads) / len(grads)):
            raise Fail(f"{start} The weights are not used. Multiply each gradient by its weight first.")
        raise Fail(f"{start} G = sum(a_i * g_i) / sum(a_i).")


def _ref_record_weights(labels, class_weights):
    return [class_weights[y] for y in labels]


def _ref_weighted_gradient(gradients, weights):
    return sum(a * g for a, g in zip(weights, gradients)) / sum(weights)


def check_3(names):
    # Step 3 is checked on its own: during this check, Steps 1 and 2 are the reference versions.
    saved = {k: names.get(k) for k in ("record_weights", "weighted_gradient")}
    names["record_weights"], names["weighted_gradient"] = _ref_record_weights, _ref_weighted_gradient
    try:
        _check_3(names)
    finally:
        names.update(saved)


def _check_3(names):
    batch = [{"id": "CW-A", "f": 1.0, "y": 0}, {"id": "CW-D", "f": 2.0, "y": 1}]
    cases = [((0.0, 0.0, 0.10, {0: 1.0, 1: 99.0}), 0.0985), ((0.0, 0.0, 0.10, {0: 1.0, 1: 1.0}), 0.025),
             ((0.5, -1.25, 0.5, {0: 1.0, 1: 3.0}), None)]
    for (w, b, alpha, cw), want in cases:
        if want is None:
            ps = [1 / (1 + math.exp(-(w * r["f"] + b))) for r in batch]
            g = [(p - r["y"]) * r["f"] for p, r in zip(ps, batch)]
            a = [cw[r["y"]] for r in batch]
            want = w - alpha * sum(x * y for x, y in zip(a, g)) / sum(a)
        got = call(names, "one_update", w, b, alpha, [dict(r) for r in batch], dict(cw))
        shown = f"one_update(w={show(w)}, b={show(b)}, alpha={show(alpha)}, batch CW-A and CW-D, {cw})"
        if close(got, want):
            continue
        if not is_number(got):
            raise Fail(f"{shown} returned {show(got)}. Return the new w, one number.")
        start = f"{shown} returned {got:.6f}, expected {want:.6f}."
        if abs(got - want) < 2e-3:
            raise Fail(f"{start} Close, but not the same. Did you update w after each record? Compute all gradients "
                       "from the old w first, then make one update for the whole batch.")
        if close(got, w + (want - w) * -1):
            raise Fail(f"{start} The step goes the wrong way. The update is w - alpha * G.")
        if close(got, (want - w) / -alpha) or close(got, -(want - w) / alpha):
            raise Fail(f"{start} This is the gradient G. Return the new weight: w - alpha * G.")
        if close(got, w - (want - w) / -alpha):
            raise Fail(f"{start} The learning rate is missing. The update is w - alpha * G.")
        raise Fail(f"{start} Compute p and the gradient of each record from the old w, then the weighted mean "
                   "gradient G (Steps 1 and 2), then w - alpha * G.")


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

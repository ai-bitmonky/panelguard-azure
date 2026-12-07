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
TITLE = "A small trial on b"
STEPS = [(1, "slope"), (2, "trial_bias"), (3, "direction")]
NEEDS = {2: [(1, "slope")]}  # step -> earlier steps whose functions it may use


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
def s8(value):
    """A number with up to 8 decimals: these losses differ only in the third decimal or later."""
    if isinstance(value, float):
        text = f"{value:.8f}".rstrip("0")
        return text + "0" if text.endswith(".") else text
    return show(value)


def _mean_loss(w, b, F=(2, 3, 4), Y=(0, 0, 1)):
    total = 0.0
    for f, y in zip(F, Y):
        p = 1 / (1 + math.exp(-(w * f + b)))
        total += -(y * math.log(p) + (1 - y) * math.log(1 - p))
    return total / len(F)


def check_1(names):
    cases = [((0.59624995, 0.59852571, 0.01), 0.227576), ((0.5, 0.4, 0.1), -1.0), ((1.0, 1.3, 0.5), 0.6),
             ((0.2, 0.2, 0.01), 0.0)]
    for (old, new, step), want in cases:
        got = call(names, "slope", old, new, step)
        if close(got, want, 1e-7):
            continue
        start = f"slope({s8(old)}, {s8(new)}, {s8(step)}) returned {s8(got)}, expected {s8(want)}."
        if not is_number(got):
            raise Fail(f"slope returned {s8(got)}. Return one number.")
        if close(got, -want, 1e-7):
            raise Fail(f"{start} The sign is wrong. The change of the loss is new minus old.")
        if close(got, new - old):
            raise Fail(f"{start} This is dL, the change of the loss. Divide it by the step.")
        if close(got, (new - old) * step):
            raise Fail(f"{start} You multiplied by the step. The slope is dL divided by the step.")
        if close(got, round(want, 2)) or close(got, round(want, 4)):
            raise Fail(f"{start} The slope is rounded. Return the full value.")
        raise Fail(f"{start} slope = (loss_new - loss_old) / step.")


def check_2(names):
    for w, b, step in ((0.5, -1.25, 0.01), (0.5, -1.25, 0.1), (0.3, 0.2, 0.05)):
        got = call(names, "trial_bias", w, b, step)
        old = _mean_loss(w, b)
        want = call(names, "slope", old, _mean_loss(w, b + step), step)
        if close(got, want, 1e-6):
            continue
        start = f"trial_bias({s8(w)}, {s8(b)}, {s8(step)}) returned {s8(got)}, expected {s8(want)}."
        if not is_number(got):
            raise Fail(f"trial_bias returned {s8(got)}. Return one number: the slope.")
        if close(got, (_mean_loss(w + step, b) - old) / step, 1e-6):
            raise Fail(f"{start} Your trial changed w. Change only b: mean_loss(w, b + step).")
        if close(got, (_mean_loss(w, b - step) - old) / step, 1e-6):
            raise Fail(f"{start} Your trial moved b down. The trial is b + step.")
        if close(got, (round(_mean_loss(w, b + step), 2) - round(old, 2)) / step, 1e-6):
            raise Fail(f"{start} The losses are rounded before the subtraction. Rounded losses hide the change: "
                       "keep full precision.")
        if close(got, (_mean_loss(0.5, b + step) - _mean_loss(0.5, b)) / step, 1e-6) and w != 0.5:
            raise Fail(f"{start} Your function uses W from the top of the file. Use the parameter w.")
        raise Fail(f"{start} Compute mean_loss(w, b) and mean_loss(w, b + step), then the slope.")


def check_3(names):
    cases = [(0.227576, "reduce b"), (-0.4, "increase b"), (0.0, "keep b"), (3.0, "reduce b"), (-0.001, "increase b")]
    for s, want in cases:
        got = call(names, "direction", s)
        if got == want:
            continue
        start = f"direction({s8(s)}) returned {s8(got)}, expected {s8(want)}."
        if got not in ("reduce b", "increase b", "keep b"):
            raise Fail(f"{start} Return one of three texts: 'reduce b', 'increase b', 'keep b'.")
        if (s > 0 and got == "increase b") or (s < 0 and got == "reduce b"):
            raise Fail(f"{start} The direction is reversed. A positive slope means the loss rises as b rises, so "
                       "reduce b to lower the loss.")
        raise Fail(f"{start} Above 0: reduce b. Below 0: increase b. Exactly 0: keep b.")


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

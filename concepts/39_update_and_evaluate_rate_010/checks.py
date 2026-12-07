"""Automatic checks for the steps of this card.

    python checks.py              check starter.py (your file)
    python checks.py buggy.py     check another file
    python checks.py --json       print the result as JSON (the browser page uses this)

Do not change this file. When a check fails, its message says what is wrong. It does not show the code.
"""
import json
import math
from decimal import Decimal, ROUND_HALF_UP
import numbers
import re
import sys
import textwrap
from pathlib import Path

HERE = Path(__file__).resolve().parent
TITLE = "Update with rate 0.10, then evaluate"
STEPS = [(1, "first_update"), (2, "evaluate"), (3, "improvement")]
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
def _r(x):
    return float(Decimal(str(x)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


PANELS_REF = [{"id": "P101", "readings": (1, 3), "label": 0}, {"id": "P102", "readings": (2, 4), "label": 0},
              {"id": "P103", "readings": (3, 5), "label": 1}]


def _panel(panel, w, b):
    f = sum(panel["readings"]) / len(panel["readings"])
    z = _r(_r(w * f) + b)
    p = _r(1 / _r(1 + _r(math.exp(-z))))
    q = p if panel["label"] == 1 else _r(1 - p)
    return f, p, _r(-math.log(q))


def _same(a, b):
    return is_number(a) and abs(a - b) < 1e-9


def _step(old, g, eta):
    return _r(old - _r(eta * g))


def check_1(names):
    for args in ((0.5, -1.25, 0.43, 0.23, 0.1), (0.5, -1.25, 0.43, 0.23, 0.5), (0.28, -1.37, -0.17, 0.04, 0.5)):
        w, b, gw, gb, eta = args
        want = (_step(w, gw, eta), _step(b, gb, eta))
        got = call(names, "first_update", *args)
        shown = "first_update(" + ", ".join(show(a) for a in args) + ")"
        if not (isinstance(got, (tuple, list)) and len(got) == 2 and all(is_number(v) for v in got)):
            raise Fail(f"{shown} returned {show(got)}. Return a tuple of two numbers: (w_new, b_new).")
        if _same(got[0], want[0]) and _same(got[1], want[1]):
            continue
        start = f"{shown} returned {show(tuple(got), want)}, expected {show(want, tuple(got))}."
        if _same(got[0], _step(w, gb, eta)) or _same(got[1], _step(b, gw, eta)):
            raise Fail(f"{start} A parameter got the other gradient. The weight uses g_w, the bias uses g_b.")
        if args != (0.5, -1.25, 0.43, 0.23, 0.1) and _same(got[0], 0.46) and _same(got[1], -1.27):
            raise Fail(f"{start} Your function uses the numbers from the top of the file. Use the parameters.")
        if _same(got[0], _r(w + _r(eta * gw))):
            raise Fail(f"{start} The step was added. ws_step subtracts it: use ws_step.")
        raise Fail(f"{start} Return (ws_step(w, g_w, eta), ws_step(b, g_b, eta)).")


def check_2(names):
    for w, b in ((0.46, -1.27), (0.28, -1.37), (0.37, -1.39)):
        losses = [_panel(p, w, b)[2] for p in PANELS_REF]
        want_mean = _r(_r(sum(losses)) / 3)
        got = call(names, "evaluate", w, b)
        shown = f"evaluate({show(w)}, {show(b)})"
        if not (isinstance(got, (tuple, list)) and len(got) == 2 and isinstance(got[0], (list, tuple)) and is_number(got[1])):
            raise Fail(f"{shown} returned {show(got)}. Return a tuple (losses, mean): a list of 3 losses and one number.")
        got_losses, got_mean = list(got[0]), got[1]
        fmt = lambda vs: "[" + ", ".join(show(v) for v in vs) + "]"
        start = f"{shown} returned ({fmt(got_losses)}, {show(got_mean)}), expected ({fmt(losses)}, {show(want_mean)})."
        old = [_panel(p, 0.5, -1.25)[2] for p in PANELS_REF]
        if len(got_losses) == 3 and all(_same(a, c) for a, c in zip(got_losses, old)):
            raise Fail(f"{start} These are the losses of the old model (w = 0.50, b = -1.25). Run the forward pass at "
                       "the state (w, b) that the function gets.")
        if len(got_losses) == 3 and all(_same(a, _panel(p, w, b)[1]) for a, p in zip(got_losses, PANELS_REF)):
            raise Fail(f"{start} These are the probabilities. ws_panel returns (f, p, loss): take the loss.")
        if not (len(got_losses) == 3 and all(_same(a, c) for a, c in zip(got_losses, losses))):
            raise Fail(f"{start} losses must be the third value of ws_panel(panel, w, b) for each panel, in order.")
        if _same(got_mean, _r(sum(losses))):
            raise Fail(f"{start} mean is the sum. Use ws_mean(losses).")
        if not _same(got_mean, want_mean):
            raise Fail(f"{start} mean must be ws_mean(losses).")


def check_3(names):
    for old, new in ((0.60, 0.58), (0.60, 0.55), (0.55, 0.54), (0.5, 0.62)):
        want = _r(old - new)
        got = call(names, "improvement", old, new)
        if _same(got, want):
            continue
        start = f"improvement({show(old)}, {show(new)}) returned {show(got, want)}, expected {show(want, got)}."
        if not is_number(got):
            raise Fail(f"improvement({show(old)}, {show(new)}) returned {show(got)}. Return one number.")
        if _same(got, -want):
            raise Fail(f"{start} The sign is wrong. Compute old minus new and keep the sign: a lower new loss gives a "
                       "positive improvement, a higher new loss a negative one.")
        if _same(got, old / new) or _same(got, _r(old / new)):
            raise Fail(f"{start} This is a ratio. The improvement is the difference old minus new.")
        raise Fail(f"{start} Return round_half_up(old_mean - new_mean).")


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

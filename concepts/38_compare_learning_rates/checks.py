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
TITLE = "Compare learning rates from one start"
STEPS = [(1, "one_step"), (2, "compare_rates"), (3, "verdict")]
NEEDS = {2: [(1, 'one_step')]}  # step -> earlier steps whose functions it may use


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


def rounded(got, want):
    """True when got is want rounded to 1 to 8 decimals."""
    return is_number(got) and any(math.isclose(got, round(want, n), rel_tol=1e-12, abs_tol=1e-15) for n in range(1, 9))


# ---- Step checks ---------------------------------------------------------------------------------
PANELS_REF = [((1, 3), 0), ((2, 4), 0), ((3, 5), 1)]


def _loss(w, b):
    t = 0.0
    for r, y in PANELS_REF:
        p = 1 / (1 + math.exp(-(w * sum(r) / 2 + b)))
        t += -math.log(p if y == 1 else 1 - p)
    return t / 3


def _grads(w, b):
    gw = gb = 0.0
    for r, y in PANELS_REF:
        f = sum(r) / 2
        g = 1 / (1 + math.exp(-(w * f + b))) - y
        gw += g * f
        gb += g
    return gw / 3, gb / 3


def _pair(got):
    return isinstance(got, (tuple, list)) and len(got) == 2 and all(is_number(v) for v in got)


def check_1(names):
    for w, b, a in ((0.5, -1.25, 0.1), (0.5, -1.25, 0.5), (0.28, -1.37, 0.5), (0.0, 0.0, 2.0)):
        gw, gb = _grads(w, b)
        want = (w - a * gw, b - a * gb)
        got = call(names, "one_step", w, b, a)
        shown = f"one_step({show(w)}, {show(b)}, {show(a)})"
        if not _pair(got):
            raise Fail(f"{shown} returned {show(got)}. Return a tuple of two numbers: (w_new, b_new).")
        if close(got[0], want[0]) and close(got[1], want[1]):
            continue
        start = f"{shown} returned {show(tuple(got), want)}, expected {show(want, tuple(got))}."
        if close(got[0], w + a * gw):
            raise Fail(f"{start} You added the step. Subtract alpha * G.")
        if close(got[0], w - gw):
            raise Fail(f"{start} The learning rate is missing.")
        if rounded(got[0], want[0]) or rounded(got[1], want[1]):
            raise Fail(f"{start} The result is rounded. This card works at full precision.")
        if (w, b) != (0.5, -1.25) and close(got[0], w - a * _grads(0.5, -1.25)[0]):
            raise Fail(f"{start} The gradients come from W0 and B0. Use batch_gradients(w, b) with the parameters.")
        if close(got[1], b - a * gw):
            raise Fail(f"{start} b was moved with G_w. The bias uses G_b.")
        raise Fail(f"{start} (w - alpha * G_w, b - alpha * G_b) with (G_w, G_b) = batch_gradients(w, b).")


def check_2(names):
    for w, b, rates in ((0.5, -1.25, [0.1, 0.5, 5.0]), (0.28, -1.37, [0.5, 0.1])):
        got = call(names, "compare_rates", w, b, list(rates))
        shown = f"compare_rates({show(w)}, {show(b)}, {rates})"
        if not isinstance(got, (list, tuple)) or len(got) != len(rates):
            raise Fail(f"{shown} returned {show(got) if not isinstance(got, list) else str(len(got)) + ' rows'}. "
                       f"Return one row per rate: {len(rates)} rows.")
        cw, cb = w, b
        for i, (a, row) in enumerate(zip(rates, got)):
            if not (isinstance(row, (tuple, list)) and len(row) == 4 and all(is_number(v) for v in row)):
                raise Fail(f"{shown}: row {i + 1} is {row!r}. Each row is (alpha, w_new, b_new, loss_new).")
            gw, gb = _grads(w, b)
            want = (a, w - a * gw, b - a * gb, _loss(w - a * gw, b - a * gb))
            cgw, cgb = _grads(cw, cb)
            chained = (cw - a * cgw, cb - a * cgb)
            cw, cb = chained
            if all(close(g, x) for g, x in zip(row, want)):
                continue
            start = f"{shown}: row {i + 1} (alpha = {show(a)}) is {show(tuple(row), want)}, expected {show(want, tuple(row))}."
            if i > 0 and close(row[1], chained[0]) and close(row[2], chained[1]):
                raise Fail(f"{start} This candidate started from the result of the previous one. Every candidate must "
                           f"restart from the same initial model ({show(w)}, {show(b)}).")
            if all(close(g, x) or rounded(g, x) for g, x in zip(row, want)):
                raise Fail(f"{start} The row is rounded. Return the full values; only the printed table rounds them.")
            if close(row[1], want[1]) and close(row[2], want[2]) and close(row[3], _loss(w, b)):
                raise Fail(f"{start} loss_new is the loss of the start model. Compute mean_loss(w_new, b_new).")
            raise Fail(f"{start} For each alpha: one_step(w, b, alpha) from the same start, then mean_loss of the new model.")


def check_3(names):
    cases = [((0.59625, 0.575746), "LOWER"), ((0.59625, 2.970754), "WORSE"), ((0.5, 0.5), "SAME"), ((0.6, 0.55), "LOWER")]
    got = {args: call(names, "verdict", *args) for args, _ in cases}
    for args, value in got.items():
        if value not in ("LOWER", "WORSE", "SAME"):
            raise Fail(f"verdict{show(args)} returned {show(value)}. Return exactly 'LOWER', 'WORSE' or 'SAME' (capital letters).")
    if got[(0.59625, 0.575746)] == "WORSE" and got[(0.59625, 2.970754)] == "LOWER":
        raise Fail("verdict(0.5962, 0.5757) returned 'WORSE' and verdict(0.5962, 2.9708) returned 'LOWER': the two are "
                   "swapped. A lower loss is better: new_loss below start_loss gives 'LOWER'.")
    if got[(0.59625, 0.575746)] != "LOWER":
        raise Fail(f"verdict(0.5962, 0.5757) returned {show(got[(0.59625, 0.575746)])}. The new loss is below the start "
                   "loss, so the step lowered the loss: return 'LOWER'.")
    if got[(0.5, 0.5)] != "SAME":
        raise Fail(f"verdict(0.5, 0.5) returned {show(got[(0.5, 0.5)])}. Equal losses give 'SAME'.")
    for args, want in cases:
        if got[args] != want:
            raise Fail(f"verdict{show(args)} returned {show(got[args], want)}, expected {show(want, got[args])}.")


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

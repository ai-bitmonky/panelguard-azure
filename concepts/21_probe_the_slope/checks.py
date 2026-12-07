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
TITLE = "Probe the slope of w"
STEPS = [(1, "forward_difference"), (2, "central_difference"), (3, "probe")]
NEEDS = {3: [(1, "forward_difference"), (2, "central_difference")]}  # step -> earlier steps whose functions it may use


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


def s8(value):
    """A number with up to 8 decimals: these losses differ only in the third decimal or later."""
    if isinstance(value, float):
        text = f"{value:.8f}".rstrip("0")
        return text + "0" if text.endswith(".") else text
    return show(value)


def _loss(w, b, F=(2, 3, 4), Y=(0, 0, 1)):
    total = 0.0
    for f, y in zip(F, Y):
        p = 1 / (1 + math.exp(-(w * f + b)))
        total += -(y * math.log(p) + (1 - y) * math.log(1 - p))
    return total / len(F)


def _J(w):
    return _loss(w, -1.25)


def _square(w):
    return w * w


def check_1(names):
    for J, w, d, label in ((_J, 0.5, 0.01, "J"), (_square, 3.0, 0.1, "J(w) = w * w"), (_J, 0.5, 0.001, "J")):
        got = call(names, "forward_difference", J, w, d)
        want = (J(w + d) - J(w)) / d
        if close(got, want, 1e-7):
            continue
        start = f"forward_difference with {label} at w = {s8(w)}, delta = {s8(d)} returned {s8(got)}, expected {s8(want)}."
        if not is_number(got):
            raise Fail(f"forward_difference returned {s8(got)}. Return one number.")
        if close(got, (J(w + d) - J(w - d)) / (2 * d), 1e-7):
            raise Fail(f"{start} This is the central difference. The forward difference uses w and w + delta.")
        if close(got, J(w + d) - J(w)):
            raise Fail(f"{start} This is the change of J. Divide it by delta.")
        if close(got, -want, 1e-7):
            raise Fail(f"{start} The sign is wrong: J(w + delta) - J(w).")
        if close(got, (round(J(w + d), 2) - round(J(w), 2)) / d):
            raise Fail(f"{start} The losses are rounded. Keep full precision: rounded losses hide the change.")
        raise Fail(f"{start} The forward difference is (J(w + delta) - J(w)) / delta.")


def check_2(names):
    for J, w, d, label in ((_J, 0.5, 0.01, "J"), (_square, 3.0, 0.1, "J(w) = w * w"), (_J, 0.5, 0.001, "J")):
        got = call(names, "central_difference", J, w, d)
        want = (J(w + d) - J(w - d)) / (2 * d)
        if close(got, want, 1e-7):
            continue
        start = f"central_difference with {label} at w = {s8(w)}, delta = {s8(d)} returned {s8(got)}, expected {s8(want)}."
        if not is_number(got):
            raise Fail(f"central_difference returned {s8(got)}. Return one number.")
        if close(got, (J(w + d) - J(w - d)) / d, 1e-7):
            raise Fail(f"{start} You divided by delta. The two points are 2 * delta apart: divide by 2 * delta.")
        if close(got, (J(w + d) - J(w - d)) / 2 * d, 1e-7):
            raise Fail(f"{start} Brackets are missing: '/ 2 * delta' divides by 2 and then multiplies by delta. "
                       "Write / (2 * delta).")
        if close(got, (J(w + d) - J(w)) / d, 1e-7):
            raise Fail(f"{start} This is the forward difference. The central difference uses w - delta and w + delta.")
        raise Fail(f"{start} The central difference is (J(w + delta) - J(w - delta)) / (2 * delta).")


def check_3(names):
    for params, d in (({"w": 0.5, "b": -1.25}, 0.01), ({"w": 0.2, "b": 0.3}, 0.05)):
        before = dict(params)
        got = call(names, "probe", params, d)
        if params != before:
            raise Fail(f"After probe the parameters are {fmt(params)}, but they were {fmt(before)}. The trial values "
                       "of w are probes, not updates: work on a copy, for example {**params, \"w\": w}.")
        if not isinstance(got, dict) or set(got) != {"forward", "central"}:
            raise Fail(f"probe returned {fmt(got)}. Return a dict with exactly the keys 'forward' and 'central'.")

        def J(w, b=before["b"]):
            return _loss(w, b)

        want_f = call(names, "forward_difference", J, before["w"], d)
        want_c = call(names, "central_difference", J, before["w"], d)
        if not (close(got["forward"], want_f, 1e-7) and close(got["central"], want_c, 1e-7)):
            if close(got["forward"], (_loss(before["w"], before["b"] + d) - _loss(before["w"], before["b"])) / d, 1e-7):
                raise Fail(f"probe({fmt(before)}, {s8(d)}) changed b. Probe the weight w; b stays as it is.")
            raise Fail(f"probe({fmt(before)}, {s8(d)}) returned {fmt(got)}, expected forward {s8(want_f)} and central "
                       f"{s8(want_c)}. J(w) must be loss_at of params with only w replaced, b unchanged.")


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

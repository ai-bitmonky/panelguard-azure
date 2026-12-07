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
TITLE = "A new forward pass after the update"
STEPS = [(1, "ws_score"), (2, "ws_probability"), (3, "ws_loss")]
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


def _same(a, b):
    return is_number(a) and abs(a - b) < 1e-9


def check_1(names):
    for w, b, f in ((0.28, -1.37, 2.0), (0.28, -1.37, 3.0), (0.28, -1.37, 4.0), (0.37, -1.39, 3.0), (0.123, 0.4, 3.0), (0.122, -0.004, 3.0)):
        want = _r(_r(w * f) + b)
        got = call(names, "ws_score", w, b, f)
        if _same(got, want):
            continue
        start = f"ws_score({show(w)}, {show(b)}, {show(f)}) returned {show(got, want)}, expected {show(want, got)}."
        if not is_number(got):
            raise Fail(f"ws_score({show(w)}, {show(b)}, {show(f)}) returned {show(got)}. Return one number.")
        if (w, b) != (0.28, -1.37) and (_same(got, _r(_r(0.28 * f) - 1.37)) or _same(got, _r(_r(0.28 * f) + b))):
            raise Fail(f"{start} Your function uses W and B from the top of the file. Use the parameters w and b.")
        if abs(got - (w * f + b)) < 1e-9:
            raise Fail(f"{start} Nothing is rounded. Round the weighted feature, then round the score.")
        if _same(got, _r(w * f + b)):
            raise Fail(f"{start} You rounded only once, at the end. Round the weighted feature w * f first, then "
                       "round the score.")
        if _same(got, _r(_r(w * f) - b)):
            raise Fail(f"{start} The bias was subtracted. Add b (it is already negative here).")
        if _same(got, _r(w * (f + b))):
            raise Fail(f"{start} The bias was added before the multiplication. The weight multiplies only f.")
        raise Fail(f"{start} z = round_half_up(round_half_up(w * f) + b).")


def check_2(names):
    for z in (-0.81, -0.53, -0.25, 0.25, 0.09, -0.26, 0.22, 1.3):
        e = _r(math.exp(-z))
        want = _r(1 / _r(1 + e))
        got = call(names, "ws_probability", z)
        if _same(got, want):
            continue
        start = f"ws_probability({show(z)}) returned {show(got, want)}, expected {show(want, got)}."
        if not is_number(got):
            raise Fail(f"ws_probability({show(z)}) returned {show(got)}. Return one number.")
        if _same(got, _r(1 / _r(1 + _r(math.exp(z))))):
            raise Fail(f"{start} You used exp(z). The sigmoid uses exp(-z): a negative score must give p below 0.5.")
        if _same(got, _r(1 - want)):
            raise Fail(f"{start} This is 1 - p. Check the sign inside exp.")
        if abs(got - 1 / (1 + math.exp(-z))) < 1e-9:
            raise Fail(f"{start} Nothing is rounded. Round exp(-z), then 1 + e, then 1 / d.")
        if _same(got, _r(1 / (1 + math.exp(-z)))):
            raise Fail(f"{start} You rounded only at the end. The worksheet rounds exp(-z) and 1 + e first.")
        raise Fail(f"{start} e = round(exp(-z)); d = round(1 + e); p = round(1 / d).")


def check_3(names):
    for p, y in ((0.31, 0), (0.37, 0), (0.44, 1), (0.52, 1), (0.43, 0)):
        q = p if y == 1 else _r(1 - p)
        want = _r(-math.log(q))
        got = call(names, "ws_loss", p, y)
        if _same(got, want):
            continue
        start = f"ws_loss({show(p)}, {y}) returned {show(got, want)}, expected {show(want, got)}."
        if not is_number(got):
            raise Fail(f"ws_loss({show(p)}, {y}) returned {show(got)}. Return one number.")
        if _same(got, _r(-math.log(p))) and y == 0:
            raise Fail(f"{start} For y = 0 the loss uses q = 1 - p, the probability of 'accepted'.")
        if _same(got, _r(-math.log(1 - p))) and y == 1:
            raise Fail(f"{start} For y = 1 the loss uses q = p, the probability of 'damaged'.")
        if _same(got, _r(math.log(q))):
            raise Fail(f"{start} The sign is missing. The loss is -ln(q), a positive number.")
        if abs(got - (-math.log(q))) < 1e-9:
            raise Fail(f"{start} The loss is not rounded. Return round_half_up(-ln(q)).")
        raise Fail(f"{start} q = p if y == 1 else round(1 - p); loss = round(-ln(q)).")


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

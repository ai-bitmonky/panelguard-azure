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
TITLE = "Send g_z to w and b, then average"
STEPS = [(1, "panel_gradients"), (2, "average_gradients"), (3, "batch_gradients")]
NEEDS = {3: [(1, 'panel_gradients'), (2, 'average_gradients')]}  # step -> earlier steps whose functions it may use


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
def _pair(got):
    return isinstance(got, (tuple, list)) and len(got) == 2 and all(is_number(v) for v in got)


def check_1(names):
    for p, y, f in ((0.44, 0, 2.0), (0.56, 0, 3.0), (0.68, 1, 4.0), (0.2, 1, 5.0), (0.437823, 0, 2.0), (0.679179, 1, 4.0)):
        g = p - y
        want = (g * f, g)
        got = call(names, "panel_gradients", p, y, f)
        shown = f"panel_gradients({show(p)}, {y}, {show(f)})"
        if not _pair(got):
            raise Fail(f"{shown} returned {show(got)}. Return a tuple of two numbers: (g_w, g_b).")
        if close(got[0], want[0]) and close(got[1], want[1]):
            continue
        start = f"{shown} returned {show(tuple(got), want)}, expected {show(want, tuple(got))}."
        if close(got[0], want[1]) and close(got[1], want[0]):
            raise Fail(f"{start} The two values are swapped. The order is (g_w, g_b).")
        if close(got[0], want[0]) and close(got[1], g * f):
            raise Fail(f"{start} g_b has the factor f. The bias branch has no f: dz/db = 1, so g_b = g_z.")
        if close(got[0], g) and close(got[1], g):
            raise Fail(f"{start} g_w has no factor f. The weight branch multiplies by f, because dz/dw = f.")
        if close(got[0], -want[0]) and close(got[1], -want[1]):
            raise Fail(f"{start} The signs are reversed. g_z = p - y, not y - p.")
        if (close(got[0], want[0]) or rounded(got[0], want[0])) and (close(got[1], want[1]) or rounded(got[1], want[1])):
            raise Fail(f"{start} The result is rounded. Return the full values: Step 3 uses p at full precision.")
        raise Fail(f"{start} g_z = p - y; g_w = g_z * f; g_b = g_z.")


def check_2(names):
    for rows in ([(0.88, 0.44), (1.68, 0.56), (-1.28, -0.32)], [(1.0, 2.0), (3.0, 4.0)], [(0.5, -0.5)]):
        n = len(rows)
        want = (sum(r[0] for r in rows) / n, sum(r[1] for r in rows) / n)
        got = call(names, "average_gradients", list(rows))
        shown = f"average_gradients({rows})"
        if not _pair(got):
            raise Fail(f"{shown} returned {show(got)}. Return a tuple of two numbers: (G_w, G_b).")
        if close(got[0], want[0]) and close(got[1], want[1]):
            continue
        start = f"{shown} returned {show(tuple(got), want)}, expected {show(want, tuple(got))}."
        if close(got[0], want[0] * n) and close(got[1], want[1] * n):
            raise Fail(f"{start} These are the sums. Divide each sum by the number of panels.")
        if n != 3 and close(got[0], want[0] * n / 3):
            raise Fail(f"{start} You divided by 3. Divide by the number of tuples in the list: this batch has {n}.")
        if close(got[0], want[1]) and close(got[1], want[0]):
            raise Fail(f"{start} The two means are swapped. The order is (G_w, G_b).")
        if close(got[0], sum(abs(r[0]) for r in rows) / n):
            raise Fail(f"{start} You averaged the sizes. Keep the signs: a negative contribution pulls the other way.")
        if (close(got[0], want[0]) or rounded(got[0], want[0])) and (close(got[1], want[1]) or rounded(got[1], want[1])):
            raise Fail(f"{start} The result is rounded. Return the full means.")
        raise Fail(f"{start} G_w is the mean of the first values, G_b the mean of the second values.")


def _ref(panels, w, b, digits=None):
    gw = gb = 0.0
    for pnl in panels:
        f = sum(pnl["readings"]) / len(pnl["readings"])
        p = 1 / (1 + math.exp(-(w * f + b)))
        p = p if digits is None else round(p, digits)
        gw += (p - pnl["label"]) * f
        gb += p - pnl["label"]
    return gw / len(panels), gb / len(panels)


def _own(names, panels, w, b):
    try:
        parts = []
        for pnl in panels:
            f = sum(pnl["readings"]) / len(pnl["readings"])
            parts.append(names["panel_gradients"](1 / (1 + math.exp(-(w * f + b))), pnl["label"], f))
        own = names["average_gradients"](parts)
        return own if _pair(own) else None
    except Exception:
        return None


def check_3(names):
    panels = [{"id": "P101", "readings": (1, 3), "label": 0}, {"id": "P102", "readings": (2, 4), "label": 0},
              {"id": "P103", "readings": (3, 5), "label": 1}]
    for ps, w, b in ((panels, 0.5, -1.25), (panels, 0.28, -1.37), (panels[:2], -0.3, 0.4)):
        want = _ref(ps, w, b)
        got = call(names, "batch_gradients", [dict(p) for p in ps], w, b)
        shown = f"batch_gradients({len(ps)} panels, {show(w)}, {show(b)})"
        if not _pair(got):
            raise Fail(f"{shown} returned {show(got)}. Return a tuple of two numbers: (G_w, G_b).")
        if close(got[0], want[0], 1e-7) and close(got[1], want[1], 1e-7):
            continue
        own = _own(names, ps, w, b)  # with your Steps 1 and 2: a wrong earlier step is reported there
        if own is not None and close(got[0], own[0], 1e-7) and close(got[1], own[1], 1e-7):
            continue
        start = f"{shown} returned {show(tuple(got), want)}, expected {show(want, tuple(got))}."
        if (w, b) != (0.5, -1.25) and close(got[0], _ref(ps, 0.5, -1.25)[0], 1e-7):
            raise Fail(f"{start} Your function uses W and B from the top of the file. Use the parameters w and b.")
        if close(got[0], _ref(ps, w, b, 2)[0], 1e-7) or rounded(got[0], want[0]):
            raise Fail(f"{start} The result is rounded. Use p at full precision and do not round.")
        if close(got[0], want[0] * len(ps), 1e-7):
            raise Fail(f"{start} These are the sums. Average the contributions with average_gradients from Step 2.")
        raise Fail(f"{start} For each panel compute f and p = probability(w * f + b) with the same w and b, take "
                   "panel_gradients(p, label, f), and average the list once at the end.")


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

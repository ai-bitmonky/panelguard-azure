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
TITLE = "The training loop: State 0, 1, 2"
STEPS = [(1, "mean_loss"), (2, "gradients"), (3, "train")]
NEEDS = {3: [(1, 'mean_loss'), (2, 'gradients')]}  # step -> earlier steps whose functions it may use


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


def _mean(values):
    return _r(_r(sum(values)) / len(values))


def _loss(w, b):
    return _mean([_panel(p, w, b)[2] for p in PANELS_REF])


def _grads(w, b):
    rows = []
    for pnl in PANELS_REF:
        f, p, _ = _panel(pnl, w, b)
        g = _r(p - pnl["label"])
        rows.append((_r(g * f), g))
    return _mean([r[0] for r in rows]), _mean([r[1] for r in rows])


def _step(old, g, eta):
    return _r(old - _r(eta * g))


def _same(a, b):
    return is_number(a) and abs(a - b) < 1e-9


def check_1(names):
    for w, b in ((0.5, -1.25), (0.28, -1.37), (0.37, -1.39), (0.46, -1.27)):
        want = _loss(w, b)
        got = call(names, "mean_loss", w, b)
        if _same(got, want):
            continue
        start = f"mean_loss({show(w)}, {show(b)}) returned {show(got, want)}, expected {show(want, got)}."
        if not is_number(got):
            raise Fail(f"mean_loss({show(w)}, {show(b)}) returned {show(got)}. Return one number.")
        if (w, b) != (0.5, -1.25) and _same(got, _loss(0.5, -1.25)):
            raise Fail(f"{start} Your function uses W0 and B0. Use the parameters w and b.")
        losses = [_panel(p, w, b)[2] for p in PANELS_REF]
        if _same(got, _r(sum(losses))):
            raise Fail(f"{start} This is the sum of the losses. Use ws_mean to divide by the number of panels.")
        if _same(got, _mean([_panel(p, w, b)[1] for p in PANELS_REF])):
            raise Fail(f"{start} This is the mean of the probabilities. ws_panel returns (f, p, loss): take the loss.")
        raise Fail(f"{start} Average the third value of ws_panel(panel, w, b) over all panels with ws_mean.")


def check_2(names):
    for w, b in ((0.5, -1.25), (0.28, -1.37), (0.37, -1.39)):
        want = _grads(w, b)
        got = call(names, "gradients", w, b)
        shown = f"gradients({show(w)}, {show(b)})"
        if not (isinstance(got, (tuple, list)) and len(got) == 2 and all(is_number(v) for v in got)):
            raise Fail(f"{shown} returned {show(got)}. Return a tuple of two numbers: (G_w, G_b).")
        if _same(got[0], want[0]) and _same(got[1], want[1]):
            continue
        start = f"{shown} returned {show(tuple(got), want)}, expected {show(want, tuple(got))}."
        if (w, b) != (0.5, -1.25) and _same(got[0], _grads(0.5, -1.25)[0]):
            raise Fail(f"{start} These are the gradients of State 0. Compute fresh p at the state (w, b) that you get.")
        if _same(got[0], want[1]) and _same(got[1], want[0]):
            raise Fail(f"{start} The two values are swapped. The order is (G_w, G_b).")
        raise Fail(f"{start} For every panel take (f, p) from ws_panel at (w, b), then ws_contributions; average each column with ws_mean.")


def check_3(names):
    for w, b, eta, n in ((0.5, -1.25, 0.5, 2), (0.5, -1.25, 0.1, 1), (0.28, -1.37, 0.5, 3)):
        want = [(w, b, _loss(w, b))]
        cw, cb = w, b
        for _ in range(n):
            gw, gb = _grads(cw, cb)
            cw, cb = _step(cw, gw, eta), _step(cb, gb, eta)
            want.append((cw, cb, _loss(cw, cb)))
        got = call(names, "train", w, b, eta, n)
        shown = f"train({show(w)}, {show(b)}, {show(eta)}, {n})"
        if not isinstance(got, (list, tuple)) or not all(isinstance(s, (list, tuple)) and len(s) == 3 for s in got):
            raise Fail(f"{shown} returned {show(got) if not isinstance(got, list) else got!r}. Return a list of tuples (w, b, mean_loss).")
        if len(got) == n:
            raise Fail(f"{shown} returned {len(got)} states. The list starts with the start state, so it has n_updates + 1 = {n + 1} entries.")
        if len(got) != n + 1:
            raise Fail(f"{shown} returned {len(got)} states, expected {n + 1}: the start state and one state per update.")
        for i, (g, x) in enumerate(zip(got, want)):
            if all(_same(a, c) for a, c in zip(g, x)):
                continue
            start = f"{shown}: state {i} is {show(tuple(g), x)}, expected {show(x, tuple(g))}."
            if i > 0:
                pw, pb = want[i - 1][0], want[i - 1][1]
                gw, _ = _grads(pw, pb)
                nw = _step(pw, gw, eta)
                if _same(g[0], nw) and _same(g[1], _step(pb, _grads(nw, pb)[1], eta)):
                    raise Fail(f"{start} b was updated with a gradient computed after w had changed. Compute G_w and G_b "
                               "together at the current state, then change w and b.")
                g0w, g0b = _grads(w, b)
                if _same(g[0], _step(pw, g0w, eta)) and _same(g[1], _step(pb, g0b, eta)):
                    raise Fail(f"{start} This step used the gradients of the start state again. Compute fresh gradients "
                               "at the current state inside the loop.")
            if _same(g[0], x[0]) and _same(g[1], x[1]) and not _same(g[2], x[2]):
                raise Fail(f"{start} w and b are right, but the mean loss is not the loss of this state. Call mean_loss(w, b) after the update.")
            raise Fail(f"{start} Each update: g_w, g_b = gradients(w, b); w = ws_step(w, g_w, eta); b = ws_step(b, g_b, eta).")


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

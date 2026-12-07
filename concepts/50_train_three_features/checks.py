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
TITLE = "Train with three features"
STEPS = [(1, 'score'), (2, 'mean_gradients'), (3, 'train')]
NEEDS = {2: [(1, "score")], 3: [(2, "mean_gradients")]}  # step -> earlier steps whose functions it may use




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
def _sig(z):
    return 1 / (1 + math.exp(-z))


def _ref_score(x, weights, bias):
    return sum(w * v for w, v in zip(weights, x)) + bias


def _ref_grads(X, Y, weights, bias):
    n = len(X)
    G = [0.0] * len(weights)
    G_b = 0.0
    for x, y in zip(X, Y):
        g = _sig(_ref_score(x, weights, bias)) - y
        for j, v in enumerate(x):
            G[j] += g * v / n
        G_b += g / n
    return G, G_b


def _ref_train(X, Y, rate, updates):
    w, b = [0.0] * len(X[0]), 0.0
    for _ in range(updates):
        G, G_b = _ref_grads(X, Y, w, b)
        w = [a - rate * g for a, g in zip(w, G)]
        b -= rate * G_b
    return w, b


def _use_reference(names, func_name, **refs):
    """Give the student's function correct versions of the earlier steps, so this check tests one step only."""
    func = names.get(func_name)
    if callable(func) and hasattr(func, "__globals__"):
        func.__globals__.update(refs)


def _rows():
    recs = [(1, 3), (2, 4), (3, 5), (2, 2), (3, 3), (4, 4), (1, 5), (0, 6), (4, 2), (5, 1), (2, 1), (5, 5)]
    X = [((a + b) / 2, abs(a - b), a - b) for a, b in recs]
    Y = [0, 0, 1, 0, 0, 0, 1, 1, 1, 1, 0, 1]
    return X, Y


def _vec(values):
    return "[" + ", ".join(show(float(v)) for v in values) + "]"


def check_1(names):
    cases = [(((3.0, 2, -2), [1.724, 1.929, 0.802], -7.805), None), (((2.0,), [0.5], -1.25), None),
             (((1.0, 2.0, 3.0, 4.0), [1.0, 1.0, 1.0, 1.0], 0.5), None), (((3.0, 2, -2), [0.0, 0.0, 0.0], 0.0), None)]
    for (x, weights, bias), _ in cases:
        want = _ref_score(x, weights, bias)
        got = call(names, "score", tuple(x), list(weights), bias)
        if close(got, want):
            continue
        start = f"score({show(tuple(x))}, {_vec(weights)}, {show(bias)}) returned {show(got, want)}, expected {show(want, got)}."
        if not is_number(got):
            raise Fail(f"score(...) returned {show(got)}. Return one number: the score z.")
        if close(got, want - bias):
            raise Fail(f"{start} The bias is missing. Add it once, after the weighted sum.")
        if close(got, want + bias * (len(x) - 1)):
            raise Fail(f"{start} The bias is added once per feature. Add it only once.")
        if len(x) != 3 and close(got, _ref_score(x[:3], weights[:3], bias)):
            raise Fail(f"{start} Use all features in x, not only three: the length can change.")
        if close(got, sum(weights) * sum(x) + bias):
            raise Fail(f"{start} Each weight multiplies only its own feature: weights[j] * x[j].")
        raise Fail(f"{start} z = weights[0] * x[0] + weights[1] * x[1] + ... + bias.")


def check_2(names):
    _use_reference(names, "mean_gradients", score=_ref_score)
    X, Y = _rows()
    for weights, bias, XX, YY in [([0.0, 0.0, 0.0], 0.0, X, Y), ([1.724, 1.929, 0.802], -7.805, X, Y),
                                  ([0.5], -1.25, [(2.0,), (3.0,), (4.0,)], [0, 0, 1])]:
        G_want, Gb_want = _ref_grads(XX, YY, weights, bias)
        got = call(names, "mean_gradients", list(XX), list(YY), list(weights), bias)
        ok = (isinstance(got, (tuple, list)) and len(got) == 2 and isinstance(got[0], (list, tuple))
              and len(got[0]) == len(G_want) and all(close(a, b, 1e-6) for a, b in zip(got[0], G_want))
              and close(got[1], Gb_want, 1e-6))
        if ok:
            continue
        where = f"mean_gradients with weights {_vec(weights)}, bias {show(bias)} ({len(XX)} records)"
        if not (isinstance(got, (tuple, list)) and len(got) == 2 and isinstance(got[0], (list, tuple))):
            raise Fail(f"{where} returned {show(got)}. Return a pair: (list G with one value per weight, G_b).")
        G, G_b = list(got[0]), got[1]
        start = f"{where} returned G = {_vec(G)}, G_b = {show(G_b)}; expected G = {_vec(G_want)}, G_b = {show(Gb_want)}."
        n = len(XX)
        if len(G) == len(G_want) and all(close(a, b * n, 1e-6) for a, b in zip(G, G_want)):
            raise Fail(f"{start} These are sums. Divide by the number of records: each mean gradient is an average.")
        if len(G) == len(G_want) and all(close(a, -b, 1e-6) for a, b in zip(G, G_want)):
            raise Fail(f"{start} The sign is reversed. The score gradient is g = p - y, not y - p.")
        if len(G) == len(G_want) and all(close(a, Gb_want, 1e-6) for a in G):
            raise Fail(f"{start} Every weight got the bias gradient. The weight path multiplies g by its own "
                       "feature x[j].")
        if len(G) == len(G_want) and all(close(a, b, 1e-6) for a, b in zip(G, G_want)):
            raise Fail(f"{start} G is right, but G_b is not. The bias path passes g unchanged: G_b = mean of g.")
        raise Fail(f"{start} For each record: g = p - y with p = probability(score(x, weights, bias)). "
                   "Then G[j] = mean of g * x[j], and G_b = mean of g.")


def check_3(names):
    _use_reference(names, "train", score=_ref_score, mean_gradients=_ref_grads)
    X, Y = _rows()
    for XX, YY, rate, updates in [(X, Y, 0.05, 1), (X, Y, 0.05, 200), ([(2.0,), (3.0,), (4.0,)], [0, 0, 1], 0.5, 3)]:
        w_want, b_want = _ref_train(XX, YY, rate, updates)
        got = call(names, "train", list(XX), list(YY), rate, updates)
        ok = (isinstance(got, (tuple, list)) and len(got) == 2 and isinstance(got[0], (list, tuple))
              and len(got[0]) == len(w_want) and all(close(a, b, 1e-6) for a, b in zip(got[0], w_want))
              and close(got[1], b_want, 1e-6))
        if ok:
            continue
        where = f"train(..., learning_rate={show(rate)}, updates={updates})"
        if not (isinstance(got, (tuple, list)) and len(got) == 2 and isinstance(got[0], (list, tuple))):
            raise Fail(f"{where} returned {show(got)}. Return a pair: (list of weights, bias).")
        w, b = list(got[0]), got[1]
        start = f"{where} returned {_vec(w)}, bias {show(b)}; expected {_vec(w_want)}, bias {show(b_want)}."
        w_up, b_up = _ref_train(XX, YY, -rate, updates)
        if all(close(a, c, 1e-6) for a, c in zip(w, w_up)):
            raise Fail(f"{start} The step goes up the slope. Subtract: new = old - learning_rate x gradient.")
        w_less, b_less = _ref_train(XX, YY, rate, updates - 1) if updates > 1 else ([0.0] * len(w_want), 0.0)
        if all(close(a, c, 1e-6) for a, c in zip(w, w_less)) and close(b, b_less, 1e-6):
            raise Fail(f"{start} One update is missing. Do exactly `updates` updates.")
        if rate != 0.05 and all(close(a, c, 1e-6) for a, c in zip(w, _ref_train(XX, YY, 0.05, updates)[0])):
            raise Fail(f"{start} Your loop uses LEARNING_RATE. Use the parameter learning_rate.")
        if updates != 4000 and len(XX) == 12 and all(close(a, c, 1e-6)
                                                     for a, c in zip(w, _ref_train(XX, YY, rate, 4000)[0])):
            raise Fail(f"{start} Your loop runs UPDATES = 4000 times. Use the parameter updates.")
        if close(b, 0.0) and any(abs(a) > 1e-9 for a in w):
            raise Fail(f"{start} The bias never changes. Update it too: bias = bias - learning_rate x G_b.")
        raise Fail(f"{start} Start at zero. In each update: G, G_b = mean_gradients(X, Y, weights, bias); then "
                   "weights[j] = weights[j] - learning_rate * G[j] and bias = bias - learning_rate * G_b.")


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

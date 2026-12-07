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
TITLE = "Epochs, batches and updates"
STEPS = [(1, "make_batches"), (2, "updates_per_epoch"), (3, "training_log")]
NEEDS = {3: [(1, 'make_batches')]}  # step -> earlier steps whose functions it may use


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
def _batches(order, size):
    return [order[i:i + size] for i in range(0, len(order), size)]


def _norm(batches):
    try:
        return [list(b) for b in batches]
    except TypeError:
        return None


def check_1(names):
    cases = [(list("ABCDEF"), 2), (["P101", "P102", "P103"], 3), (list("DAFBCE"), 2), (list("ABCDEFG"), 2),
             (list("ABCDE"), 4), (["X"], 3)]
    for order, size in cases:
        want = _batches(order, size)
        got = call(names, "make_batches", list(order), size)
        shown = f"make_batches({order}, {size})"
        g = _norm(got) if isinstance(got, (list, tuple)) else None
        if g == want:
            continue
        if g is None or not all(isinstance(b, list) for b in g):
            raise Fail(f"{shown} returned {got!r}. Return a list of batches; each batch is a list of record names.")
        start = f"{shown} returned {g}, expected {want}."
        if g == want[:-1] and len(want[-1]) < size:
            raise Fail(f"{start} The shorter last batch is missing. Keep the records that are left as a last batch.")
        if len(g) == size and len(want) != size:
            raise Fail(f"{start} You made {size} batches. Make batches of {size} records each.")
        if sorted(sum(g, [])) == sorted(order) and sum(g, []) != order:
            raise Fail(f"{start} The order changed. Keep the records in the given order.")
        raise Fail(f"{start} Take batch_size records at a time, in order; the last batch can be shorter.")


def check_2(names):
    for n, size in ((3, 3), (6, 2), (7, 2), (5, 4), (1, 3)):
        want = math.ceil(n / size)
        got = call(names, "updates_per_epoch", n, size)
        if is_number(got) and got == want:
            continue
        start = f"updates_per_epoch({n}, {size}) returned {show(got)}, expected {want}."
        if not is_number(got):
            raise Fail(f"updates_per_epoch({n}, {size}) returned {show(got)}. Return a whole number.")
        if got == n // size:
            raise Fail(f"{start} The shorter last batch is not counted. It still gives one update: round up, not down.")
        if close(got, n / size):
            raise Fail(f"{start} This is not a whole number. A partial batch counts as one batch: round up.")
        if got == n:
            raise Fail(f"{start} This is the number of records. One update follows each batch, not each record.")
        raise Fail(f"{start} Count the batches: N / B, rounded up.")


def _log(orders, size):
    out, u = [], 0
    for e, order in enumerate(orders, start=1):
        for b in _batches(order, size):
            u += 1
            out.append((e, u, b))
    return out


def check_3(names):
    cases = [([list("ABCDEF"), list("DAFBCE")], 2), ([["P101", "P102", "P103"]] * 2, 3), ([list("ABCDE"), list("EDCBA")], 2)]
    for orders, size in cases:
        want = _log(orders, size)
        got = call(names, "training_log", [list(o) for o in orders], size)
        shown = f"training_log({len(orders)} epochs of {len(orders[0])} records, {size})"
        if not isinstance(got, (list, tuple)) or not all(isinstance(t, (list, tuple)) and len(t) == 3 for t in got):
            raise Fail(f"{shown} returned {got!r}. Return a list of (epoch, update, batch) tuples.")
        g = [(t[0], t[1], list(t[2]) if isinstance(t[2], (list, tuple)) else t[2]) for t in got]
        if g == want:
            continue
        if len(g) != len(want):
            raise Fail(f"{shown} returned {len(g)} entries, expected {len(want)}: one entry per batch in every epoch.")
        for x, y in zip(g, want):
            if x == y:
                continue
            start = f"{shown}: entry {x} expected {y}."
            if x[0] == y[0] and x[2] == y[2] and x[0] > 1 and x[1] == y[1] - (len(want) // len(orders)) * (y[0] - 1):
                raise Fail(f"{start} The update number restarts in every epoch. Keep counting across epochs: epoch 2 "
                           "continues with update 4 in the six-record example.")
            if x[0] == y[0] - 1 and x[1] == y[1]:
                raise Fail(f"{start} The epochs are counted from 0. Count them from 1.")
            if x[0] == y[0] and x[1] == y[1] and sorted(x[2]) == sorted(y[2]):
                raise Fail(f"{start} The batch has the right records in another order. Keep the order of the epoch.")
            if x[1] == y[1] and x[2] != y[2] and y[0] > 1:
                raise Fail(f"{start} Epoch {y[0]} must use its own order (the shuffled one), not the order of epoch 1.")
            raise Fail(f"{start} For each epoch from 1, for each batch of make_batches(order, batch_size): add 1 to the "
                       "update counter and append (epoch, update, batch).")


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

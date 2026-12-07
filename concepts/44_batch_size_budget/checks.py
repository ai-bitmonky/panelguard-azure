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
TITLE = "Batch size and the training budget"
STEPS = [(1, 'updates_for_epochs'), (2, 'presentations'), (3, 'epochs_done')]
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
    cases = [((24, 3, 2), 16), ((24, 6, 2), 8), ((24, 12, 2), 4), ((5, 2, 3), 9), ((24, 6, 1), 4), ((24, 5, 2), 10)]
    for (n, batch, epochs), want in cases:
        got = call(names, "updates_for_epochs", n, batch, epochs)
        if is_number(got) and got == want and isinstance(got, int):
            continue
        start = f"updates_for_epochs({n}, {batch}, {epochs}) returned {show(got)}, expected {want}."
        if not is_number(got):
            raise Fail(f"updates_for_epochs({n}, {batch}, {epochs}) returned {show(got)}. Return one whole number.")
        if got == want:
            raise Fail(f"{start} Return an int, not a float.")
        if got == epochs * n // batch or got == epochs * n / batch:
            raise Fail(f"{start} The last, smaller batch of each epoch is lost. Count the updates of one epoch "
                       "(updates_per_epoch rounds up), then multiply by the number of epochs.")
        if got == updates_per_epoch_ref(n, batch):
            raise Fail(f"{start} This is one epoch. Multiply by the number of epochs.")
        raise Fail(f"{start} Updates = epochs x updates_per_epoch(n, batch).")


def updates_per_epoch_ref(n, batch):
    return (n + batch - 1) // batch


def check_2(names):
    cases = [((24, 3, 8), 24), ((24, 6, 8), 48), ((24, 12, 8), 96), ((24, 6, 2), 12), ((5, 2, 4), 7),
             ((5, 2, 3), 5), ((5, 2, 6), 10), ((24, 6, 0), 0), ((5, 2, 1), 2), ((5, 2, 2), 4), ((5, 2, 5), 9)]
    for (n, batch, updates), want in cases:
        got = call(names, "presentations", n, batch, updates)
        if is_number(got) and got == want:
            continue
        start = f"presentations({n}, {batch}, {updates}) returned {show(got)}, expected {want}."
        if not is_number(got):
            raise Fail(f"presentations({n}, {batch}, {updates}) returned {show(got)}. Return one whole number.")
        if got == updates * batch:
            raise Fail(f"{start} updates x batch counts every batch as full. The last batch of each epoch has "
                       "fewer records. Add the actual batch sizes.")
        if got == min(updates * batch, n):
            raise Fail(f"{start} The count stops at n. After one epoch, the next epoch uses the same records "
                       "again: each use is one more presentation.")
        if got == updates:
            raise Fail(f"{start} This counts updates. Count the records used in each update.")
        sizes = [min(batch, n - s) for s in range(0, n, batch)]
        if got == sum(sizes[k % len(sizes)] for k in range(1, updates + 1)):
            raise Fail(f"{start} The batches start at the wrong place. The first update uses the first batch of "
                       "the list (position 0).")
        raise Fail(f"{start} Go through the batches of one epoch in order, again and again, and add the size "
                   f"of each batch for the first {updates} updates.")


def check_3(names):
    cases = [((24, 24), 1.0), ((24, 48), 2.0), ((24, 96), 4.0), ((5, 7), 1.4), ((24, 12), 0.5), ((24, 0), 0.0),
             ((24, 20), 20 / 24), ((7, 3), 3 / 7)]
    for (n, shown), want in cases:
        got = call(names, "epochs_done", n, shown)
        if close(got, want):
            continue
        start = f"epochs_done({n}, {shown}) returned {show(got, want)}, expected {show(want, got)}."
        if not is_number(got):
            raise Fail(f"epochs_done({n}, {shown}) returned {show(got)}. Return one number.")
        if shown and close(got, n / shown):
            raise Fail(f"{start} The division is upside down. One epoch is n presentations: divide the "
                       "presentations by n.")
        if close(got, shown // n):
            raise Fail(f"{start} The part of an unfinished epoch is lost. Use normal division `/`.")
        if any(close(got, round(shown / n, k)) for k in range(4)):
            raise Fail(f"{start} The result is rounded. Return shown / n without rounding; only the printed "
                       "table rounds.")
        raise Fail(f"{start} Epochs = presentations / n.")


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

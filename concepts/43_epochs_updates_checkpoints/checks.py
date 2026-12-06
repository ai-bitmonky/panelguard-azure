"""Automatic checks for the steps of this card.

    python checks.py              check starter.py (your file)
    python checks.py buggy.py     check another file
    python checks.py --json       print the result as JSON (the browser page uses this)

Do not change this file. When a check fails, its message says what is wrong. It does not show the code.
"""
import json
import math
import numbers
import sys
import textwrap
from pathlib import Path

HERE = Path(__file__).resolve().parent
TITLE = "Epochs, updates and checkpoints"
STEPS = [(1, 'batch_sizes'), (2, 'updates_per_epoch'), (3, 'position')]
NEEDS = {}  # step -> earlier steps whose functions it may use




# ---- Check helpers (the same in every card) -----------------------------------------------------
class Fail(Exception):
    """A step check found a problem. The text says what is wrong."""


def load(path):
    """Run the file without starting main() and return its names (functions and given values)."""
    source = Path(path).read_text(encoding="utf-8")
    names = {"__name__": "checked_file", "__file__": str(path)}
    exec(compile(source, str(path), "exec"), names)
    return names


def show(value):
    """Short text for a value in a message: floats with at most 4 decimals."""
    if isinstance(value, float):
        text = f"{value:.4f}".rstrip("0")
        return text + "0" if text.endswith(".") else text
    if isinstance(value, tuple):
        return "(" + ", ".join(show(v) for v in value) + ("," if len(value) == 1 else "") + ")"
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
    except Exception as error:  # the student's code crashed: report it, do not crash the checks
        shown = ", ".join(show(a) for a in args)
        raise Fail(f"{func_name}({shown}) stopped with {type(error).__name__}: {error}") from None


def is_number(value):
    return isinstance(value, numbers.Real) and not isinstance(value, bool)


def close(got, want, tol=1e-9):
    return is_number(got) and math.isclose(got, want, rel_tol=tol, abs_tol=tol)




# ---- Step checks ---------------------------------------------------------------------------------
def check_1(names):
    cases = [((24, 6), [6, 6, 6, 6]), ((5, 2), [2, 2, 1]), ((24, 5), [5, 5, 5, 5, 4]), ((3, 3), [3]), ((2, 4), [2])]
    for (n, batch), want in cases:
        got = call(names, "batch_sizes", n, batch)
        if isinstance(got, tuple):
            got = list(got)
        if got == want:
            continue
        start = f"batch_sizes({n}, {batch}) returned {show(got)}, expected {want}."
        if not isinstance(got, list):
            raise Fail(f"batch_sizes({n}, {batch}) returned {show(got)}. Return a list with one size per batch.")
        if got == want[:-1] and want[-1] < batch:
            raise Fail(f"{start} The last, smaller batch is missing. Keep it: every record is used once in an epoch.")
        if got and got[-1] == batch and len(got) == len(want):
            raise Fail(f"{start} The last batch has fewer records than B. Its size is the number of records left.")
        if sum(x for x in got if isinstance(x, int)) != n:
            raise Fail(f"{start} The batch sizes must add up to n = {n}: every record is used once.")
        raise Fail(f"{start} Full batches of size {batch} first, then one smaller batch for the records that are left.")


def check_2(names):
    cases = [((24, 6), 4), ((5, 2), 3), ((24, 5), 5), ((24, 3), 8), ((1, 4), 1), ((12, 12), 1), ((25, 6), 5)]
    for (n, batch), want in cases:
        got = call(names, "updates_per_epoch", n, batch)
        if is_number(got) and got == want and isinstance(got, int):
            continue
        start = f"updates_per_epoch({n}, {batch}) returned {show(got)}, expected {want}."
        if not is_number(got):
            raise Fail(f"updates_per_epoch({n}, {batch}) returned {show(got)}. Return one whole number.")
        if got != int(got):
            raise Fail(f"{start} An update count is a whole number. Round n / batch up to the next whole number.")
        if got == want and not isinstance(got, int):
            raise Fail(f"updates_per_epoch({n}, {batch}) returned {show(got)}, a float. Return an int.")
        if got == n // batch:
            raise Fail(f"{start} The result is rounded down, so the last, smaller batch is lost. "
                       "That batch also gives one update: round up.")
        if got == n // batch + 1:
            raise Fail(f"{start} One update too many: {n} records fill exactly {n // batch} batches of {batch}. "
                       "Round up only when records are left over.")
        raise Fail(f"{start} The number of updates is n / batch, rounded up to the next whole number.")


def check_3(names):
    cases = [((10, 4), (2, 2)), ((8, 4), (2, 0)), ((3, 4), (0, 3)), ((12, 4), (3, 0)), ((7, 3), (2, 1)),
             ((0, 4), (0, 0))]
    for (update, per_epoch), want in cases:
        got = call(names, "position", update, per_epoch)
        if isinstance(got, list):
            got = tuple(got)
        if got == want and all(isinstance(x, int) for x in got):
            continue
        start = f"position({update}, {per_epoch}) returned {show(got)}, expected {want}."
        if not isinstance(got, tuple) or len(got) != 2:
            raise Fail(f"position({update}, {per_epoch}) returned {show(got)}. "
                       "Return two whole numbers: (complete epochs, batches done in the next epoch).")
        if got == want:
            raise Fail(f"{start} Return whole numbers (int), not floats.")
        if got == ((update - 1) // per_epoch, (update - 1) % per_epoch) or got == (want[0], want[1] - 1):
            raise Fail(f"{start} Count the updates that are done. After update {update}, "
                       f"{update} updates are complete: do not subtract 1.")
        if got[0] == want[0] + 1 and got[1] == want[1]:
            raise Fail(f"{start} The first number is the count of COMPLETE epochs, "
                       "not the number of the epoch that is running.")
        if got[0] == update / per_epoch:
            raise Fail(f"{start} Use whole-number division for the complete epochs, and the remainder for the "
                       "batches of the next epoch.")
        raise Fail(f"{start} Complete epochs = updates divided by updates per epoch (whole number). "
                   "Batches done in the next epoch = the remainder.")


# ---- Runner (the same in every card) -------------------------------------------------------------
def run_checks(path):
    """Return one result per step: {"step", "name", "status": "pass" | "fail" | "todo", "message"}."""
    path = Path(path)
    try:
        names = load(path)
    except SyntaxError as error:
        message = f"{path.name} does not run: SyntaxError on line {error.lineno}: {error.msg}."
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
            status, message = "fail", str(problem)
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

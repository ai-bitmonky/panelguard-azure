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
TITLE = "Forward pass over a batch"
STEPS = [(1, "forward"), (2, "batch_rows"), (3, "mean_loss")]
NEEDS = {2: [(1, "forward")]}  # step -> earlier steps whose functions it may use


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


def _expected(record, w, b):
    z = w * record["f"] + b
    p = 1 / (1 + math.exp(-z))
    q = p if record["y"] == 1 else 1 - p
    return {"panel": record["panel"], "z": z, "p": p, "q": q, "loss": -math.log(q)}


def check_1(names):
    cases = [({"panel": "P101", "f": 2.0, "y": 0}, 0.5, -1.25), ({"panel": "P103", "f": 4.0, "y": 1}, 0.5, -1.25),
             ({"panel": "P900", "f": 1.0, "y": 1}, 2.0, 0.5)]
    for record, w, b in cases:
        before = dict(record)
        got = call(names, "forward", record, w, b)
        want = _expected(before, w, b)
        shown = f"forward({fmt(before)}, {show(w)}, {show(b)}) returned {fmt(got)}."
        if record != before:
            raise Fail(f"forward changed the record. The record is fixed: do not change it.")
        if not isinstance(got, dict) or set(got) != set(want):
            raise Fail(f"{shown} Return a dict with exactly the keys 'panel', 'z', 'p', 'q' and 'loss'.")
        if got["panel"] != want["panel"]:
            raise Fail(f"{shown} 'panel' must be the panel id of the record.")
        for key in ("z", "p", "q", "loss"):
            if not close(got[key], want[key], 1e-7):
                if key == "q" and close(got["q"], want["p"]) and record["y"] == 0:
                    raise Fail(f"{shown} 'q' is p. For an accepted panel (y = 0) q = 1 - p: use q_for_label(p, y).")
                if key == "loss" and close(got["loss"], -math.log(want["p"])):
                    raise Fail(f"{shown} 'loss' was computed from p. The loss is loss(q).")
                if close(got[key], round(want[key], 2)) or close(got[key], round(want[key], 4)):
                    raise Fail(f"{shown} '{key}' is rounded. Return the full value.")
                raise Fail(f"{shown} '{key}' should be {show(want[key])}. The order is z = score(f, w, b), "
                           "p = probability(z), q = q_for_label(p, y), loss(q).")


def check_2(names):
    records = [{"panel": "P101", "f": 2.0, "y": 0}, {"panel": "P102", "f": 3.0, "y": 0},
               {"panel": "P103", "f": 4.0, "y": 1}, {"panel": "P104", "f": 1.0, "y": 1}]
    for w, b in ((0.5, -1.25), (1.0, -2.0)):
        got = call(names, "batch_rows", [dict(r) for r in records], w, b)
        if not isinstance(got, list) or len(got) != len(records):
            raise Fail(f"batch_rows returned {fmt(got)}. Return a list with one row per record.")
        for k, (record, row) in enumerate(zip(records, got)):
            own = call(names, "forward", dict(record), w, b)
            if row == own:
                continue
            if isinstance(row, dict) and row.get("panel") != record["panel"]:
                raise Fail("The rows are not in the order of the records. Keep the order.")
            if k == 0:
                raise Fail(f"The row of {record['panel']} is {fmt(row)}, but forward(record, w, b) gives {fmt(own)}. "
                           "Use forward with the parameters w and b.")
            raise Fail(f"The first row is right, but the row of {record['panel']} differs from forward(record, w, b): "
                       f"{fmt(row)} instead of {fmt(own)}. w or b changed inside the loop. The model must stay "
                       "fixed for the whole batch: the parameters are updated only after the batch.")


def check_3(names):
    for losses in ([0.5759394198788437, 0.8259394198788435, 0.38687100611489994], [0.2, 0.4, 0.6, 0.8], [1.5]):
        rows = [{"panel": f"P{k}", "loss": value} for k, value in enumerate(losses)]
        got = call(names, "mean_loss", rows)
        want = sum(losses) / len(losses)
        if close(got, want):
            continue
        start = f"mean_loss of the losses {fmt(losses)} returned {show(got, want)}, expected {show(want, got)}."
        if not is_number(got):
            raise Fail(f"mean_loss returned {show(got)}. Return one number.")
        if close(got, sum(losses)):
            raise Fail(f"{start} This is the sum. Divide it by the number of rows.")
        if close(got, sum(losses) / 3):
            raise Fail(f"{start} You divided by 3. Divide by the number of rows, len(rows): a batch can have any size.")
        if close(got, round(want, 2)):
            raise Fail(f"{start} The mean is rounded. Return the full value.")
        raise Fail(f"{start} The mean loss is the sum of the losses divided by the number of rows.")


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

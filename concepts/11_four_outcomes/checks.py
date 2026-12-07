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
TITLE = "Four outcomes and a gate"
STEPS = [(1, "outcome"), (2, "count_outcomes"), (3, "metrics"), (4, "gate")]
NEEDS = {2: [(1, "outcome")]}  # step -> earlier steps whose functions it may use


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


def check_1(names):
    cases = [(("REVIEW", 1), "TP"), (("REVIEW", 0), "FP"), (("NO REVIEW", 0), "TN"), (("NO REVIEW", 1), "FN")]
    got = {args: call(names, "outcome", *args) for args, _ in cases}
    for args, value in got.items():
        if isinstance(value, str) and value.upper() in ("TP", "FP", "TN", "FN") and value != value.upper():
            raise Fail(f"outcome({show(args[0])}, {args[1]}) returned {show(value)}. "
                       "Use capital letters: 'TP', 'FP', 'TN' or 'FN'.")
        if value not in ("TP", "FP", "TN", "FN"):
            raise Fail(f"outcome({show(args[0])}, {args[1]}) returned {show(value)}. "
                       "Return one of four texts: 'TP', 'FP', 'TN' or 'FN'.")
    if got[("REVIEW", 0)] == "FN" and got[("NO REVIEW", 1)] == "FP":
        raise Fail("outcome('REVIEW', 0) returned 'FN' and outcome('NO REVIEW', 1) returned 'FP': FP and FN are "
                   "swapped. The second letter is the action: P = REVIEW, N = NO REVIEW. "
                   "The first letter says if the action was right (T) or wrong (F).")
    for args, want in cases:
        if got[args] != want:
            raise Fail(f"outcome({show(args[0])}, {args[1]}) returned {show(got[args], want)}, expected {show(want, got[args])}. "
                       "First letter: was the action right (T) or wrong (F)? "
                       "Second letter: the action, P = REVIEW, N = NO REVIEW. Label 1 means damaged.")


def check_2(names):
    ledgers = [
        ([("REVIEW", 1), ("NO REVIEW", 0), ("REVIEW", 0), ("NO REVIEW", 0), ("REVIEW", 1),
          ("NO REVIEW", 0), ("REVIEW", 1), ("NO REVIEW", 0), ("REVIEW", 0), ("NO REVIEW", 0)],
         {"TP": 3, "FP": 2, "FN": 0, "TN": 5}),
        ([("NO REVIEW", 1), ("NO REVIEW", 1), ("REVIEW", 1), ("NO REVIEW", 0)], {"TP": 1, "FP": 0, "FN": 2, "TN": 1}),
    ]
    for ledger, _ in ledgers:
        got = call(names, "count_outcomes", list(ledger))
        want = {"TP": 0, "FP": 0, "FN": 0, "TN": 0}
        for action, label in ledger:
            key = call(names, "outcome", action, label)
            if key in want:
                want[key] += 1
        if got == want:
            continue
        start = f"count_outcomes returned {show(got, want)}, expected {show(want, got)}."
        if not isinstance(got, dict):
            raise Fail(f"count_outcomes returned {show(got)}. Return a dict with the keys 'TP', 'FP', 'FN', 'TN'.")
        if set(got) < set(want):
            raise Fail(f"{start} A key is missing. All four keys must be there, also with the count 0.")
        if set(got) != set(want):
            raise Fail(f"{start} The dict must have exactly the keys 'TP', 'FP', 'FN' and 'TN'.")
        if sum(got.values()) != len(ledger):
            raise Fail(f"{start} The counts add up to {sum(got.values())}, but the ledger has {len(ledger)} pairs. "
                       "Count every pair once.")
        raise Fail(f"{start} Count each pair with outcome(action, label).")


def check_3(names):
    for counts in ({"TP": 3, "FP": 2, "FN": 0, "TN": 5}, {"TP": 1, "FP": 0, "FN": 2, "TN": 1},
                   {"TP": 4, "FP": 4, "FN": 1, "TN": 11}):
        tp, fp, fn, tn = counts["TP"], counts["FP"], counts["FN"], counts["TN"]
        want = {"recall": tp / (tp + fn), "precision": tp / (tp + fp), "accuracy": (tp + tn) / (tp + fp + fn + tn)}
        got = call(names, "metrics", dict(counts))
        start = f"metrics({show(counts)}) returned {fmt(got)}, expected {fmt(want)}."
        if not isinstance(got, dict) or set(got) != set(want):
            raise Fail(f"metrics({show(counts)}) returned {fmt(got)}. Return a dict with exactly the keys "
                       "'recall', 'precision' and 'accuracy'.")
        if all(close(got[k], 100 * want[k]) for k in want):
            raise Fail(f"{start} These are percents. Return numbers from 0 to 1. The program prints the percent.")
        if close(got["recall"], want["precision"]) and close(got["precision"], want["recall"]):
            raise Fail(f"{start} Recall and precision are swapped. Recall = TP / (TP + FN): the damaged panels. "
                       "Precision = TP / (TP + FP): the reviewed panels.")
        if not close(got["recall"], want["recall"]):
            raise Fail(f"{start} Recall = TP / (TP + FN).")
        if not close(got["precision"], want["precision"]):
            raise Fail(f"{start} Precision = TP / (TP + FP).")
        if not close(got["accuracy"], want["accuracy"]):
            if close(got["accuracy"], (tp + tn) / 10):
                raise Fail(f"{start} Accuracy divides by 10. Divide by the number of all panels: TP + FP + FN + TN.")
            raise Fail(f"{start} Accuracy = (TP + TN) / (TP + FP + FN + TN).")


def check_4(names):
    cases = [(({"TP": 3, "FP": 2, "FN": 0, "TN": 5}, 0, 1), "HOLD"), (({"TP": 3, "FP": 1, "FN": 0, "TN": 6}, 0, 1), "PASS"),
             (({"TP": 2, "FP": 0, "FN": 1, "TN": 7}, 0, 1), "HOLD"), (({"TP": 3, "FP": 2, "FN": 0, "TN": 5}, 0, 2), "PASS"),
             (({"TP": 2, "FP": 3, "FN": 1, "TN": 4}, 0, 1), "HOLD")]
    for (counts, max_fn, max_fp), want in cases:
        got = call(names, "gate", dict(counts), max_fn, max_fp)
        if got == want:
            continue
        start = f"gate({show(counts)}, {max_fn}, {max_fp}) returned {show(got, want)}, expected {show(want, got)}."
        if got not in ("PASS", "HOLD"):
            raise Fail(f"gate returned {show(got)}. Return the text 'PASS' or 'HOLD'.")
        given_fn, given_fp = names.get("MAX_FN"), names.get("MAX_FP")
        if (is_number(given_fn) and is_number(given_fp) and (given_fn, given_fp) != (max_fn, max_fp)
                and got == ("PASS" if counts["FN"] <= given_fn and counts["FP"] <= given_fp else "HOLD")):
            raise Fail(f"{start} Your gate uses MAX_FN or MAX_FP from the top of the file. Use the parameters max_fn "
                       "and max_fp: the checks call the function with other limits.")
        if want == "HOLD" and (counts["FN"] <= max_fn or counts["FP"] <= max_fp):
            raise Fail(f"{start} Only one limit holds here. The gate passes only when both limits hold (AND).")
        if want == "PASS" and (counts["FN"] == max_fn or counts["FP"] == max_fp):
            raise Fail(f"{start} A count equal to its limit is allowed: use <=.")
        raise Fail(f"{start} PASS when FN <= max_fn and FP <= max_fp, else HOLD.")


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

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
TITLE = "Cutoffs on frozen scores"
STEPS = [(1, 'counts_at_cutoff'), (2, 'full_recall_cutoff'), (3, 'feasible')]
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
D = [(0.8, 6), (0.6, 2), (0.4, 2)]
A = [(0.8, 1), (0.6, 4), (0.4, 15), (0.1, 970)]


def _ref_counts(damaged, accepted, cutoff):
    tp = sum(n for s, n in damaged if s >= cutoff)
    fp = sum(n for s, n in accepted if s >= cutoff)
    return {"TP": tp, "FN": sum(n for _, n in damaged) - tp, "FP": fp, "TN": sum(n for _, n in accepted) - fp}


def _ref_full_recall(damaged):
    return min(s for s, _ in damaged) if damaged else None


def check_1(names):
    cases = [(D, A, 0.70), (D, A, 0.50), (D, A, 0.30), (D, A, 0.40), (D, A, 0.9), ([(0.5, 3)], [(0.2, 4)], 0.1)]
    for damaged, accepted, c in cases:
        want = _ref_counts(damaged, accepted, c)
        got = call(names, "counts_at_cutoff", list(damaged), list(accepted), c)
        shown = f"counts_at_cutoff(damaged, accepted, {c})"
        if not isinstance(got, dict) or set(got) != {"TP", "FN", "FP", "TN"}:
            raise Fail(f"{shown} returned {show(got)}. Return a dict with the keys TP, FN, FP, TN.")
        if got == want:
            continue
        start = f"{shown} returned {got}, expected {want}."
        groups = {"TP": sum(1 for s, _ in damaged if s >= c), "FP": sum(1 for s, _ in accepted if s >= c)}
        if got["TP"] == groups["TP"] and got["FP"] == groups["FP"] and groups != {"TP": want["TP"], "FP": want["FP"]}:
            raise Fail(f"{start} You counted groups, not panels. Each pair is (score, number of panels): add the numbers.")
        strict = _ref_counts([(s, n) for s, n in damaged if s != c] + [(s - 1, n) for s, n in damaged if s == c],
                             [(s, n) for s, n in accepted if s != c] + [(s - 1, n) for s, n in accepted if s == c], c)
        if got == strict:
            raise Fail(f"{start} A score equal to the cutoff gets REVIEW. Use >= .")
        if (damaged, accepted) != (D, A) and got == _ref_counts(D, A, c):
            raise Fail(f"{start} Your function uses DAMAGED and ACCEPTED from the top of the file. Use the parameters "
                       "damaged and accepted: the checks call the function with other groups.")
        if got["TP"] + got["FN"] != want["TP"] + want["FN"] or got["FP"] + got["TN"] != want["FP"] + want["TN"]:
            raise Fail(f"{start} TP + FN must be all damaged panels ({want['TP'] + want['FN']}) and FP + TN all "
                       f"accepted panels ({want['FP'] + want['TN']}).")
        raise Fail(f"{start} TP: damaged with score >= cutoff. FP: accepted with score >= cutoff. FN and TN are the rest.")


def check_2(names):
    cases = [(D, 0.4), ([(0.8, 6), (0.8, 2), (0.8, 2)], 0.8), ([(0.3, 1), (0.9, 5)], 0.3), ([], None)]
    for damaged, want in cases:
        shown = f"full_recall_cutoff({damaged})"
        try:
            got = call(names, "full_recall_cutoff", list(damaged))
        except Fail as problem:
            if not damaged:
                raise Fail(f"{problem}. With no damaged panel, return None.") from None
            raise
        if want is None:
            if got is None:
                continue
            raise Fail(f"{shown} returned {show(got)}, expected None. With no damaged panel there is no recall.")
        if is_number(got) and close(got, want):
            continue
        if is_number(got) and close(got, max(s for s, _ in damaged)):
            raise Fail(f"{shown} returned {show(got, want)}, expected {show(want, got)}. This is the highest damaged score: "
                       "a cutoff there misses the lower-scored defects. Use the lowest damaged score.")
        if isinstance(got, tuple):
            raise Fail(f"{shown} returned {show(got)}. Return only the score, not the (score, count) pair.")
        raise Fail(f"{shown} returned {show(got, want)}, expected {show(want, got)}. Every damaged panel must have "
                   "score >= cutoff, so the highest such cutoff is the lowest damaged score.")


def check_3(names):
    # Step 3 is checked on its own: during this check, Steps 1 and 2 are the reference versions.
    saved = {k: names.get(k) for k in ("counts_at_cutoff", "full_recall_cutoff")}
    names["counts_at_cutoff"], names["full_recall_cutoff"] = _ref_counts, _ref_full_recall
    try:
        cases = [((D, A, 1), (0.4, 20, False)), (([(0.8, 6), (0.8, 2), (0.8, 2)], A, 1), (0.8, 1, True)),
                 ((D, A, 25), (0.4, 20, True))]
        for (damaged, accepted, max_fp), want in cases:
            got = call(names, "feasible", list(damaged), list(accepted), max_fp)
            shown = f"feasible(damaged, accepted, max_fp={max_fp})"
            if not isinstance(got, (tuple, list)) or len(got) != 3:
                raise Fail(f"{shown} returned {show(got)}. Return three values: (cutoff, FP, True or False).")
            c, fp, ok = got
            if not (is_number(c) and close(c, want[0])):
                raise Fail(f"{shown} returned the cutoff {show(c, want[0])}, expected {show(want[0], c)}. Use the cutoff of Step 2.")
            if fp != want[1]:
                raise Fail(f"{shown} returned FP = {show(fp)}, expected {want[1]}. Count the false positives at that "
                           "cutoff with counts_at_cutoff from Step 1.")
            if not isinstance(ok, bool):
                raise Fail(f"{shown} returned {show(ok)} as the third value. Return True or False.")
            if ok != want[2]:
                if max_fp != 1:
                    raise Fail(f"{shown} returned {ok}, expected {want[2]}. Use the parameter max_fp, not MAX_FP: "
                               "the checks call the function with other limits.")
                raise Fail(f"{shown} returned {ok}, expected {want[2]}. The target is met when FP <= max_fp.")
    finally:
        names.update(saved)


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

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
TITLE = "Choose the cutoff, then test once"
STEPS = [(1, 'passes_gate'), (2, 'choose_cutoff'), (3, 'final_test')]
NEEDS = {2: [(1, 'passes_gate')], 3: [(1, 'passes_gate')]}  # step -> earlier steps whose functions it may use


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
def _c(tp, fn, fp, tn):
    return {"TP": tp, "FN": fn, "FP": fp, "TN": tn}


def check_1(names):
    cases = [((_c(4, 0, 0, 4), 1), True), ((_c(4, 0, 1, 3), 1), True), ((_c(4, 0, 2, 2), 1), False),
             ((_c(3, 1, 0, 4), 1), False), ((_c(0, 0, 0, 8), 1), False), ((_c(10, 0, 20, 970), 1), False),
             ((_c(10, 0, 3, 987), 5), True)]
    for (counts, max_fp), want in cases:
        got = call(names, "passes_gate", dict(counts), max_fp)
        shown = f"passes_gate({counts}, max_fp={max_fp})"
        if not isinstance(got, bool):
            raise Fail(f"{shown} returned {show(got)}. Return True or False.")
        if got == want:
            continue
        if counts["FP"] == max_fp and not got:
            raise Fail(f"{shown} returned False, expected True. 'At most 1' includes 1: use <= for the FP limit.")
        if counts["TP"] + counts["FN"] == 0:
            raise Fail(f"{shown} returned True, expected False. There is no damaged record, so recall is not "
                       "defined and cannot be 100%. The gate needs at least one damaged record.")
        if counts["FN"] > 0:
            raise Fail(f"{shown} returned True, expected False. FN = {counts['FN']}: a damaged record is missed, so "
                       "recall is below 100%. Both targets must hold together.")
        if counts["FP"] > max_fp:
            raise Fail(f"{shown} returned True, expected False. FP = {counts['FP']} is above max_fp = {max_fp}. "
                       "Both targets must hold together (AND, not OR).")
        if max_fp != 1:
            raise Fail(f"{shown} returned {got}, expected {want}. Use the parameter max_fp, not the number 1.")
        raise Fail(f"{shown} returned {got}, expected {want}.")


def check_2(names):
    ok = _c(4, 0, 0, 4)
    cases = [
        ([(0.30, ok), (0.50, ok), (0.70, ok)], 1, 0.50, "all three pass with FP 0"),
        ([(0.45, _c(4, 0, 1, 3)), (0.30, ok), (0.80, ok)], 1, 0.30, "0.45 has FP 1, 0.30 and 0.80 have FP 0"),
        ([(0.30, _c(4, 0, 1, 3)), (0.50, _c(3, 1, 0, 4)), (0.60, _c(4, 0, 1, 3))], 1, 0.60,
         "0.50 misses a defect, 0.30 and 0.60 have FP 1"),
        ([(0.40, ok), (0.60, ok)], 1, 0.60, "0.40 and 0.60 are equally close to 0.50"),
        ([(0.30, _c(10, 0, 20, 970)), (0.50, _c(8, 2, 5, 985))], 1, None, "no cutoff passes"),
        ([(0.30, _c(4, 0, 2, 2)), (0.50, _c(3, 1, 0, 4))], 2, 0.30, "max_fp=2: 0.30 has FP 2, 0.50 misses a defect"),
    ]
    for table, max_fp, want, why in cases:
        got = call(names, "choose_cutoff", [(c, dict(k)) for c, k in table], max_fp)
        shown = "choose_cutoff([" + ", ".join(f"{c:.2f}" for c, _ in table) + f"]) ({why})"
        if got is None and want is None:
            continue
        if max_fp != 1 and got is None:
            raise Fail(f"{shown} returned None, expected {show(want)}. Pass the parameter max_fp on to passes_gate: "
                       "the checks call the function with other limits.")
        if want is None:
            raise Fail(f"{shown} returned {show(got)}, expected None. When no cutoff passes the gate, return None. "
                       "Never pick the best of the failing cutoffs.")
        if got is None:
            raise Fail(f"{shown} returned None, expected {show(want)}.")
        if not is_number(got):
            raise Fail(f"{shown} returned {show(got)}. Return the cutoff, a number, not the row or the counts.")
        if close(got, want):
            continue
        if why.startswith("all three") and close(got, 0.30):
            raise Fail(f"{shown} returned 0.3, expected 0.5. All three pass with FP 0, so the declared tie rule "
                       "decides: the cutoff closest to 0.50. min() alone takes the first row.")
        if why.startswith("0.45"):
            raise Fail(f"{shown} returned {show(got)}, expected 0.3. Among cutoffs that pass, keep only those with "
                       "the fewest FP first. Then apply 'closest to 0.50'.")
        if why.startswith("0.50 misses"):
            raise Fail(f"{shown} returned {show(got)}, expected 0.6. 0.50 misses a defect, so it fails the gate and "
                       "is out. Between 0.30 and 0.60, 0.60 is closer to 0.50.")
        if why.startswith("0.40 and 0.60"):
            raise Fail(f"{shown} returned {show(got)}, expected 0.6. When two cutoffs are equally close to 0.50, "
                       "take the higher one.")
        raise Fail(f"{shown} returned {show(got, want)}, expected {show(want, got)}.")


def check_3(names):
    ps = [0.038, 0.246, 0.280, 0.088, 0.839, 0.988, 0.986, 0.952]
    ys = [0, 0, 0, 0, 1, 1, 1, 1]
    for cutoff, max_fp, want in ((0.50, 1, (_c(4, 0, 0, 4), "PASS")), (0.90, 1, (_c(3, 1, 0, 4), "HOLD")),
                                 (0.20, 1, (_c(4, 0, 2, 2), "HOLD")), (0.246, 1, (_c(4, 0, 2, 2), "HOLD")),
                                 (0.20, 2, (_c(4, 0, 2, 2), "PASS"))):
        got = call(names, "final_test", list(ps), list(ys), cutoff, max_fp)
        shown = f"final_test(test p values, labels, cutoff={cutoff}" + (f", max_fp={max_fp})" if max_fp != 1 else ")")
        if not isinstance(got, (tuple, list)) or len(got) != 2:
            raise Fail(f"{shown} returned {show(got)}. Return a pair: (counts, \"PASS\" or \"HOLD\").")
        counts, verdict = got
        if counts != want[0] and cutoff == 0.246:
            raise Fail(f"{shown} returned the counts {counts}, expected {want[0]}. R602 has p = 0.246, exactly the "
                       "cutoff. REVIEW means p >= cutoff: use the given outcome_counts, it counts this record as FP.")
        if counts != want[0]:
            raise Fail(f"{shown} returned the counts {counts}, expected {want[0]}. Count with outcome_counts and "
                       "the frozen cutoff that you get. Do not choose another cutoff.")
        if verdict not in ("PASS", "HOLD"):
            raise Fail(f"{shown} returned the verdict {show(verdict)}. Return the text \"PASS\" or \"HOLD\".")
        if verdict != want[1]:
            if max_fp != 1:
                raise Fail(f"{shown} returned {verdict}, expected {want[1]}. Pass the parameter max_fp on to "
                           "passes_gate: the checks call the function with other limits.")
            raise Fail(f"{shown} returned {verdict}, expected {want[1]}. The verdict is PASS only when the counts "
                       "pass the gate of Step 1.")
    func = names.get("final_test")
    try:
        got = func(list(ps), list(ys), None, 1)
    except NotImplementedError:
        raise
    except ValueError:
        return
    except Exception as error:
        raise Fail(f"final_test(..., cutoff=None) stopped with {type(error).__name__}. Raise ValueError when no "
                   "cutoff was frozen.")
    raise Fail(f"final_test(..., cutoff=None) returned {show(got)}. When validation froze no cutoff, there is "
               "nothing to test: raise ValueError.")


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

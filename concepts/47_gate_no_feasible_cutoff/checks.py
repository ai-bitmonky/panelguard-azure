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
TITLE = "The gate: no feasible cutoff"
STEPS = [(1, 'confusion'), (2, 'passes_gate'), (3, 'feasible_cutoffs')]
NEEDS = {3: [(1, "confusion"), (2, "passes_gate")]}  # step -> earlier steps whose functions it may use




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
TIE = 0.29943285752602694
PROBS = [TIE, TIE, 0.05572439792866542, TIE, TIE, 0.7558388990947971]
LABELS = [0, 0, 0, 1, 1, 1]


def check_1(names):
    cases = [((PROBS, LABELS, 0.20), {"TP": 3, "FN": 0, "FP": 2, "TN": 1}),
             ((PROBS, LABELS, 0.50), {"TP": 1, "FN": 2, "FP": 0, "TN": 3}),
             ((PROBS, LABELS, TIE), {"TP": 3, "FN": 0, "FP": 2, "TN": 1}),
             ((PROBS, LABELS, 0.29943), {"TP": 3, "FN": 0, "FP": 2, "TN": 1}),
             ((PROBS, LABELS, 0.2995), {"TP": 1, "FN": 2, "FP": 0, "TN": 3}),
             (([0.9, 0.2, 0.6, 0.4], [1, 1, 0, 0], 0.5), {"TP": 1, "FN": 1, "FP": 1, "TN": 1})]
    for (probs, labels, c), want in cases:
        got = call(names, "confusion", list(probs), list(labels), c)
        if got == want:
            continue
        start = f"confusion(..., cutoff={show(c)}) returned {show(got)}, expected {want}."
        if not isinstance(got, dict) or set(got) != {"TP", "FN", "FP", "TN"}:
            raise Fail(f"confusion(..., cutoff={show(c)}) returned {show(got)}. "
                       "Return a dict with the four keys 'TP', 'FN', 'FP' and 'TN'.")
        if sum(got.values()) != len(probs):
            raise Fail(f"{start} The four counts must add up to the number of panels ({len(probs)}).")
        if c == TIE and got == {"TP": 1, "FN": 2, "FP": 0, "TN": 3}:
            raise Fail(f"{start} Panels with p exactly equal to the cutoff must get REVIEW: the rule is p >= c.")
        if c in (0.29943, 0.2995):
            raise Fail(f"{start} Compare the exact p with the cutoff. Do not round p: p = {TIE:.6f} is "
                       f"{'at or above' if TIE >= c else 'below'} the cutoff {show(c)}.")
        if got == {"TP": want["FP"], "FN": want["TN"], "FP": want["TP"], "TN": want["FN"]}:
            raise Fail(f"{start} The labels are swapped: label 1 means damaged. TP = damaged AND reviewed.")
        if got["FP"] == want["FN"] and got["FN"] == want["FP"] and want["FP"] != want["FN"]:
            raise Fail(f"{start} FP and FN are swapped. FP = accepted but reviewed. FN = damaged but missed.")
        raise Fail(f"{start} REVIEW when p >= cutoff. Then: damaged + REVIEW = TP, damaged + no review = FN, "
                   "accepted + REVIEW = FP, accepted + no review = TN.")


def check_2(names):
    cases = [(({"TP": 3, "FN": 0, "FP": 2, "TN": 1}, 1), False), (({"TP": 1, "FN": 2, "FP": 0, "TN": 3}, 1), False),
             (({"TP": 3, "FN": 0, "FP": 1, "TN": 2}, 1), True), (({"TP": 3, "FN": 0, "FP": 0, "TN": 3}, 1), True),
             (({"TP": 3, "FN": 0, "FP": 2, "TN": 1}, 2), True), (({"TP": 2, "FN": 1, "FP": 0, "TN": 3}, 1), False)]
    for (counts, max_fp), want in cases:
        got = call(names, "passes_gate", dict(counts), max_fp)
        if got is want or (isinstance(got, bool) and got == want):
            continue
        start = f"passes_gate({counts}, {max_fp}) returned {show(got)}, expected {want}."
        if not isinstance(got, bool):
            raise Fail(f"passes_gate({counts}, {max_fp}) returned {show(got)}. Return True or False.")
        precision = counts["TP"] / (counts["TP"] + counts["FP"]) if counts["TP"] + counts["FP"] else 0
        if counts["FN"] and counts["FP"] == 0 and got:
            raise Fail(f"{start} {counts['FN']} damaged panel(s) are missed, so recall is below 100%. "
                       "Recall = TP / (TP + FN): it uses the missed damaged panels (FN), not the false alarms (FP). "
                       "TP / (TP + FP) is another number, the precision.")
        if counts["FN"] and got:
            raise Fail(f"{start} The gate needs BOTH targets together: recall 100% AND FP <= {max_fp}.")
        if counts["FN"] == 0 and counts["FP"] > max_fp and got:
            raise Fail(f"{start} FP = {counts['FP']} is more than {max_fp}. The gate needs both targets.")
        if max_fp != 1 and counts["FP"] == 2 and not got:
            raise Fail(f"{start} Use the parameter max_fp, not GATE_MAX_FP or the number 1.")
        if counts["FN"] == 0 and counts["FP"] == max_fp and not got:
            raise Fail(f"{start} FP = {max_fp} is allowed: the target is FP <= {max_fp}, not FP < {max_fp}.")
        if counts["FN"] == 0 and counts["FP"] <= max_fp and not got and precision < 1:
            raise Fail(f"{start} Recall is TP / (TP + FN) = 100% here. TP / (TP + FP) is the precision, "
                       "another number.")
        raise Fail(f"{start} Pass = recall 100% (no damaged panel missed) AND FP <= max_fp.")


def _ref_confusion(probs, labels, cutoff):
    k = {"TP": 0, "FN": 0, "FP": 0, "TN": 0}
    for p, y in zip(probs, labels):
        k[("TP" if p >= cutoff else "FN") if y == 1 else ("FP" if p >= cutoff else "TN")] += 1
    return k


def _ref_gate(counts, max_fp):
    return counts["FN"] == 0 and counts["FP"] <= max_fp


def check_3(names):
    # This check uses correct versions of confusion and passes_gate, so it tests only Step 3.
    names = dict(names)
    func = names.get("feasible_cutoffs")
    if callable(func) and hasattr(func, "__globals__"):
        func.__globals__["confusion"], func.__globals__["passes_gate"] = _ref_confusion, _ref_gate
    cases = [((PROBS, LABELS, 1), []), ((PROBS, LABELS, 2), [TIE]),
             (([0.1, 0.4, 0.6, 0.9], [0, 0, 1, 1], 1), [0.4, 0.6]),
             (([0.3, 0.3, 0.8], [0, 1, 1], 0), [])]
    for (probs, labels, max_fp), want in cases:
        got = call(names, "feasible_cutoffs", list(probs), list(labels), max_fp)
        if isinstance(got, tuple):
            got = list(got)
        if isinstance(got, list) and len(got) == len(want) and all(close(g, x) for g, x in zip(got, want)):
            continue
        shown = [round(g, 4) if is_number(g) else g for g in got] if isinstance(got, list) else show(got)
        start = (f"feasible_cutoffs({[round(p, 4) for p in probs]}, {labels}, {max_fp}) returned {shown}, "
                 f"expected {[round(x, 4) for x in want]}.")
        if not isinstance(got, list):
            raise Fail(f"feasible_cutoffs returned {show(got)}. Return a list of cutoffs (it can be empty).")
        if len(got) == len(want) and all(is_number(g) and close(round(g, 4), round(x, 4)) for g, x in zip(got, want)):
            raise Fail(f"{start} The cutoffs are rounded. Use the exact p values: a rounded cutoff can fall "
                       "just above a p value and change the action of that panel.")
        if len(got) == len(set(probs)):
            raise Fail(f"{start} Every candidate is in the list. Keep only the cutoffs that pass the gate.")
        if len(got) > len(set(probs)):
            raise Fail(f"{start} Try each DISTINCT p value once: equal p values give the same cutoff.")
        if sorted(got) == sorted(want) and got != want:
            raise Fail(f"{start} Return the cutoffs from small to large.")
        raise Fail(f"{start} For each distinct p (small to large): count with confusion(probs, labels, p), "
                   "test with passes_gate(counts, max_fp), keep p when it passes.")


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

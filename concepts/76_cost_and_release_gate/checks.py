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
TITLE = "Cost and the release gate"
STEPS = [(1, 'outcome_cost'), (2, 'passes_release_gate'), (3, 'select_outcome')]
NEEDS = {3: [(1, 'outcome_cost'), (2, 'passes_release_gate')]}  # step -> earlier steps whose functions it may use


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
    cases = [((1, 4, 5, 1), 9), ((0, 7, 5, 1), 7), ((2, 3, 10, 2), 26), ((0, 0, 5, 1), 0)]
    for (m, f, mc, fc), want in cases:
        got = call(names, "outcome_cost", m, f, mc, fc)
        shown = f"outcome_cost(misses={m}, false_alarms={f}, miss_cost={mc}, false_alarm_cost={fc})"
        if is_number(got) and close(got, want):
            continue
        start = f"{shown} returned {show(got, want)}, expected {show(want, got)}."
        if not is_number(got):
            raise Fail(f"{shown} returned {show(got)}. Return one number.")
        if close(got, m * fc + f * mc):
            raise Fail(f"{start} The two costs are swapped. A miss costs miss_cost; a false alarm costs false_alarm_cost.")
        if close(got, m + f):
            raise Fail(f"{start} This is the number of errors. Multiply each error type by its cost.")
        if close(got, m * 5 + f * 1) and (mc, fc) != (5, 1):
            raise Fail(f"{start} You used the costs 5 and 1 from the top of the file. Use the parameters.")
        raise Fail(f"{start} Cost = misses x miss_cost + false_alarms x false_alarm_cost.")


def check_2(names):
    gate = {"max_misses": 0, "max_false_alarms": 1}
    cases = [(({"misses": 1, "false_alarms": 4}, gate), False), (({"misses": 0, "false_alarms": 7}, gate), False),
             (({"misses": 0, "false_alarms": 1}, gate), True), (({"misses": 0, "false_alarms": 0}, gate), True),
             (({"misses": 1, "false_alarms": 0}, gate), False),
             (({"misses": 1, "false_alarms": 3}, {"max_misses": 1, "max_false_alarms": 3}), True)]
    for (o, g), want in cases:
        got = call(names, "passes_release_gate", dict(o), dict(g))
        shown = f"passes_release_gate({o}, {g})"
        if not isinstance(got, bool):
            raise Fail(f"{shown} returned {show(got)}. Return True or False.")
        if got == want:
            continue
        if (g["max_misses"], g["max_false_alarms"]) != (0, 1) and got == (o["misses"] == 0 and o["false_alarms"] <= 1):
            raise Fail(f"{shown} returned {got}, expected {want}. Use the limits in the gate dict, not fixed numbers.")
        if want and o["false_alarms"] == g["max_false_alarms"] or want and o["misses"] == g["max_misses"]:
            raise Fail(f"{shown} returned False, expected True. A limit includes its value: use <= .")
        if not want and (o["misses"] > g["max_misses"]) != (o["false_alarms"] > g["max_false_alarms"]):
            raise Fail(f"{shown} returned True, expected False. Both limits must hold together: use and, not or.")
        if (g["max_misses"], g["max_false_alarms"]) != (0, 1):
            raise Fail(f"{shown} returned {got}, expected {want}. Use the limits in the gate dict, not fixed numbers.")
        raise Fail(f"{shown} returned {got}, expected {want}.")


def check_3(names):
    gate = {"max_misses": 0, "max_false_alarms": 1}
    A = {"name": "A", "misses": 1, "false_alarms": 4}
    B = {"name": "B", "misses": 0, "false_alarms": 7}
    C = {"name": "C", "misses": 0, "false_alarms": 1}
    D = {"name": "D", "misses": 0, "false_alarms": 0}
    E = {"name": "E", "misses": 0, "false_alarms": 5}
    F = {"name": "F", "misses": 1, "false_alarms": 0}
    wide = {"max_misses": 1, "max_false_alarms": 5}
    cases = [([A, B], gate, 5, 1, "INVESTIGATE", "A and B both fail the gate"),
             ([A, B, C], gate, 5, 1, "C", "only C passes"),
             ([C, D, B], gate, 5, 1, "D", "C and D pass, D is cheaper"), ([], gate, 5, 1, "INVESTIGATE", "no outcome"),
             ([E, F], wide, 1, 5, "F", "a miss costs 1, a false alarm costs 5; E costs 25, F costs 1"),
             ([E, F], wide, 5, 1, "E", "E and F both cost 5: a tie")]
    for outs, gt, mc, fc, want, why in cases:
        got = call(names, "select_outcome", [dict(o) for o in outs], dict(gt), mc, fc)
        extra = "" if gt is gate else f", gate {gt}, {mc}, {fc}"
        shown = f"select_outcome([{', '.join(o['name'] for o in outs)}]{extra}) ({why})"
        if got == want:
            continue
        if want == "F" and got == "E":
            raise Fail(f"{shown} returned 'E', expected 'F'. Compute the cost with the parameters miss_cost and "
                       "false_alarm_cost, not MISS_COST and FALSE_ALARM_COST: the checks call the function with "
                       "other costs.")
        if want == "E" and got == "F":
            raise Fail(f"{shown} returned 'F', expected 'E'. On a tie, return the first of the cheapest outcomes: "
                       "a new best needs a strictly lower cost.")
        if isinstance(got, dict):
            raise Fail(f"{shown} returned a dict. Return the name of the outcome, a text.")
        if want == "INVESTIGATE" and got == "B":
            raise Fail(f"{shown} returned 'B', expected 'INVESTIGATE'. B is the cheapest, but it fails the gate "
                       "(7 false alarms). The gate comes first: only outcomes that pass may compete on cost.")
        if want == "INVESTIGATE" and got is None:
            raise Fail(f"{shown} returned None. When no outcome passes, return the text 'INVESTIGATE'.")
        if want == "D" and got == "C":
            raise Fail(f"{shown} returned 'C', expected 'D'. Among the passing outcomes, return the one with the "
                       "lowest cost.")
        raise Fail(f"{shown} returned {show(got, want)}, expected {show(want, got)}. First keep the outcomes that pass the gate. "
                   "Then return the name of the cheapest one, or 'INVESTIGATE' if none passes.")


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

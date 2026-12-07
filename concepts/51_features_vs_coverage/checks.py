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
TITLE = "Better features versus better coverage"
STEPS = [(1, 'make_inputs'), (2, 'run'), (3, 'changed_settings')]
NEEDS = {2: [(1, "make_inputs")]}  # step -> earlier steps whose functions it may use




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
REC = [((2, 4), 0), ((1, 5), 1), ((4, 2), 1), ((5.5, 2.5), 0), ((2, 2), 1)]


def _inputs(records, feature_set):
    out = []
    for (s1, s2), _ in records:
        f, h, d = (s1 + s2) / 2, abs(s1 - s2), s1 - s2
        out.append((f,) if feature_set == "f" else (f, h, d))
    return out


def check_1(names):
    for feature_set in ("fhd", "f"):
        want = _inputs(REC, feature_set)
        got = call(names, "make_inputs", list(REC), feature_set)
        if isinstance(got, list) and len(got) == len(want) and all(
                isinstance(g, (tuple, list)) and len(g) == len(x) and all(close(a, b) for a, b in zip(g, x))
                for g, x in zip(got, want)):
            continue
        start = f"make_inputs(records, {feature_set!r}) returned {show(got)}, expected {want}."
        if not isinstance(got, list) or len(got) != len(want):
            raise Fail(f"make_inputs(records, {feature_set!r}) returned {show(got)}. "
                       f"Return a list with one tuple per record ({len(want)} records).")
        first = got[0]
        if feature_set == "f" and is_number(first):
            raise Fail(f"{start} Return a tuple for each record, also for one feature: (f,) not f. "
                       "The training code expects a tuple.")
        if isinstance(first, (tuple, list)) and len(first) != len(want[0]):
            raise Fail(f"{start} \"f\" gives one value per record, (f,). \"fhd\" gives three, (f, h, d).")
        if feature_set == "fhd" and all(close(g[2], abs(x[2])) for g, x in zip(got, want)):
            raise Fail(f"{start} d keeps its sign: d = s1 - s2, not |s1 - s2|.")
        raise Fail(f"{start} f = (s1 + s2) / 2, h = |s1 - s2|, d = s1 - s2.")


def check_2(names):
    func = names.get("run")
    if callable(func) and hasattr(func, "__globals__"):
        func.__globals__["UPDATES"] = 400  # a shorter run, so the check is fast
        func.__globals__["make_inputs"] = _inputs
    try:
        results = {}
        for feature_set, training in (("fhd", "original"), ("f", "expanded")):
            got = call(names, "run", feature_set, training)
            if not isinstance(got, dict):
                raise Fail(f"run({feature_set!r}, {training!r}) returned {show(got)}. Return a dict.")
            missing = [k for k in ("features", "training", "learning_rate", "updates", "counts", "pass")
                       if k not in got]
            if missing:
                raise Fail(f"run({feature_set!r}, {training!r}) returned a dict without the keys {missing}.")
            results[(feature_set, training)] = got
        want = {("fhd", "original"): {"TP": 2, "FN": 1, "FP": 2, "TN": 1},
                ("f", "expanded"): {"TP": 1, "FN": 2, "FP": 0, "TN": 3}}
        tr = names.get("train")
        ref = {}
        for (feature_set, training) in want:
            recs = names["TRAINING_SETS"][training]
            w, b = tr(_inputs(recs, feature_set), [y for _, y in recs], 0.05, 400)
            probs = [1 / (1 + math.exp(-(sum(a * v for a, v in zip(w, x)) + b))) for x in _inputs(names["VALIDATION"], feature_set)]
            k = {"TP": 0, "FN": 0, "FP": 0, "TN": 0}
            for p, y in zip(probs, [y for _, y in names["VALIDATION"]]):
                k[("TP" if p >= 0.5 else "FN") if y == 1 else ("FP" if p >= 0.5 else "TN")] += 1
            ref[(feature_set, training)] = k
        for key, got in results.items():
            k, label = got["counts"], f"run{key!r}"
            if got["features"] != key[0] or got["training"] != key[1]:
                raise Fail(f"{label} returned features={got['features']!r}, training={got['training']!r}. "
                           "Return the names that the run used.")
            if got["learning_rate"] != 0.05 or got["updates"] != 400:
                raise Fail(f"{label} returned learning_rate={got['learning_rate']!r}, updates={got['updates']!r}. "
                           "Use the names LEARNING_RATE and UPDATES, not the numbers, in train() and in the "
                           "returned dict. (This check sets UPDATES = 400 to run fast.)")
            if k == ref[key]:
                if got["pass"] is not (k["FN"] == 0 and k["FP"] <= 1):
                    raise Fail(f"{label}: the counts are right, but pass is {got['pass']!r}. "
                               "Use passes_gate(counts).")
                continue
            other = ("fhd", "expanded") if key[0] == "fhd" else ("f", "original")
            recs = names["TRAINING_SETS"][other[1]]
            w, b = tr(_inputs(recs, key[0]), [y for _, y in recs], 0.05, 400)
            probs = [1 / (1 + math.exp(-(sum(a * v for a, v in zip(w, x)) + b))) for x in _inputs(names["VALIDATION"], key[0])]
            k2 = {"TP": 0, "FN": 0, "FP": 0, "TN": 0}
            for p, y in zip(probs, [y for _, y in names["VALIDATION"]]):
                k2[("TP" if p >= 0.5 else "FN") if y == 1 else ("FP" if p >= 0.5 else "TN")] += 1
            if k == k2:
                raise Fail(f"{label} returned the counts {k} of the training set {other[1]!r}. Use the training set "
                           "named by the parameter `training`: TRAINING_SETS[training].")
            raise Fail(f"{label} returned the counts {k}, expected {ref[key]}. Train on TRAINING_SETS[training] "
                       "with make_inputs(records, feature_set), then score the VALIDATION records with the same "
                       "feature set and count with confusion(probs, labels, CUTOFF).")
    finally:
        if callable(func) and hasattr(func, "__globals__"):
            func.__globals__["UPDATES"] = 4000


def check_3(names):
    base = {"features": "f", "training": "original", "learning_rate": 0.05, "updates": 4000, "counts": {}, "pass": False}
    cases = [({"features": "fhd", "training": "expanded"}, ["features", "training"]),
             ({"features": "fhd"}, ["features"]), ({"training": "expanded"}, ["training"]),
             ({"updates": 1000, "learning_rate": 0.5}, ["learning_rate", "updates"]),
             ({"pass": True, "counts": {"TP": 3}}, [])]
    for change, want in cases:
        other = dict(base, **change)
        got = call(names, "changed_settings", dict(base), other)
        if isinstance(got, tuple):
            got = list(got)
        if got == want:
            continue
        start = f"changed_settings for a change of {sorted(change)} returned {show(got)}, expected {want}."
        if not isinstance(got, list):
            raise Fail(f"changed_settings returned {show(got)}. Return a list of setting names.")
        if sorted(got) == want:
            raise Fail(f"{start} Sort the list.")
        if "pass" in got or "counts" in got:
            raise Fail(f"{start} 'counts' and 'pass' are results, not settings. Compare only features, training, "
                       "learning_rate and updates.")
        if len(got) < len(want):
            raise Fail(f"{start} A setting that differs is missing. Compare all four settings: features, training, "
                       "learning_rate and updates.")
        raise Fail(f"{start} Keep each of the four settings whose value is different in the two runs.")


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

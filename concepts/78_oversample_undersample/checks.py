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
TITLE = "Oversampling and undersampling"
STEPS = [(1, 'oversample'), (2, 'undersample'), (3, 'distinct_panels')]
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
import random

DAM = [{"id": f"D{i:02d}", "label": 1} for i in range(1, 11)]
ACC = [{"id": f"A{i:03d}", "label": 0} for i in range(1, 991)]


def _ids(entries):
    return [e["id"] if isinstance(e, dict) else e for e in entries]


def check_1(names):
    for minority, target, seed in ((DAM, 990, 7), (DAM[:3], 8, 1), (DAM[:2], 2, 3)):
        arg = list(minority)
        got = call(names, "oversample", arg, target, random.Random(seed))
        shown = f"oversample({len(minority)} damaged records, target={target}, rng=random.Random({seed}))"
        if _ids(arg) != _ids(minority):
            raise Fail(f"{shown} changed the input list. Copy the originals into a new list first, then append "
                       "to the new list.")
        if not isinstance(got, list):
            raise Fail(f"{shown} returned {type(got).__name__}. Return a list of records.")
        if len(got) != target:
            raise Fail(f"{shown} returned {len(got)} entries, expected {target}. Add entries until the list has "
                       "exactly target entries, including the originals.")
        rng = random.Random(seed)
        want = list(minority) + [rng.choice(minority) for _ in range(target - len(minority))]
        if _ids(got) == _ids(want):
            continue
        if _ids(got[:len(minority)]) != _ids(minority):
            rng = random.Random(seed)
            if _ids(got) == _ids([rng.choice(minority) for _ in range(target)]):
                raise Fail(f"{shown}: all entries are random choices, so some original panels may be missing. "
                           "Start with every original record once, then add random choices.")
            raise Fail(f"{shown}: the list must start with every original record once, in the original order.")
        rng = random.Random(seed)
        if _ids(got) == _ids(list(minority) + rng.choices(minority, k=target - len(minority))):
            raise Fail(f"{shown}: you used rng.choices(..., k=...). Call rng.choice(minority) once for each new entry, "
                       "as the spec says, so that the result can be reproduced.")
        rng = random.Random(seed)
        if len(minority) * 2 <= target and _ids(got) == _ids(list(minority) + rng.sample(minority * (target // len(minority)), target - len(minority))):
            raise Fail(f"{shown}: the extra entries must be drawn with rng.choice(minority), with replacement.")
        raise Fail(f"{shown}: the entries are not the expected ones. Start with the originals, then append "
                   "rng.choice(minority) until there are target entries. Use the rng parameter, not a new random generator.")
    func = names.get("oversample")
    try:
        got = func(list(DAM), 5, random.Random(1))
    except NotImplementedError:
        raise
    except ValueError:
        return
    except Exception as error:
        raise Fail(f"oversample(10 records, target=5) stopped with {type(error).__name__}. Raise ValueError when the "
                   "target is smaller than the number of records.")
    raise Fail(f"oversample(10 records, target=5) returned {len(got)} entries. Oversampling never drops records: "
               "raise ValueError when the target is smaller than the number of records.")


def check_2(names):
    for majority, size, seed in ((ACC, 10, 7), (ACC[:20], 5, 2), (ACC[:12], 12, 4)):
        got = call(names, "undersample", list(majority), size, random.Random(seed))
        shown = f"undersample({len(majority)} accepted records, size={size}, rng=random.Random({seed}))"
        if not isinstance(got, list):
            raise Fail(f"{shown} returned {type(got).__name__}. Return a list of records.")
        if len(got) != size:
            raise Fail(f"{shown} returned {len(got)} records, expected {size}.")
        want = random.Random(seed).sample(majority, size)
        if _ids(got) == _ids(want):
            continue
        if _ids(got) == _ids(majority[:size]):
            raise Fail(f"{shown} returned the first {size} records. Undersampling chooses at random: use rng.sample.")
        if _ids(got) == _ids(random.Random(seed).choices(majority, k=size)):
            raise Fail(f"{shown}: you used rng.choices, which draws WITH replacement: the same panel can come twice. "
                       "Undersampling keeps each record at most once: use rng.sample(majority, size).")
        if len(set(_ids(got))) < len(got):
            raise Fail(f"{shown}: a panel appears twice. Draw without replacement with rng.sample(majority, size).")
        raise Fail(f"{shown}: not the expected records. Use rng.sample(majority, size) with the rng parameter.")


def check_3(names):
    over = DAM + [DAM[i % 10] for i in range(980)]
    cases = [(over, 10), (ACC[:10] + DAM, 20), ([DAM[0], DAM[0], DAM[0]], 1), ([], 0)]
    for entries, want in cases:
        got = call(names, "distinct_panels", [dict(e) for e in entries])
        shown = f"distinct_panels({len(entries)} entries)"
        if got == want and is_number(got):
            continue
        if got == len(entries):
            raise Fail(f"{shown} returned {got}, expected {want}. This counts entries. Count the different panel ids: "
                       "a repeated record is the same physical panel.")
        raise Fail(f"{shown} returned {show(got)}, expected {want}. Put the ids into a set and count them.")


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

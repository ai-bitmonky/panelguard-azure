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
TITLE = "Chip area from the intact outline"
STEPS = [(1, 'align'), (2, 'missing_pixels'), (3, 'area_mm2')]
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
    for image, dx, want in [(["..##..", "..#..."], 2, ["##....", "#....."]), (["abcde", "fghij"], 1, ["bcde.", "ghij."]),
                            (["####"], 0, ["####"])]:
        given = list(image)
        got = call(names, "align", given, dx)
        if isinstance(got, tuple):
            got = list(got)
        if given != image:
            raise Fail(f"align({image}, {dx}) changed the list that it received. Return a NEW list: the program "
                       "still uses the observed image after the alignment.")
        if got == want:
            continue
        start = f"align({image}, {dx}) returned {show(got)}, expected {want}."
        if not isinstance(got, list) or not all(isinstance(r, str) for r in got):
            raise Fail(f"align returned {show(got)}. Return a list of strings, one per row.")
        if [len(r) for r in got] != [len(r) for r in image]:
            raise Fail(f"{start} The rows must keep their length: remove dx characters at the start and add dx "
                       "'.' at the end.")
        if got == ["." * dx + r[:len(r) - dx] for r in image]:
            raise Fail(f"{start} This shifts to the right. The observed image lies too far right: shift it LEFT.")
        raise Fail(f"{start} Each row: row[dx:] followed by dx '.' characters.")


def check_2(names):
    cases = [((["###", "#.#"], ["#..", "#.#"]), 2), ((["###", "#.#"], ["###", "###"]), 0),
             ((["#.#"], ["...", "###"]), 2), ((["##", "##"], ["..", ".."]), 4)]
    for (ref, obs), want in cases:
        got = call(names, "missing_pixels", list(ref), list(obs))
        if is_number(got) and got == want:
            continue
        start = f"missing_pixels({ref}, {obs}) returned {show(got)}, expected {want}."
        if not is_number(got):
            raise Fail(f"missing_pixels returned {show(got)}. Return a whole number.")
        diff = sum(1 for a, b in zip(ref, obs) for x, y in zip(a, b) if x != y)
        if got == diff and diff != want:
            raise Fail(f"{start} You counted every difference. Extra material in the observed image ('.' in the "
                       "reference, '#' observed) is not missing material. Count '#' in the reference AND '.' in "
                       "the observed image.")
        if got == sum(r.count(".") for r in obs[:len(ref)]):
            raise Fail(f"{start} You counted every '.' of the observed image, also the design holes and the area "
                       "outside the plate. Count only where the reference has '#'.")
        raise Fail(f"{start} Count the positions where the reference has '#' and the observed image has '.'.")


def check_3(names):
    for (px, mm), want in [((320, 0.1), 3.2), ((100, 0.1), 1.0), ((50, 0.2), 2.0), ((0, 0.1), 0.0)]:
        got = call(names, "area_mm2", px, mm)
        if close(got, want):
            continue
        start = f"area_mm2({px}, {show(mm)}) returned {show(got, want)}, expected {show(want, got)}."
        if not is_number(got):
            raise Fail(f"area_mm2 returned {show(got)}. Return one number in mm^2.")
        if close(got, px * mm):
            raise Fail(f"{start} One pixel is {show(mm)} mm wide AND {show(mm)} mm high. Its area is "
                       f"({show(mm)} mm)^2 = {show(mm * mm)} mm^2. Multiply by mm_per_pixel squared.")
        if px and close(got, px / mm ** 2):
            raise Fail(f"{start} Multiply by the pixel area; do not divide.")
        raise Fail(f"{start} A = pixels x mm_per_pixel^2.")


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

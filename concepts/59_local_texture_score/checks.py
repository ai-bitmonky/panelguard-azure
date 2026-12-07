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
TITLE = "Local texture score"
STEPS = [(1, 'patch_texture'), (2, 'cut'), (3, 'panel_texture')]
NEEDS = {3: [(1, "patch_texture"), (2, "cut")]}  # step -> earlier steps whose functions it may use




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
def _tex(patch):
    d = [abs(row[i + 1] - row[i]) for row in patch for i in range(len(row) - 1)]
    return sum(d) / len(d) / 10 if d else 0.0  # an empty patch (cut outside the image) scores 0


def _cut(image, top, left, size):
    return [row[left:left + size] for row in image[top:top + size]]


def _starts(length, patch, stride):
    s = list(range(0, length - patch + 1, stride))
    if s[-1] + patch < length:
        s.append(length - patch)
    return s


def check_1(names):
    for patch in ([[5, 5, 5, 5]], [[1, 9, 1, 9]], [[1, 9, 1, 9], [9, 1, 9, 1]], [[5, 6, 5], [5, 5, 5]],
                  [[2, 4, 7, 7], [0, 10, 0, 10]]):
        want = _tex(patch)
        got = call(names, "patch_texture", [list(r) for r in patch])
        if close(got, want):
            continue
        start = f"patch_texture({patch}) returned {show(got, want)}, expected {show(want, got)}."
        if not is_number(got):
            raise Fail(f"patch_texture returned {show(got)}. Return one number.")
        signed = [row[i + 1] - row[i] for row in patch for i in range(len(row) - 1)]
        if close(got, sum(signed) / len(signed) / 10):
            raise Fail(f"{start} The differences keep their sign, so +8 and -8 cancel out. Use the ABSOLUTE "
                       "difference |row[i + 1] - row[i]|.")
        if close(got, want * 10):
            raise Fail(f"{start} Divide the mean absolute difference by 10 (the brightness scale is 0-10).")
        n = sum(len(r) for r in patch)
        if close(got, sum(abs(x) for x in signed) / n / 10):
            raise Fail(f"{start} Divide by the number of neighbour PAIRS (len(row) - 1 per row), not by the "
                       "number of pixels.")
        if len(patch) > 1 and close(got, _tex([patch[0]])):
            raise Fail(f"{start} Use all rows of the patch, not only the first.")
        raise Fail(f"{start} T_patch = mean of |row[i + 1] - row[i]| over all neighbour pairs in all rows, / 10.")


def check_2(names):
    image = [[10 * r + c for c in range(6)] for r in range(5)]
    for (top, left, size) in [(0, 0, 2), (1, 2, 3), (3, 4, 2)]:
        want = _cut(image, top, left, size)
        got = call(names, "cut", [list(r) for r in image], top, left, size)
        if isinstance(got, list) and [list(r) for r in got] == want:
            continue
        start = f"cut(image, top={top}, left={left}, size={size}) returned {show(got)}, expected {want}."
        if not isinstance(got, list):
            raise Fail(f"cut returned {show(got)}. Return a list of rows.")
        if [list(r) for r in got] == _cut([list(x) for x in zip(*image)], left, top, size):
            raise Fail(f"{start} Rows and columns are swapped: top selects the rows, left selects the columns.")
        if len(got) != size or any(len(r) != size for r in got):
            raise Fail(f"{start} The patch must have {size} rows of {size} values. Slices end before the stop "
                       "index: use [top:top + size] and [left:left + size].")
        raise Fail(f"{start} Take the rows image[top:top + size], and from each row the values [left:left + size].")


def check_3(names):
    func = names.get("panel_texture")
    if callable(func) and hasattr(func, "__globals__"):
        func.__globals__.update(patch_texture=_tex, cut=_cut, patch_starts=_starts)  # test Step 3 only
    flat = [[5] * 8 for _ in range(8)]
    rough = [row[:] for row in flat]
    for r in range(4, 8):
        for c in range(4, 8):
            rough[r][c] = 1 if c % 2 == 0 else 9
    two = [row[:] for row in flat]
    for r in range(0, 4):
        two[r][0:4] = [5, 7, 5, 7]
    two[6][4:8] = [0, 10, 0, 10]
    wide = [[5] * 10 for _ in range(6)]  # 6 rows x 10 columns, rough 3 x 3 area in the lower right corner
    for r in range(3, 6):
        wide[r][7:10] = [2, 8, 2]
    for image, size, stride, want in [(wide, 3, 2, (0.6, (3, 7))), (rough, 4, 2, (0.8, (4, 4))),
                                      (flat, 4, 2, (0.0, (0, 0))), (two, 4, 4, (_tex(_cut(two, 4, 4, 4)), (4, 4)))]:
        got = call(names, "panel_texture", [list(r) for r in image], size, stride)
        ok = (isinstance(got, (tuple, list)) and len(got) == 2 and close(got[0], want[0])
              and tuple(got[1]) == want[1])
        if ok:
            continue
        start = f"panel_texture returned {show(got, want)}, expected {show(want, got)}."
        if not isinstance(got, (tuple, list)) or len(got) != 2:
            raise Fail(f"panel_texture returned {show(got)}. Return a pair: (T, (top, left)).")
        if is_number(got[0]) and close(got[0], want[0]):
            raise Fail(f"{start} T is right, but the position is not. Return (top, left) of the patch with the "
                       "largest score; on a tie, the first one (top to bottom, then left to right).")
        inner = [_tex(_cut(image, a, b, size)) for a in range(0, len(image) - size, stride)
                 for b in range(0, len(image[0]) - size, stride)]
        if is_number(got[0]) and inner and close(got[0], max(inner)):
            raise Fail(f"{start} The patches at the lower and right edges are missing. Use the given "
                       "patch_starts(length, size, stride) for the starts: it also places a last patch at the edge.")
        if is_number(got[0]) and len(image) != len(image[0]) and close(got[0], max(
                _tex(_cut(image, a, b, size)) for a in _starts(len(image[0]), size, stride)
                for b in _starts(len(image), size, stride))) and not close(got[0], want[0]):
            raise Fail(f"{start} Rows and columns are swapped: top goes over the rows, len(image), and left over the "
                       "columns, len(image[0]).")
        if size != 4 and is_number(got[0]) and close(got[0], max(
                _tex(_cut(image, a, b, 4)) for a in _starts(len(image), 4, 2) for b in _starts(len(image[0]), 4, 2))):
            raise Fail(f"{start} Use the parameters size and stride, not SIZE and STRIDE.")
        if is_number(got[0]) and close(got[0], _tex(image)):
            raise Fail(f"{start} This is one score for the whole image: the rough area is diluted. Score each "
                       "patch, and keep the LARGEST patch score.")
        avg = [_tex(_cut(image, t, l, size)) for t in _starts(len(image), size, stride)
               for l in _starts(len(image[0]), size, stride)]
        if is_number(got[0]) and close(got[0], sum(avg) / len(avg)):
            raise Fail(f"{start} This is the mean of the patch scores. T is the LARGEST patch score.")
        raise Fail(f"{start} For every top in patch_starts(rows, size, stride) and every left in "
                   "patch_starts(cols, size, stride): score cut(image, top, left, size); keep the largest.")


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

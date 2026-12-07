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
TITLE = "Crack length from a connected thin line"
STEPS = [(1, 'neighbours'), (2, 'line_sizes'), (3, 'crack_length_mm')]
NEEDS = {2: [(1, "neighbours")]}  # step -> earlier steps whose functions it may use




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
def _ref_neighbours(r, c, rows, cols):
    return [(r + a, c + b) for a in (-1, 0, 1) for b in (-1, 0, 1)
            if (a, b) != (0, 0) and 0 <= r + a < rows and 0 <= c + b < cols]


def _ref_sizes(mask):
    rows, cols = len(mask), len(mask[0])
    seen, sizes = set(), []
    for r in range(rows):
        for c in range(cols):
            if mask[r][c] == "#" and (r, c) not in seen:
                seen.add((r, c))
                todo, k = [(r, c)], 0
                while todo:
                    a, b = todo.pop()
                    k += 1
                    for x, y in _ref_neighbours(a, b, rows, cols):
                        if mask[x][y] == "#" and (x, y) not in seen:
                            seen.add((x, y))
                            todo.append((x, y))
                sizes.append(k)
    return sorted(sizes, reverse=True)


def check_1(names):
    for (r, c, rows, cols) in [(5, 5, 16, 64), (0, 0, 16, 64), (15, 63, 16, 64), (0, 10, 16, 64), (1, 1, 3, 3)]:
        want = _ref_neighbours(r, c, rows, cols)
        got = call(names, "neighbours", r, c, rows, cols)
        try:
            got_set = {tuple(x) for x in got}
        except TypeError:
            raise Fail(f"neighbours({r}, {c}, {rows}, {cols}) returned {show(got)}. Return a list of (row, col) pairs.")
        if got_set == set(want) and len(got) == len(want):
            continue
        start = f"neighbours({r}, {c}, {rows}, {cols}) returned {len(got)} positions, expected {len(want)}."
        four = {(r + a, c + b) for a, b in ((-1, 0), (1, 0), (0, -1), (0, 1)) if 0 <= r + a < rows and 0 <= c + b < cols}
        if got_set == four:
            raise Fail(f"{start} Only the 4 side neighbours. A thin crack often steps diagonally: the 4 corner "
                       "pixels are neighbours too (8-connected).")
        if (r, c) in got_set:
            raise Fail(f"{start} The pixel itself is in the list. Leave out (r, c).")
        if any(not (0 <= a < rows and 0 <= b < cols) for a, b in got_set):
            raise Fail(f"{start} Some positions are outside the image (a row or column below 0 or too large). "
                       "Keep only positions inside the image.")
        if len(got) != len(got_set):
            raise Fail(f"{start} A position appears twice.")
        raise Fail(f"{start} Return every (r + dr, c + dc) with dr and dc in -1, 0, 1, except (0, 0), "
                   "that lies inside the image.")


def check_2(names):
    func = names.get("line_sizes")
    if callable(func) and hasattr(func, "__globals__"):
        func.__globals__["neighbours"] = _ref_neighbours  # this check tests Step 2 only
    small = ["#..#", ".#.#", "...#", "##.."]
    for mask in (small, names.get("MASK") or small, ["....", "...."], ["#"]):
        want = _ref_sizes(mask)
        got = call(names, "line_sizes", list(mask))
        if isinstance(got, tuple):
            got = list(got)
        if got == want:
            continue
        start = f"line_sizes returned {show(got)}, expected {want}" + (f" for the mask {mask}." if len(mask) < 6 else " for MASK.")
        if not isinstance(got, list):
            raise Fail(f"line_sizes returned {show(got)}. Return a list of sizes.")
        if sorted(got, reverse=True) == want:
            raise Fail(f"{start} Sort the sizes from large to small.")
        if sum(got) > sum(want):
            raise Fail(f"{start} The sizes add up to more pixels than there are '#' pixels: some pixels are counted "
                       "twice. Mark a pixel as seen when you first add it.")
        if len(got) > len(want):
            raise Fail(f"{start} Too many lines: pixels that touch (also at a corner) belong to one line. "
                       "Use neighbours() to walk to every connected '#' pixel.")
        if got and len(got) == 1 and len(want) > 1:
            raise Fail(f"{start} Separate lines were joined. Only '#' pixels that touch belong to one line.")
        raise Fail(f"{start} For each '#' pixel not seen yet: start a new line, walk through neighbours to every "
                   "connected '#' pixel, count them.")


def check_3(names):
    for (sizes, mm), want in [(([80, 12, 1, 1, 1], 0.1), 8.0), (([12, 5], 0.2), 2.4), (([], 0.1), 0.0),
                              (([3], 0.05), 0.15)]:
        got = call(names, "crack_length_mm", list(sizes), mm)
        if close(got, want):
            continue
        start = f"crack_length_mm({sizes}, {show(mm)}) returned {show(got, want)}, expected {show(want, got)}."
        if not is_number(got):
            raise Fail(f"crack_length_mm returned {show(got)}. Return one number in mm.")
        if sizes and close(got, sum(sizes) * mm):
            raise Fail(f"{start} You added all lines. L is the LONGEST connected line only: the other lines are "
                       "separate marks or noise.")
        if sizes and close(got, max(sizes) * mm * mm):
            raise Fail(f"{start} A length uses mm per pixel once. mm squared is for an area.")
        if sizes and close(got, max(sizes) / mm):
            raise Fail(f"{start} Multiply the pixels by mm per pixel; do not divide.")
        raise Fail(f"{start} L = largest size x mm_per_pixel, and 0.0 for an empty list.")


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

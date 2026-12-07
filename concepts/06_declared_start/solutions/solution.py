"""The starting weight and bias are declared values: w = 0 still gets a gradient.

The record of a panel is fixed: its feature f is measured and its label y is recorded.
The weight w and the bias b are parameters: we declare their starting values, and training changes them.
The gradient of w for one record is g_w = (p - y) * f. In this program the formula is given.

Run the program:    python starter.py
Check your steps:   python checks.py
"""
import math

# Your prediction, before you write code: does w = 0 mean that training cannot begin? "yes" or "no".
MY_PREDICTION = ""

# ---- Given numbers -------------------------------------------------------------------
# The fixed training record of P101: readings (1, 3), so f = 2.0. Label 0 = accepted.
RECORD = {"panel": "P101", "f": 2.0, "y": 0}
# Two declared starting states (w, b).
STARTS = [(0.50, -1.25), (0.0, 0.0)]


# ---- Given functions (already written) -----------------------------------------------
def score(f, w, b):
    """Given: the score z = w * f + b."""
    return w * f + b


def probability(z):
    """Given: the probability p = 1 / (1 + exp(-z))."""
    return 1 / (1 + math.exp(-z))


# STEP 1 -------------------------------------------------------------------------------
def weight_gradient(p, y, f):
    """Return the gradient of w for one record: g_w = (p - y) * f."""
    return (p - y) * f  # the error of the probability, times the feature
# END STEP 1 ---------------------------------------------------------------------------


# STEP 2 -------------------------------------------------------------------------------
def start_report(record, w, b):
    """Return {"w", "b", "z", "p", "g_w"} for one declared start and the fixed record."""
    z = score(record["f"], w, b)  # the score of the fixed record
    p = probability(z)  # the probability that the panel is damaged
    g_w = weight_gradient(p, record["y"], record["f"])  # the gradient uses the feature f
    return {"w": w, "b": b, "z": z, "p": p, "g_w": g_w}
# END STEP 2 ---------------------------------------------------------------------------


# STEP 3 -------------------------------------------------------------------------------
def compare_starts(record, starts):
    """Return one start_report for each (w, b) pair in starts, in the same order."""
    return [start_report(record, w, b) for w, b in starts]  # same record, a different declared start each time
# END STEP 3 ---------------------------------------------------------------------------


# ---- Given program: uses your three functions ----------------------------------------
def main():
    f, y = RECORD["f"], RECORD["y"]
    print("Declared starting state")
    print(f"Fixed record {RECORD['panel']}: f = {f:.1f}, y = {y}")
    print()
    print("Part 1. The gradient formula with the numbers of the worked example")
    g = weight_gradient(0.50, y, f)  # Step 1
    print(f"g_w = (p - y) * f = (0.50 - {y}) * {f:.1f} = {g:.2f}")
    print()
    zero = start_report(RECORD, 0.0, 0.0)  # Step 2 (computed here: a missing Step 2 is named before Step 3)
    print("Part 2. Two declared starts, the same fixed record")
    print("start     w      b      z      p     g_w")
    for k, report in enumerate(compare_starts(RECORD, STARTS)):  # Steps 2 and 3
        print(f"{'AB'[k]}      {report['w']:5.2f}  {report['b']:5.2f}  {report['z']:5.2f}  {report['p']:5.3f}  "
              f"{report['g_w']:5.2f}")
    print()
    print(f"Your prediction: {MY_PREDICTION or '(not written)'}")
    print(f"Result: at w = 0 the gradient of w is {zero['g_w']:.2f}, so training "
          + ("can begin: the answer is no." if zero["g_w"] != 0 else "cannot begin: the answer is yes."))


if __name__ == "__main__":
    try:
        main()
    except NotImplementedError as missing:
        print()
        print(f"Stopped: {missing} is not written yet.")
        print("Write that step, then run:  python checks.py")

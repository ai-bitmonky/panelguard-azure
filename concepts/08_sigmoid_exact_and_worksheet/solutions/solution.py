"""The sigmoid turns a score into a probability: exact values and worksheet values.

p = 1 / (1 + exp(-z)) is the probability that the panel is damaged.
The program keeps the exact value. A worksheet computes the same p by hand and rounds
each arithmetic operation to 2 decimals, half up.

Run the program:    python starter.py
Check your steps:   python checks.py
"""
import math
from decimal import ROUND_HALF_UP, Decimal

# Your prediction, before you write code: "A", "B", "C" or "D" for the probability of P101 (z = -0.25).
#   A: about 0.44    B: 0.25    C: exactly 0.50    D: -0.25
MY_PREDICTION = ""

# ---- Given numbers -------------------------------------------------------------------
PANELS = [
    {"id": "P101", "readings": (1, 3)},
    {"id": "P102", "readings": (2, 4)},
    {"id": "P103", "readings": (3, 5)},
]
W = 0.50   # weight: the same for every panel
B = -1.25  # bias: the same for every panel


# ---- Given functions (already written) -----------------------------------------------
def feature(readings):
    """Given: the mean of the readings."""
    return sum(readings) / len(readings)


def score(f, w, b):
    """Given: the score z = w * f + b."""
    return w * f + b


def round2(x):
    """Given: round x to 2 decimals, half up (the worksheet rule)."""
    return float(Decimal(repr(x)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


# STEP 1 -------------------------------------------------------------------------------
def probability(z):
    """Return the probability p = 1 / (1 + exp(-z)), not rounded."""
    return 1 / (1 + math.exp(-z))  # the sigmoid: any score becomes a number between 0 and 1
# END STEP 1 ---------------------------------------------------------------------------


# STEP 2 -------------------------------------------------------------------------------
def worksheet(z):
    """Return (e, d, p) of the worksheet: each operation rounded to 2 decimals, half up."""
    e = round2(math.exp(-z))  # operation 1: exp(-z)
    d = round2(1 + e)  # operation 2: uses the rounded e
    p = round2(1 / d)  # operation 3: uses the rounded d
    return (e, d, p)
# END STEP 2 ---------------------------------------------------------------------------


# STEP 3 -------------------------------------------------------------------------------
def sigmoid_rows(panels, w, b):
    """Return one dict {"panel", "z", "p", "sheet_p"} per panel, in the order of panels."""
    rows = []
    for panel in panels:
        z = score(feature(panel["readings"]), w, b)  # the score of the panel
        rows.append({"panel": panel["id"], "z": z, "p": probability(z), "sheet_p": worksheet(z)[2]})
    return rows
# END STEP 3 ---------------------------------------------------------------------------


# ---- Given program: uses your three functions ----------------------------------------
def main():
    print("Sigmoid: score to probability")
    print(f"w = {W:.2f}   b = {B:.2f}")
    print()
    print(f"Part 1. The sigmoid at z = 0: p = {probability(0.0):.4f}")  # Step 1
    print()
    z101 = score(feature(PANELS[0]["readings"]), W, B)
    e, d, p = worksheet(z101)  # Step 2
    print(f"Part 2. Worksheet for P101 (z = {z101:.2f}), each operation rounded to 2 decimals")
    print(f"exp({-z101:.2f}) = {e:.2f}  ->  1 + {e:.2f} = {d:.2f}  ->  1 / {d:.2f} = {p:.2f}")
    print()
    print("Part 3. Exact and worksheet probability")
    print("panel      z   p exact   p worksheet")
    rows = sigmoid_rows(PANELS, W, B)  # Step 3
    for row in rows:
        print(f"{row['panel']}  {row['z']:5.2f}    {row['p']:.4f}          {row['sheet_p']:.2f}")
    print()
    print(f"Your prediction: {MY_PREDICTION or '(not written)'}")
    print(f"Result for P101: p = {rows[0]['p']:.4f} (worksheet {rows[0]['sheet_p']:.2f})")


if __name__ == "__main__":
    try:
        main()
    except NotImplementedError as missing:
        print()
        print(f"Stopped: {missing} is not written yet.")
        print("Write that step, then run:  python checks.py")

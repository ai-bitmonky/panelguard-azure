"""A probability describes a label: p for damaged, 1 - p for accepted.

p = 1 / (1 + exp(-z)) is the estimated probability that the panel's label is damaged (y = 1).
1 - p is the probability of the label accepted (y = 0).
p is not the size of the damage, and it is not the review decision.

Run the program:    python starter.py
Check your steps:   python checks.py
"""
import math

# Your prediction, before you write code: what does p = 0.68 mean? "A", "B", "C" or "D".
#   A: 68% of the surface is damaged.   B: the estimated probability of the label damaged.
#   C: the panel is sent for review.    D: the inspector is 68% sure.
MY_PREDICTION = ""

# ---- Given numbers -------------------------------------------------------------------
Z_PANEL = 0.75  # the score of P103 (w = 0.50, b = -1.25, f = 4)
TABLE_ZS = [-6, -3, -1, 0, 1, 3, 6]
SIDE_ZS = [-800, -3, 0, 3]


# ---- Given function (already written) ------------------------------------------------
def probability(z):
    """Given: p = 1 / (1 + exp(-z)), the probability of the label damaged."""
    return 1 / (1 + math.exp(-z))


# STEP 1 -------------------------------------------------------------------------------
def class_probabilities(z):
    """Return {"damaged": p, "accepted": 1 - p}."""
    p = probability(z)  # the sigmoid gives the probability of damaged (y = 1)
    return {"damaged": p, "accepted": 1 - p}  # accepted (y = 0) gets the rest
# END STEP 1 ---------------------------------------------------------------------------


# STEP 2 -------------------------------------------------------------------------------
def table_rows(zs):
    """Return [{"z", "p", "percent"}] for each score, not rounded."""
    rows = []
    for z in zs:
        p = probability(z)
        rows.append({"z": z, "p": p, "percent": 100 * p})  # percent probability = 100 * p
    return rows
# END STEP 2 ---------------------------------------------------------------------------


# STEP 3 -------------------------------------------------------------------------------
def side_of_half(z):
    """Return "below 0.50", "at 0.50" or "above 0.50" from the sign of z only."""
    if z < 0:
        return "below 0.50"  # a negative score gives p < 0.50
    if z == 0:
        return "at 0.50"  # exp(0) = 1, so p = 1 / 2
    return "above 0.50"  # a positive score gives p > 0.50
# END STEP 3 ---------------------------------------------------------------------------


# ---- Given program: uses your three functions ----------------------------------------
def main():
    print("A probability describes a label")
    print()
    both = class_probabilities(Z_PANEL)  # Step 1
    print(f"Part 1. P103, z = {Z_PANEL:.2f}")
    print(f"damaged  (y = 1): {both['damaged']:.4f}")
    print(f"accepted (y = 0): {both['accepted']:.4f}")
    print(f"sum: {both['damaged'] + both['accepted']:.4f}")
    print()
    print("Part 2. The sigmoid table")
    print("   z       p   percent")
    for row in table_rows(TABLE_ZS):  # Step 2
        print(f"{row['z']:4}  {row['p']:.4f}   {row['percent']:6.2f}%")
    print()
    print("Part 3. The side of 0.50 from the sign of z")
    for z in SIDE_ZS:
        print(f"z = {z:5}: p is {side_of_half(z)}")  # Step 3
    print()
    print(f"Your prediction: {MY_PREDICTION or '(not written)'}")
    print(f"Result: B. damaged {both['damaged']:.2f}, accepted {both['accepted']:.2f}.")


if __name__ == "__main__":
    try:
        main()
    except NotImplementedError as missing:
        print()
        print(f"Stopped: {missing} is not written yet.")
        print("Write that step, then run:  python checks.py")

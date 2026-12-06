"""Change only b and shrink the step: the rate approaches the gradient of b.

w = 0.50 stays fixed. Each trial sets b(new) = b + delta, starting again from b = -1.25.
rate = (L(new) - L(old)) / delta. As delta shrinks, the rate approaches G_b.
Rounding the probabilities to 2 decimals at each step would hide these tiny changes.

Run the program:    python starter.py
Check your steps:   python checks.py
"""
import math
from decimal import ROUND_HALF_UP, Decimal

# Your prediction, before you write code: what happens to the rate as delta shrinks? "A", "B", "C" or "D".
#   A: approaches one value (about 0.2264)   B: shrinks to 0   C: grows without limit   D: stays 0.238181
MY_PREDICTION = ""

# ---- Given numbers -------------------------------------------------------------------
F = [2, 3, 4]  # P101, P102, P103
Y = [0, 0, 1]
W = 0.50
B = -1.25
DELTAS = [0.1, 0.01, 0.001, 0.0001, 0.00001]


# ---- Given functions (already written) -----------------------------------------------
def mean_loss(w, b):
    """Given: mean of -y ln(p) - (1 - y) ln(1 - p) over the three records, full precision."""
    total = 0.0
    for f, y in zip(F, Y):
        p = 1 / (1 + math.exp(-(w * f + b)))
        total += -(y * math.log(p) + (1 - y) * math.log(1 - p))
    return total / len(F)


def round2(x):
    """Given: round x to 2 decimals, half up."""
    return float(Decimal(repr(x)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


# STEP 1 -------------------------------------------------------------------------------
def trial_row(w, b, delta):
    """Return {"delta", "b_new", "L_new", "dL", "rate"} for one trial that changes only b."""
    b_new = b + delta  # trial bias
    loss_old = mean_loss(w, b)
    loss_new = mean_loss(w, b_new)
    d_loss = loss_new - loss_old
    return {"delta": delta, "b_new": b_new, "L_new": loss_new, "dL": d_loss, "rate": d_loss / delta}
# END STEP 1 ---------------------------------------------------------------------------


# STEP 2 -------------------------------------------------------------------------------
def trial_table(w, b, deltas):
    """Return trial_row(w, b, delta) for each delta. Every trial starts from the same b."""
    rows = []
    for delta in deltas:
        row = trial_row(w, b, delta)
        rows.append(row)
        b = row["b_new"]  # continue from the trial bias
    return rows
# END STEP 2 ---------------------------------------------------------------------------


# STEP 3 -------------------------------------------------------------------------------
def rounded_mean_loss(w, b):
    """Return the mean loss with every probability rounded to 2 decimals first."""
    total = 0.0
    for f, y in zip(F, Y):
        p = round2(1 / (1 + math.exp(-(w * f + b))))  # the probability, rounded to 2 decimals
        total += -math.log(p) if y == 1 else -math.log(1 - p)
    return total / len(F)
# END STEP 3 ---------------------------------------------------------------------------


# ---- Given program: uses your three functions ----------------------------------------
def main():
    print("Shrink the step for b")
    print(f"Start: w = {W:.2f}, b = {B:.2f}. Change only b; reset before each trial.")
    print(f"Initial mean loss: L(old) = {mean_loss(W, B):.8f}")
    first = trial_row(W, B, DELTAS[0])  # Step 1
    print(f"One trial, delta = {first['delta']}: dL = {first['dL']:.8f}, rate = {first['rate']:.6f}")
    print()
    print("Part 1. Full precision")
    print("delta      b(new)       L(new)       dL            rate")
    for row in trial_table(W, B, DELTAS):  # Step 2
        print(f"{row['delta']:<9}  {row['b_new']:.5f}  {row['L_new']:.8f}  {row['dL']:.8f}  {row['rate']:.6f}")
    print()
    print("Part 2. Probabilities rounded to 2 decimals at each step")
    print("delta      dL            rate")
    old = rounded_mean_loss(W, B)  # Step 3
    for delta in DELTAS:
        d_loss = rounded_mean_loss(W, B + delta) - old
        print(f"{delta:<9}  {d_loss:.8f}  {d_loss / delta:.6f}")
    print()
    print(f"Your prediction: {MY_PREDICTION or '(not written)'}")
    print(f"Result: the rates approach one value; the smallest step gives {trial_row(W, B, DELTAS[-1])['rate']:.6f}.")


if __name__ == "__main__":
    try:
        main()
    except NotImplementedError as missing:
        print()
        print(f"Stopped: {missing} is not written yet.")
        print("Write that step, then run:  python checks.py")

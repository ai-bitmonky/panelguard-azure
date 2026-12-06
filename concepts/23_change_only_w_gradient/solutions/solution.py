"""Change only w: estimate the gradient of the loss with small trials.

Each trial adds a small amount delta to the weight w and keeps the bias b the same.
The change of the mean loss, divided by delta, estimates the slope of the loss in w.
Every trial starts again from the same w.

Run the program:    python starter.py
Check your steps:   python checks.py
"""
import math

# Your prediction, before you write code: "about 0.53", "about 0.43", "0" or "grows".
MY_PREDICTION = ""

# ---- Given numbers -------------------------------------------------------------------
# Each panel: two brightness readings and the inspector label (1 = damaged, 0 = accepted).
PANELS = [
    {"id": "P101", "readings": (1, 3), "label": 0},
    {"id": "P102", "readings": (2, 4), "label": 0},
    {"id": "P103", "readings": (3, 5), "label": 1},
]
W = 0.50   # the weight at the start of every trial
B = -1.25  # the bias: it does not change in this card
DELTAS = [0.1, 0.01, 0.001, 0.0001, 0.00001]  # the trial changes of w, from large to small
ROUND_P_TO = None  # None: keep p at full precision. A number n: round p to n decimals.


# ---- Given (you built these in earlier cards) ------------------------------------------
def mean_loss(w, b):
    """Return the mean binary cross-entropy loss of the three panels for this w and b."""
    total = 0.0
    for panel in PANELS:
        f = sum(panel["readings"]) / len(panel["readings"])  # feature: mean of the readings
        p = 1 / (1 + math.exp(-(w * f + b)))  # probability of damage from the score z = w * f + b
        if ROUND_P_TO is not None:
            p = round(p, ROUND_P_TO)  # only when ROUND_P_TO is set: round p
        q = p if panel["label"] == 1 else 1 - p  # probability of the recorded label
        total += -math.log(q)  # loss of this panel
    return total / len(PANELS)  # mean over the panels


# STEP 1 -------------------------------------------------------------------------------
def loss_change(w, b, delta):
    """Return L(w + delta, b) - L(w, b): the change of the mean loss when only w changes."""
    new = mean_loss(w + delta, b)  # the trial: w changes by delta, b stays the same
    old = mean_loss(w, b)  # the loss before the trial
    return new - old  # new minus old
# END STEP 1 ---------------------------------------------------------------------------


# STEP 2 -------------------------------------------------------------------------------
def slope_estimate(w, b, delta):
    """Return the slope estimate (L(w + delta, b) - L(w, b)) / delta."""
    return loss_change(w, b, delta) / delta  # change of the loss for each unit of change in w
# END STEP 2 ---------------------------------------------------------------------------


# STEP 3 -------------------------------------------------------------------------------
def trial_table(w, b, deltas):
    """Return one row (delta, w_new, L_new, dL, slope) per delta. Every trial starts from the same w."""
    rows = []
    for delta in deltas:
        w_new = w + delta  # every trial starts from the same w: w itself never changes here
        rows.append((delta, w_new, mean_loss(w_new, b), loss_change(w, b, delta), slope_estimate(w, b, delta)))
    return rows
# END STEP 3 ---------------------------------------------------------------------------


# ---- Given program: uses your three functions ----------------------------------------
def main():
    print("Change only w: estimate its gradient")
    print(f"w = {W:.2f}   b = {B:.2f}   L(old) = {mean_loss(W, B):.8f}   (mean loss of P101, P102, P103)")
    print()
    first = DELTAS[0]
    dl = loss_change(W, B, first)  # Step 1
    slope = slope_estimate(W, B, first)  # Step 2
    print(f"First trial: w = {W:.2f} + {first:g}. dL = {dl:.8f}. dL/delta = {slope:.6f}.")
    print()
    print("All trials, each from w = 0.50:")
    print("   delta    w (new)     L (new)          dL   dL/delta")
    rows = trial_table(W, B, DELTAS)  # Step 3 (uses Steps 1 and 2)
    for delta, w_new, l_new, dl, slope in rows:
        print(f"{delta:>8g}  {w_new:9.5f}  {l_new:10.8f}  {dl:10.8f}  {slope:9.6f}")
    print()
    print(f"Each trial starts again from w = {W:.2f}. b stays {B:.2f}.")
    print(f"The estimate with the smallest delta: {rows[-1][4]:.6f}. The gradient G_w is about 0.426297.")
    print()
    print(f"Your prediction: {MY_PREDICTION or '(not written)'}")
    print(f"Result: dL/delta is {rows[0][4]:.2f} for the largest delta and {rows[-1][4]:.2f} for the smallest delta.")


if __name__ == "__main__":
    try:
        main()
    except NotImplementedError as missing:
        print()
        print(f"Stopped: {missing} is not written yet.")
        print("Write that step, then run:  python checks.py")

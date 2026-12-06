"""A new forward pass after the update: the worksheet lane at w = 0.28, b = -1.37.

The readings and the labels stay the same. Only the model state w, b has changed.
The worksheet rounds every arithmetic operation to 2 decimals, half up.

Run the program:    python starter.py
Check your steps:   python checks.py
"""
import math
from decimal import Decimal, ROUND_HALF_UP

# Your prediction, before you write code: "lower", "the same" or "higher" (mean loss compared with 0.60).
MY_PREDICTION = ""

# ---- Given numbers -------------------------------------------------------------------
PANELS = [
    {"id": "P101", "readings": (1, 3), "label": 0},
    {"id": "P102", "readings": (2, 4), "label": 0},
    {"id": "P103", "readings": (3, 5), "label": 1},
]
W, B = 0.28, -1.37  # model state after the update (worksheet lane)
OLD_MEAN_LOSS = 0.60  # mean loss before the update, at w = 0.50, b = -1.25


# ---- Given (you built this in an earlier card) -----------------------------------------
def round_half_up(x):
    """Return x rounded to 2 decimals; a midpoint goes away from zero (0.215 -> 0.22, -0.085 -> -0.09)."""
    return float(Decimal(str(x)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


# STEP 1 -------------------------------------------------------------------------------
def ws_score(w, b, f):
    """Worksheet score: weighted feature = round(w * f), then z = round(weighted feature + b)."""
    weighted = round_half_up(w * f)  # operation 1: the weighted feature, for example 0.28 x 2 = 0.56
    return round_half_up(weighted + b)  # operation 2: add the bias, for example 0.56 - 1.37 = -0.81
# END STEP 1 ---------------------------------------------------------------------------


# STEP 2 -------------------------------------------------------------------------------
def ws_probability(z):
    """Worksheet sigmoid: e = round(exp(-z)), d = round(1 + e), p = round(1 / d)."""
    e = round_half_up(math.exp(-z))  # exp(0.81) = 2.2479 -> 2.25
    d = round_half_up(1 + e)  # 1 + 2.25 = 3.25
    return round_half_up(1 / d)  # 1 / 3.25 = 0.3077 -> 0.31
# END STEP 2 ---------------------------------------------------------------------------


# STEP 3 -------------------------------------------------------------------------------
def ws_loss(p, y):
    """Worksheet loss: q = p if y == 1, else round(1 - p); return round(-ln(q))."""
    q = p if y == 1 else round_half_up(1 - p)  # probability of the recorded label
    return round_half_up(-math.log(q))  # loss of this panel
# END STEP 3 ---------------------------------------------------------------------------


# ---- Given program: uses your three functions ----------------------------------------
def main():
    print("A new forward pass after the update (worksheet lane)")
    print(f"model state: w = {W:.2f}, b = {B:.2f}   readings and labels are unchanged")
    print()
    print("panel  readings  y    f  w x f      z  exp(-z)      p     q   loss")
    total = 0.0
    for panel in PANELS:
        f = sum(panel["readings"]) / len(panel["readings"])
        z = ws_score(W, B, f)  # Step 1
        p = ws_probability(z)  # Step 2
        loss = ws_loss(p, panel["label"])  # Step 3
        q = p if panel["label"] == 1 else round_half_up(1 - p)
        total = round_half_up(total + loss)
        print(f"{panel['id']}   {str(panel['readings']):<8}  {panel['label']}  {f:3.0f}  {round_half_up(W * f):5.2f}  "
              f"{z:5.2f}  {round_half_up(math.exp(-z)):7.2f}  {p:5.2f}  {q:4.2f}  {loss:5.2f}")
    mean = round_half_up(total / len(PANELS))
    print()
    print(f"sum of losses = {total:.2f}   mean = {total:.2f} / {len(PANELS)} = {mean:.2f}")
    print(f"mean loss before the update = {OLD_MEAN_LOSS:.2f}")
    print()
    print(f"Your prediction: {MY_PREDICTION or '(not written)'}")
    print(f"Result: the mean loss went from {OLD_MEAN_LOSS:.2f} to {mean:.2f}.")


if __name__ == "__main__":
    try:
        main()
    except NotImplementedError as missing:
        print()
        print(f"Stopped: {missing} is not written yet.")
        print("Write that step, then run:  python checks.py")

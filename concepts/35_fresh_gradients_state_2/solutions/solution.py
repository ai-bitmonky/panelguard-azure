"""Fresh gradients at State 1, then the update to State 2.

State 1: w = 0.28, b = -1.37 (after the first update).
The gradients are computed again from the probabilities of State 1. Then one update gives State 2.
The worksheet rounds every arithmetic operation to 2 decimals, half up.

Run the program:    python starter.py
Check your steps:   python checks.py
"""
import math
from decimal import Decimal, ROUND_HALF_UP

# Your prediction, before you write code: "larger", "smaller" or "the same" (new w compared with 0.28).
MY_PREDICTION = ""

# ---- Given numbers -------------------------------------------------------------------
PANELS = [
    {"id": "P101", "readings": (1, 3), "label": 0},
    {"id": "P102", "readings": (2, 4), "label": 0},
    {"id": "P103", "readings": (3, 5), "label": 1},
]
W, B = 0.28, -1.37  # State 1: the model after the first update
ETA = 0.50          # learning rate


# ---- Given (you built these in earlier cards) ------------------------------------------
def round_half_up(x):
    """Return x rounded to 2 decimals; a midpoint goes away from zero (0.215 -> 0.22, -0.085 -> -0.09)."""
    return float(Decimal(str(x)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def ws_probability_of(panel, w, b):
    """Worksheet forward pass of one panel: f, then z, then p (every operation rounded)."""
    f = sum(panel["readings"]) / len(panel["readings"])
    z = round_half_up(round_half_up(w * f) + b)
    e = round_half_up(math.exp(-z))
    return f, round_half_up(1 / round_half_up(1 + e))


# STEP 1 -------------------------------------------------------------------------------
def ws_contributions(p, y, f):
    """Return (g_w, g_b) of one panel: g_z = round(p - y), g_w = round(g_z * f), g_b = g_z."""
    g_z = round_half_up(p - y)  # score gradient: subtract the label
    return (round_half_up(g_z * f), g_z)  # weight path: times f; bias path: times 1
# END STEP 1 ---------------------------------------------------------------------------


# STEP 2 -------------------------------------------------------------------------------
def ws_mean(values):
    """Return round(round(sum of the values) / number of values)."""
    total = round_half_up(sum(values))  # the sum, rounded: 0.62 + 1.11 - 2.24 = -0.51
    return round_half_up(total / len(values))  # the mean, rounded: -0.51 / 3 = -0.17
# END STEP 2 ---------------------------------------------------------------------------


# STEP 3 -------------------------------------------------------------------------------
def ws_step(old, grad, eta):
    """Return round(old - step) with step = round(eta * grad). A negative grad makes the value larger."""
    step = round_half_up(eta * grad)  # 0.50 x (-0.17) = -0.085 -> -0.09
    return round_half_up(old - step)  # 0.28 - (-0.09) = 0.37
# END STEP 3 ---------------------------------------------------------------------------


# ---- Given program: uses your three functions ----------------------------------------
def main():
    print("Fresh gradients at State 1, then the update to State 2")
    print(f"State 1: w = {W:.2f}, b = {B:.2f}   learning rate eta = {ETA:.2f}")
    print()
    print("panel    f     p  y  p - y    g_w    g_b")
    gws, gbs = [], []
    for panel in PANELS:
        f, p = ws_probability_of(panel, W, B)  # fresh p from State 1
        g_w, g_b = ws_contributions(p, panel["label"], f)  # Step 1
        gws.append(g_w)
        gbs.append(g_b)
        print(f"{panel['id']}   {f:3.0f}  {p:4.2f}  {panel['label']}  {g_b:5.2f}  {g_w:5.2f}  {g_b:5.2f}")
    big_w, big_b = ws_mean(gws), ws_mean(gbs)  # Step 2
    print(f"G_w = {round_half_up(sum(gws)):.2f} / {len(gws)} = {big_w:.2f}     G_b = {round_half_up(sum(gbs)):.2f} / {len(gbs)} = {big_b:.2f}")
    print()
    new_w, new_b = ws_step(W, big_w, ETA), ws_step(B, big_b, ETA)  # Step 3
    for name, old, grad, new in (("w", W, big_w, new_w), ("b", B, big_b, new_b)):
        step = round_half_up(ETA * grad)
        print(f"{name}: step = {ETA:.2f} x ({grad:.2f}) = {step:.2f}   new = {old:.2f} - ({step:.2f}) = {new:.2f}")
    print()
    print(f"State 2: w = {new_w:.2f}, b = {new_b:.2f}")
    print(f"Your prediction: {MY_PREDICTION or '(not written)'}")
    print(f"Result: w went from {W:.2f} to {new_w:.2f}.")


if __name__ == "__main__":
    try:
        main()
    except NotImplementedError as missing:
        print()
        print(f"Stopped: {missing} is not written yet.")
        print("Write that step, then run:  python checks.py")

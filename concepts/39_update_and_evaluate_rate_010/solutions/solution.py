"""One update with learning rate 0.10, then evaluate the new model.

Old model: w = 0.50, b = -1.25, gradients from the old state G_w = 0.43, G_b = 0.23.
The update gives a new state. A forward pass at the new state evaluates it.
The worksheet rounds every arithmetic operation to 2 decimals, half up.

Run the program:    python starter.py
Check your steps:   python checks.py
"""
import math
from decimal import Decimal, ROUND_HALF_UP

# Your prediction, before you write code: "0.58", "0.55", "0.60" or "0.62" (new mean loss).
MY_PREDICTION = ""

# ---- Given numbers -------------------------------------------------------------------
PANELS = [
    {"id": "P101", "readings": (1, 3), "label": 0},
    {"id": "P102", "readings": (2, 4), "label": 0},
    {"id": "P103", "readings": (3, 5), "label": 1},
]
W0, B0 = 0.50, -1.25   # old model
G_W, G_B = 0.43, 0.23  # gradients from the old state (worksheet)
OLD_MEAN_LOSS = 0.60   # worksheet mean loss of the old model
ETA = 0.10             # learning rate of this candidate


# ---- Given (you built these in earlier cards) ------------------------------------------
def round_half_up(x):
    """Return x rounded to 2 decimals; a midpoint goes away from zero."""
    return float(Decimal(str(x)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def ws_panel(panel, w, b):
    """Worksheet forward pass of one panel: return (f, p, loss)."""
    f = sum(panel["readings"]) / len(panel["readings"])
    z = round_half_up(round_half_up(w * f) + b)
    p = round_half_up(1 / round_half_up(1 + round_half_up(math.exp(-z))))
    q = p if panel["label"] == 1 else round_half_up(1 - p)
    return f, p, round_half_up(-math.log(q))


def ws_mean(values):
    """Return round(round(sum of the values) / number of values)."""
    return round_half_up(round_half_up(sum(values)) / len(values))


def ws_step(old, grad, eta):
    """Return round(old - step) with step = round(eta * grad)."""
    return round_half_up(old - round_half_up(eta * grad))


# STEP 1 -------------------------------------------------------------------------------
def first_update(w, b, g_w, g_b, eta):
    """Return the new state (w_new, b_new): ws_step for w with g_w and for b with g_b."""
    return (ws_step(w, g_w, eta), ws_step(b, g_b, eta))  # both from the same old-state gradients
# END STEP 1 ---------------------------------------------------------------------------


# STEP 2 -------------------------------------------------------------------------------
def evaluate(w, b):
    """Return (losses, mean): the worksheet loss of every panel at (w, b), and ws_mean of these losses."""
    losses = [ws_panel(panel, w, b)[2] for panel in PANELS]  # a new forward pass at this state
    return (losses, ws_mean(losses))
# END STEP 2 ---------------------------------------------------------------------------


# STEP 3 -------------------------------------------------------------------------------
def improvement(old_mean, new_mean):
    """Return round(old_mean - new_mean). Positive: the update lowered the mean loss."""
    return round_half_up(old_mean - new_mean)  # old minus new
# END STEP 3 ---------------------------------------------------------------------------


# ---- Given program: uses your three functions ----------------------------------------
def main():
    print(f"One update with learning rate {ETA:.2f}, then evaluate (worksheet lane)")
    print(f"old model: w = {W0:.2f}, b = {B0:.2f}   G_w = {G_W:.2f}, G_b = {G_B:.2f}   old mean loss = {OLD_MEAN_LOSS:.2f}")
    print()
    w, b = first_update(W0, B0, G_W, G_B, ETA)  # Step 1
    for name, old, g, new in (("w", W0, G_W, w), ("b", B0, G_B, b)):
        print(f"Step 1  {name}: step = {ETA:.2f} x {g:.2f} = {ETA * g:.3f} -> {round_half_up(ETA * g):.2f}   "
              f"{name}_new = {old:.2f} - {round_half_up(ETA * g):.2f} = {new:.2f}")
    print()
    losses, mean = evaluate(w, b)  # Step 2
    print(f"Step 2  forward pass at w = {w:.2f}, b = {b:.2f}")
    for panel, loss in zip(PANELS, losses):
        f, p, _ = ws_panel(panel, w, b)
        print(f"        {panel['id']}  f = {f:.0f}  p = {p:.2f}  y = {panel['label']}  loss = {loss:.2f}")
    print(f"        sum = {round_half_up(sum(losses)):.2f}   mean = {mean:.2f}")
    print()
    print(f"Step 3  improvement = {OLD_MEAN_LOSS:.2f} - {mean:.2f} = {improvement(OLD_MEAN_LOSS, mean):.2f}")
    print()
    print(f"Your prediction: {MY_PREDICTION or '(not written)'}")
    print(f"Result: new state w = {w:.2f}, b = {b:.2f}; new mean loss {mean:.2f}.")


if __name__ == "__main__":
    try:
        main()
    except NotImplementedError as missing:
        print()
        print(f"Stopped: {missing} is not written yet.")
        print("Write that step, then run:  python checks.py")

"""Compare learning rates: every candidate restarts from the same model.

The learning rate alpha sets the size of the step: new = old - alpha * G.
Each candidate rate takes one full-precision step from the same initial model.
Then we see which steps lowered the training loss.

Run the program:    python starter.py
Check your steps:   python checks.py
"""
import math

# Your prediction, before you write code: "0.10", "0.50" or "5.00" (lowest training loss after one step).
MY_PREDICTION = ""

# ---- Given numbers -------------------------------------------------------------------
PANELS = [
    {"id": "P101", "readings": (1, 3), "label": 0},
    {"id": "P102", "readings": (2, 4), "label": 0},
    {"id": "P103", "readings": (3, 5), "label": 1},
]
W0, B0 = 0.50, -1.25          # the initial model: every candidate starts here
RATES = [0.10, 0.50, 5.00]    # candidate learning rates


# ---- Given (you built these in earlier cards) ------------------------------------------
def mean_loss(w, b):
    """Return the full-precision mean training loss of the three panels at (w, b)."""
    total = 0.0
    for panel in PANELS:
        f = sum(panel["readings"]) / len(panel["readings"])
        p = 1 / (1 + math.exp(-(w * f + b)))
        total += -math.log(p if panel["label"] == 1 else 1 - p)
    return total / len(PANELS)


def batch_gradients(w, b):
    """Return (G_w, G_b) at (w, b), full precision."""
    g_w = g_b = 0.0
    for panel in PANELS:
        f = sum(panel["readings"]) / len(panel["readings"])
        g_z = 1 / (1 + math.exp(-(w * f + b))) - panel["label"]
        g_w += g_z * f
        g_b += g_z
    return g_w / len(PANELS), g_b / len(PANELS)


# STEP 1 -------------------------------------------------------------------------------
def one_step(w, b, alpha):
    """Return (w_new, b_new) after one full-precision update with learning rate alpha."""
    g_w, g_b = batch_gradients(w, b)  # gradients at this model
    return (w - alpha * g_w, b - alpha * g_b)  # one step against the gradient, not rounded
# END STEP 1 ---------------------------------------------------------------------------


# STEP 2 -------------------------------------------------------------------------------
def compare_rates(w, b, rates):
    """Return one row (alpha, w_new, b_new, loss_new) per rate. Every candidate starts from the same (w, b)."""
    rows = []
    for alpha in rates:
        w_new, b_new = one_step(w, b, alpha)  # restart from the same initial model for every rate
        rows.append((alpha, w_new, b_new, mean_loss(w_new, b_new)))
    return rows
# END STEP 2 ---------------------------------------------------------------------------


# STEP 3 -------------------------------------------------------------------------------
def verdict(start_loss, new_loss):
    """Return "LOWER" when new_loss < start_loss, "WORSE" when it is higher, "SAME" when equal."""
    if new_loss < start_loss:
        return "LOWER"  # this step lowered the training loss
    if new_loss > start_loss:
        return "WORSE"  # this step made the training loss worse
    return "SAME"
# END STEP 3 ---------------------------------------------------------------------------


# ---- Given program: uses your three functions ----------------------------------------
def main():
    start = mean_loss(W0, B0)
    g_w, g_b = batch_gradients(W0, B0)
    print("Compare learning rates: one step from the same initial model")
    print(f"initial model: w = {W0:.2f}, b = {B0:.2f}   J = {start:.6f}   G_w = {g_w:.6f}, G_b = {g_b:.6f}")
    print()
    w1, b1 = one_step(W0, B0, RATES[0])  # Step 1
    print(f"Step 1  alpha = {RATES[0]:.2f}: w = {w1:.6f}, b = {b1:.6f}")
    print()
    print("Step 2 and 3")
    print("alpha          w          b   training loss   after this one step")
    for alpha, w_new, b_new, loss in compare_rates(W0, B0, RATES):  # Step 2
        print(f"{alpha:5.2f}  {w_new:9.6f}  {b_new:9.6f}  {loss:14.6f}   {verdict(start, loss)}")  # Step 3
    print()
    print("These are training losses after one step, not validation or test results.")
    print(f"Your prediction: {MY_PREDICTION or '(not written)'}")


if __name__ == "__main__":
    try:
        main()
    except NotImplementedError as missing:
        print()
        print(f"Stopped: {missing} is not written yet.")
        print("Write that step, then run:  python checks.py")

"""Two local slopes: how p changes the loss, and how the score changes p.

One damaged panel (inspector label y = 1) has the damage probability p = 0.68.
Its loss is L = -ln(p). The probability comes from the score z: p = 1 / (1 + exp(-z)).
You compute the two local slopes dL/dp and dp/dz, and use them to predict small changes.

Run the program:    python starter.py
Check your steps:   python checks.py
"""
import math

# Your prediction, before you write code: "increases", "decreases" or "stays".
MY_PREDICTION = ""

# ---- Given numbers -------------------------------------------------------------------
P = 0.68      # damage probability of the damaged panel (label y = 1)
DZ = 0.001    # a small increase of the score z
DP = 0.001    # a small increase of the probability p


# STEP 1 -------------------------------------------------------------------------------
def loss_slope(p):
    """Return dL/dp for the loss L = -ln(p) of a damaged panel: -1 / p."""
    return -1.0 / p  # d/dp of -ln(p)
# END STEP 1 ---------------------------------------------------------------------------


# STEP 2 -------------------------------------------------------------------------------
def sigmoid_slope(p):
    """Return dp/dz of the sigmoid, computed from the probability p: p * (1 - p)."""
    s = 1 / (1 + math.exp(-p))  # sigmoid
    return s * (1 - s)  # derivative of the sigmoid
# END STEP 2 ---------------------------------------------------------------------------


# STEP 3 -------------------------------------------------------------------------------
def approx_change(slope, dx):
    """Return the predicted change of a result for a small change dx of its input: slope * dx."""
    delta = slope * dx  # linear approximation
    return delta
# END STEP 3 ---------------------------------------------------------------------------


# ---- Given program: uses your three functions ----------------------------------------
def exact_p_change(p, dz):
    """The exact change of p when the score rises by dz (for the comparison)."""
    z = math.log(p / (1 - p))  # the score that gives this p
    return 1 / (1 + math.exp(-(z + dz))) - p


def main():
    print("Two local slopes for one damaged panel (y = 1)")
    print(f"p = {P:.2f}   loss L = -ln(p) = {-math.log(P):.6f}")
    print()
    dl_dp = loss_slope(P)  # Step 1
    print(f"Step 1  dL/dp = -1/p      = {dl_dp:.4f}")
    dp_dz = sigmoid_slope(P)  # Step 2
    print(f"Step 2  dp/dz = p(1 - p)  = {dp_dz:.4f}")
    print()
    print("Step 3  small changes: predicted with the slope, and exact")
    dp_pred = approx_change(dp_dz, DZ)  # Step 3
    print(f"  score rises by dz = {DZ:g}:  dp about {dp_dz:.4f} x {DZ:g} = {dp_pred:.8f}   exact: {exact_p_change(P, DZ):.8f}")
    dl_pred = approx_change(dl_dp, DP)  # Step 3
    dl_exact = -math.log(P + DP) + math.log(P)
    print(f"  p rises by dp = {DP:g}:      dL about {dl_dp:.4f} x {DP:g} = {dl_pred:.8f}  exact: {dl_exact:.8f}")
    print()
    word = "decreases" if dl_pred < 0 else "increases"
    print(f"Your prediction: {MY_PREDICTION or '(not written)'}")
    print(f"Result: when p rises a little from {P:.2f}, the loss {word} (dL/dp = {dl_dp:.4f}).")


if __name__ == "__main__":
    try:
        main()
    except NotImplementedError as missing:
        print()
        print(f"Stopped: {missing} is not written yet.")
        print("Write that step, then run:  python checks.py")

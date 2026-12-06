"""Chain rule: multiply the two local slopes to get dL/dz.

One damaged panel (inspector label y = 1) has the damage probability p = 0.68.
A small increase of the score z changes p, and the change of p changes the loss L = -ln(p).
The slope of the loss with respect to z is the product of the two local slopes.

Run the program:    python starter.py
Check your steps:   python checks.py
"""
import math

# Your prediction, before you write code: "up 0.0002", "down 0.0003", "down 0.0015" or "no change".
MY_PREDICTION = ""

# ---- Given numbers -------------------------------------------------------------------
P = 0.68     # damage probability of the damaged panel (label y = 1)
DZ = 0.001   # a small increase of the score z


# ---- Given (you built these in an earlier card) ----------------------------------------
def loss_slope(p):
    """Return dL/dp for the loss L = -ln(p) of a damaged panel: -1 / p."""
    return -1 / p


def sigmoid_slope(p):
    """Return dp/dz of the sigmoid, computed from the probability p: p * (1 - p)."""
    return p * (1 - p)


# STEP 1 -------------------------------------------------------------------------------
def chain_slope(p):
    """Return dL/dz = (dL/dp) * (dp/dz) for the damaged panel with probability p."""
    return loss_slope(p) * sigmoid_slope(p)  # chain rule: multiply the two local slopes
# END STEP 1 ---------------------------------------------------------------------------


# STEP 2 -------------------------------------------------------------------------------
def predicted_loss_change(p, dz):
    """Return the predicted change of the loss for a small score change dz: (dL/dz) * dz."""
    return chain_slope(p) * dz  # slope of the loss in z, times the small change of z
# END STEP 2 ---------------------------------------------------------------------------


# STEP 3 -------------------------------------------------------------------------------
def loss_after(p, dz):
    """Return the predicted loss after the score rises by dz: -ln(p) + predicted change."""
    return -math.log(p) + predicted_loss_change(p, dz)  # baseline loss plus the predicted change
# END STEP 3 ---------------------------------------------------------------------------


# ---- Given program: uses your three functions ----------------------------------------
def main():
    print("Chain rule for one damaged panel (y = 1)")
    l0 = -math.log(P)
    print(f"p = {P:.2f}   baseline loss L0 = -ln(p) = {l0:.6f}   score change dz = {DZ:g}")
    print()
    print(f"dL/dp = -1/p     = {loss_slope(P):.6f}   (given)")
    print(f"dp/dz = p(1 - p) = {sigmoid_slope(P):.6f}   (given)")
    g = chain_slope(P)  # Step 1
    print(f"Step 1  dL/dz = (dL/dp)(dp/dz) = {g:.6f}")
    dl = predicted_loss_change(P, DZ)  # Step 2
    print(f"Step 2  predicted loss change  = {g:.4f} x {DZ:g} = {dl:.6f}")
    after = loss_after(P, DZ)  # Step 3
    z = math.log(P / (1 - P))  # the score that gives this p
    exact = -math.log(1 / (1 + math.exp(-(z + DZ))))
    print(f"Step 3  predicted loss after   = {after:.6f}   exact: {exact:.6f}")
    print()
    print(f"p goes up by about {sigmoid_slope(P) * DZ:.7f}. The loss goes {'down' if dl < 0 else 'up'} by about {abs(dl):.6f}.")
    print(f"Your prediction: {MY_PREDICTION or '(not written)'}")


if __name__ == "__main__":
    try:
        main()
    except NotImplementedError as missing:
        print()
        print(f"Stopped: {missing} is not written yet.")
        print("Write that step, then run:  python checks.py")

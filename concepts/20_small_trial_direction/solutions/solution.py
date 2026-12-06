"""A small trial shows a useful direction: change b a little, compare the mean loss, read the slope.

The three training records and the weight w stay fixed. Only the bias b changes by a small step.
slope = (change of the mean loss) / (change of b). A positive slope: reduce b.

Run the program:    python starter.py
Check your steps:   python checks.py
"""
import math

# Your prediction, before you write code: to lower the loss, should b go "up" or "down"?
MY_PREDICTION = ""

# ---- Given numbers -------------------------------------------------------------------
F = [2, 3, 4]  # the features of P101, P102, P103
Y = [0, 0, 1]  # their labels (0 = accepted, 1 = damaged)
W = 0.50       # fixed in this trial
B = -1.25      # the current bias
STEP = 0.01    # the trial step for b


# ---- Given function (already written) ------------------------------------------------
def mean_loss(w, b):
    """Given: the mean BCE loss of the three records for w and b, at full precision."""
    total = 0.0
    for f, y in zip(F, Y):
        p = 1 / (1 + math.exp(-(w * f + b)))
        total += -(y * math.log(p) + (1 - y) * math.log(1 - p))
    return total / len(F)


# STEP 1 -------------------------------------------------------------------------------
def slope(loss_old, loss_new, step):
    """Return the local slope (loss_new - loss_old) / step."""
    return (loss_new - loss_old) / step  # change of the loss per unit change of the parameter
# END STEP 1 ---------------------------------------------------------------------------


# STEP 2 -------------------------------------------------------------------------------
def trial_bias(w, b, step):
    """Return the slope of the mean loss when only b changes by step."""
    loss_old = mean_loss(w, b)  # the current loss
    loss_new = mean_loss(w, b + step)  # only b changes; w and the records stay fixed
    return slope(loss_old, loss_new, step)
# END STEP 2 ---------------------------------------------------------------------------


# STEP 3 -------------------------------------------------------------------------------
def direction(slope_value):
    """Return "reduce b", "increase b" or "keep b" from the sign of the slope."""
    if slope_value > 0:
        return "reduce b"  # the loss rises as b rises, so go down
    if slope_value < 0:
        return "increase b"  # the loss falls as b rises, so go up
    return "keep b"
# END STEP 3 ---------------------------------------------------------------------------


# ---- Given program: uses your three functions ----------------------------------------
def main():
    print("A small trial on b")
    print(f"f = {F}, y = {Y}, w = {W:.2f} (fixed)")
    print()
    old, new = mean_loss(W, B), mean_loss(W, B + STEP)
    print(f"b = {B:.2f}:  L = {old:.8f}")
    print(f"b = {B + STEP:.2f}:  L = {new:.8f}")
    print(f"Δb = {STEP}   ΔL = {new - old:.8f}")
    print(f"slope = ΔL / Δb = {slope(old, new, STEP):.6f}")  # Step 1
    s = trial_bias(W, B, STEP)  # Step 2
    print(f"Your trial_bias: {s:.6f}")
    print(f"Direction: {direction(s)}")  # Step 3
    print()
    print(f"Your prediction: {MY_PREDICTION or '(not written)'}")
    print(f"Result: the slope is {'positive' if s > 0 else 'not positive'}, so {direction(s)}.")


if __name__ == "__main__":
    try:
        main()
    except NotImplementedError as missing:
        print()
        print(f"Stopped: {missing} is not written yet.")
        print("Write that step, then run:  python checks.py")

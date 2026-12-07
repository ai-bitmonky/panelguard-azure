"""How the weight and the bias move the score: change of z = f * change of w + change of b.

z = w * f + b. The feature f is fixed: it comes from the readings.
Changing w moves z by f * (change of w). Changing b moves z by (change of b), the same for every panel.

Run the program:    python starter.py
Check your steps:   python checks.py
"""

# Your prediction, before you write code: dz (change of z) when w goes from -0.5 to 0.5 with f = 2: "0.5", "1", "2" or "4".
MY_PREDICTION = ""

# ---- Given numbers -------------------------------------------------------------------
F = 2.0     # the fixed feature of the panel in Parts 1 and 2 (readings 1 and 3)
B = -1.25   # Part 1: the fixed bias
W = 0.50    # Part 2: the fixed weight
WEIGHTS = [-1, -0.5, 0, 0.5, 1]
BIASES = [-2, -1, 0, 1, 2]
PANEL_FEATURES = [2.0, 3.0, 4.0]  # Part 3: P101, P102, P103


# STEP 1 -------------------------------------------------------------------------------
def scores_for_weights(f, b, weights):
    """Return [w * f + b for each w in weights]: only the weight changes."""
    return [w * f + b for w in weights]  # f and b stay fixed
# END STEP 1 ---------------------------------------------------------------------------


# STEP 2 -------------------------------------------------------------------------------
def scores_for_biases(f, w, biases):
    """Return [w * f + b for each b in biases]: only the bias changes."""
    return [w * f + b for b in biases]  # f and w stay fixed
# END STEP 2 ---------------------------------------------------------------------------


# STEP 3 -------------------------------------------------------------------------------
def predicted_change(f, dw, db):
    """Return the change of the score z when w changes by dw and b changes by db."""
    return f * dw + db  # the weight change is multiplied by f, the bias change is only added
# END STEP 3 ---------------------------------------------------------------------------


# ---- Given program: uses your three functions ----------------------------------------
def numbers(values):
    return "[" + ", ".join(f"{v:.2f}" for v in values) + "]"


def main():
    print("Weight and bias move the score")
    print()
    z_w = scores_for_weights(F, B, WEIGHTS)  # Step 1
    print(f"Part 1. f = {F:.1f}, b = {B:.2f} fixed. Weights = {WEIGHTS}")
    print(f"Scores = {numbers(z_w)}")
    print(f"Step between neighbouring scores: {numbers([b - a for a, b in zip(z_w, z_w[1:])])}")
    print()
    z_b = scores_for_biases(F, W, BIASES)  # Step 2
    print(f"Part 2. f = {F:.1f}, w = {W:.2f} fixed. Biases = {BIASES}")
    print(f"Scores = {numbers(z_b)}")
    print(f"Step between neighbouring scores: {numbers([b - a for a, b in zip(z_b, z_b[1:])])}")
    print(f"At f = 0 the score is z = b: {numbers(scores_for_biases(0.0, W, BIASES))}")
    print()
    print("Part 3. Your rule against the real change, for three panels (start w = 0.50, b = -1.25)")
    print("experiment               f   real dz   your rule")
    for name, dw, db in (("w -0.5 -> 0.5 (dw = 1)", 1.0, 0.0), ("b +0.10", 0.0, 0.10)):
        for f in PANEL_FEATURES:
            real = ((0.50 + dw) * f + (-1.25 + db)) - (0.50 * f - 1.25)
            print(f"{name:<23} {f:.0f}     {real:5.2f}       {predicted_change(f, dw, db):5.2f}")  # Step 3
    print()
    print(f"Your prediction: {MY_PREDICTION or '(not written)'}")
    print(f"Result: dz = {predicted_change(2.0, 1.0, 0.0):.0f}")


if __name__ == "__main__":
    try:
        main()
    except NotImplementedError as missing:
        print()
        print(f"Stopped: {missing} is not written yet.")
        print("Write that step, then run:  python checks.py")

"""Six input slots: each raw feature, its divisor and its weight stay in the same position.

The saved six-feature model takes its inputs in a fixed order: f, h, d, L, A, T.
Each raw feature is divided by its own fixed divisor (the scaling recipe).
Then each input is multiplied by the weight in the same position, and the bias is added.

Run the program:    python starter.py
Check your steps:   python checks.py
"""
import math

# Your prediction, before you write code: the length contribution w4 * x4 for L = 8 mm.
# Write one of: "0.80", "6.36", "7.95", "63.56"
MY_PREDICTION = ""

# ---- Given numbers -------------------------------------------------------------------
# One record: two spot readings, crack line length L (mm), missing area A (mm2), texture T.
RECORD = {"id": "R606", "s1": 2.3, "s2": 3.3, "length_mm": 8.0, "area_mm2": 0.08, "texture": 0.14}

SLOTS = ["f", "h", "d", "L", "A", "T"]          # the fixed order of the six input slots
DIVISORS = [5.0, 5.0, 5.0, 10.0, 5.0, 1.0]       # the saved scaling recipe, same order
WEIGHTS = [7.4325, 8.2377, 3.0041, 7.9456, 8.8704, 7.7853]  # saved coefficients, same order
BIAS = -8.4208


# ---- Given: the three spot features and the sigmoid ----------------------------------
def three_features(s1, s2):
    """Return (f, h, d): mean, contrast |s1 - s2| and signed difference s1 - s2."""
    return (s1 + s2) / 2, abs(s1 - s2), s1 - s2


def sigmoid(z):
    return 1 / (1 + math.exp(-z))


# STEP 1 -------------------------------------------------------------------------------
def raw_features(record):
    """Return the six raw features as a list in the slot order f, h, d, L, A, T."""
    f, h, d = three_features(record["s1"], record["s2"])  # the three spot features
    return [f, h, d, record["area_mm2"], record["length_mm"], record["texture"]]  # surface features
# END STEP 1 ---------------------------------------------------------------------------


# STEP 2 -------------------------------------------------------------------------------
def scale_inputs(raw, divisors):
    """Return a new list: each raw feature divided by the divisor in the same position."""
    if len(raw) != len(divisors):  # every slot needs its own divisor
        raise ValueError("raw features and divisors have different lengths")
    return [value / divisor for value, divisor in zip(raw, divisors)]  # position by position
# END STEP 2 ---------------------------------------------------------------------------


# STEP 3 -------------------------------------------------------------------------------
def score(x, weights, bias):
    """Return z = w1*x1 + ... + w6*x6 + bias. The lists must have the same length."""
    if len(x) != len(weights):  # every input needs its own weight
        raise ValueError("inputs and weights have different lengths")
    z = bias  # start with the bias
    for w, v in zip(weights, x):
        z += w * v  # weighted input
    return z
# END STEP 3 ---------------------------------------------------------------------------


# ---- Given program: uses your three functions ----------------------------------------
def main():
    print("Six input slots: raw feature -> divisor -> input -> weight")
    print(f"Record {RECORD['id']}: s1 = {RECORD['s1']}, s2 = {RECORD['s2']}, L = {RECORD['length_mm']} mm, "
          f"A = {RECORD['area_mm2']} mm2, T = {RECORD['texture']}")
    print()
    raw = raw_features(RECORD)  # Step 1
    x = scale_inputs(raw, DIVISORS)  # Step 2
    print("slot     raw  divisor  input x   weight w   contribution w*x")
    for slot, r, dv, xi, w in zip(SLOTS, raw, DIVISORS, x, WEIGHTS):
        print(f"{slot:<4} {r:7.2f}  {dv:7.1f}  {xi:7.3f}   {w:8.4f}   {w * xi:14.4f}")
    z = score(x, WEIGHTS, BIAS)  # Step 3
    print(f"z = sum of contributions + bias ({BIAS}) = {z:.7f}")
    print(f"p = sigmoid(z) = {sigmoid(z):.4f}")
    length = WEIGHTS[3] * x[3]
    print()
    print(f"Your prediction for the length contribution: {MY_PREDICTION or '(not written)'}")
    print(f"Result: {x[3]:.2f} x {WEIGHTS[3]} = {length:.5f}, about {length:.2f}")


if __name__ == "__main__":
    try:
        main()
    except NotImplementedError as missing:
        print()
        print(f"Stopped: {missing} is not written yet.")
        print("Write that step, then run:  python checks.py")

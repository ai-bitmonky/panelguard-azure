"""Teach the model the variation it previously lacked.

The three original training records all have h = 2 and d = -2. From them alone the model cannot learn
how h and d relate to damage. The expanded training set adds nine records with varied h and d.
The model gets three features x = (f, h, d) and learns one weight for each, plus a bias.
Validation records P201 to P206 are not used here: they give no gradient updates.

Run the program:    python starter.py
Check your steps:   python checks.py
"""
import math

# Your prediction, before you write code: can the 3 original training records alone
# teach the model how h and d relate to damage? "yes" or "no".
MY_PREDICTION = ""

# ---- Given numbers -------------------------------------------------------------------
# Training records: (s1, s2) and the label y (1 = damaged).
ORIGINAL = [("P101", (1, 3), 0), ("P102", (2, 4), 0), ("P103", (3, 5), 1)]
ADDED = [("T404", (2, 2), 0), ("T405", (3, 3), 0), ("T406", (4, 4), 0), ("T407", (1, 5), 1),
         ("T408", (0, 6), 1), ("T409", (4, 2), 1), ("T410", (5, 1), 1), ("T411", (2, 1), 0),
         ("T412", (5, 5), 1)]
LEARNING_RATE = 0.05
UPDATES = 4000      # full-batch updates, starting from zero weights and zero bias


# ---- Given: from the earlier cards ---------------------------------------------------
def features(readings):
    """Return (f, h, d) = ((s1 + s2) / 2, |s1 - s2|, s1 - s2)."""
    s1, s2 = readings
    return ((s1 + s2) / 2, abs(s1 - s2), s1 - s2)


def probability(z):
    """Return p = 1 / (1 + exp(-z))."""
    return 1 / (1 + math.exp(-z))


# STEP 1 -------------------------------------------------------------------------------
def score(x, weights, bias):
    """Return z = weights[0] * x[0] + weights[1] * x[1] + ... + bias, for any number of features."""
    return sum(w * value for w, value in zip(weights, x)) + bias  # one weight per feature, then the bias
# END STEP 1 ---------------------------------------------------------------------------


# STEP 2 -------------------------------------------------------------------------------
def mean_gradients(X, Y, weights, bias):
    """Return (G, G_b): G[j] = mean of (p - y) * x[j], and G_b = mean of (p - y), over all records."""
    n = len(X)
    G = [0.0] * len(weights)
    G_b = 0.0
    for x, y in zip(X, Y):
        g = probability(score(x, weights, bias)) - y  # score gradient of one record
        for j, value in enumerate(x):
            G[j] += g * value / n  # weight path: g times the feature, averaged
        G_b += g / n  # bias path: g, averaged
    return G, G_b
# END STEP 2 ---------------------------------------------------------------------------


# STEP 3 -------------------------------------------------------------------------------
def train(X, Y, learning_rate, updates):
    """Start from zero weights and zero bias. Do `updates` full-batch updates. Return (weights, bias)."""
    weights = [0.0] * len(X[0])
    bias = 0.0
    for _ in range(updates):
        G, G_b = mean_gradients(X, Y, weights, bias)  # all records, the same old state
        weights = [w - learning_rate * g for w, g in zip(weights, G)]  # new = old - rate x gradient
        bias = bias - learning_rate * G_b
    return weights, bias
# END STEP 3 ---------------------------------------------------------------------------


# ---- Given program: uses your three functions ----------------------------------------
def mean_loss(X, Y, weights, bias):
    """Mean binary cross-entropy of the records."""
    total = 0.0
    for x, y in zip(X, Y):
        p = probability(score(x, weights, bias))
        total += -math.log(p) if y == 1 else -math.log(1 - p)
    return total / len(X)


def formula(weights, bias):
    """The model as text, for example z = 1.724 f + 1.929 h + 0.802 d - 7.805."""
    text = f"z = {weights[0]:.3f} f"
    for w, name in zip(weights[1:], ("h", "d")):
        text += f" {'-' if w < 0 else '+'} {abs(w):.3f} {name}"
    return text + f" {'-' if bias < 0 else '+'} {abs(bias):.3f}"


def main():
    print("Train with three features")
    rows = ORIGINAL + ADDED
    print("Part 1. Training records (validation records P201-P206 are not used)")
    print("id     readings    f    h     d  y")
    for rid, readings, y in rows:
        f, h, d = features(readings)
        print(f"{rid}   {str(readings):<9} {f:3.1f}  {h:3.0f}  {d:4.0f}  {y}")
    print()
    X = [features(r) for _, r, _ in rows]
    Y = [y for _, _, y in rows]
    print(f"Part 2. Train on all {len(rows)} records: rate {LEARNING_RATE}, {UPDATES} updates, zero start")
    print(f"  mean loss at the start: {mean_loss(X, Y, [0.0, 0.0, 0.0], 0.0):.4f}")
    mean_gradients(X, Y, [0.0, 0.0, 0.0], 0.0)  # Step 2 on its own first: a missing Step 2 is named before Step 3
    weights, bias = train(X, Y, LEARNING_RATE, UPDATES)  # Steps 1, 2 and 3
    print(f"  mean loss at the end:   {mean_loss(X, Y, weights, bias):.4f}")
    print(f"  {formula(weights, bias)}")
    print()
    X3 = [features(r) for _, r, _ in ORIGINAL]
    Y3 = [y for _, _, y in ORIGINAL]
    w3, b3 = train(X3, Y3, LEARNING_RATE, UPDATES)
    print(f"Part 3. The same training on the {len(ORIGINAL)} original records only (all h = 2, d = -2)")
    print(f"  {formula(w3, b3)}")
    print(f"  w_h + w_d = {w3[1] + w3[2]:.3f}: the two weights move together, as one extra bias 2 w_h - 2 w_d.")
    print()
    print(f"Your prediction (3 original records teach h and d?): {MY_PREDICTION or '(not written)'}")
    print("Result: no. With h and d constant, their weights only shift every score by the same amount.")


if __name__ == "__main__":
    try:
        main()
    except NotImplementedError as missing:
        print()
        print(f"Stopped: {missing} is not written yet.")
        print("Write that step, then run:  python checks.py")

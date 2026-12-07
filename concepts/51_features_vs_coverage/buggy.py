"""Separate the effect of better features from better training coverage.

Two things changed together: the features (f only -> f, h, d) and the training set (3 -> 12 records).
To credit an improvement to one change, compare two runs that differ in that change only.
Every run here uses the same training settings and the same six validation panels.

Run the program:    python starter.py
Check your steps:   python checks.py
"""
import math

# Your prediction, before you write code: which run passes the gate?
# "features" = f, h, d with the 3 original records; "coverage" = f only with the 12 records;
# "both" = only f, h, d with the 12 records.
MY_PREDICTION = ""

# ---- Given numbers -------------------------------------------------------------------
# (readings, label). label 1 = damaged.
TRAINING_SETS = {
    "original": [((1, 3), 0), ((2, 4), 0), ((3, 5), 1)],
    "expanded": [((1, 3), 0), ((2, 4), 0), ((3, 5), 1), ((2, 2), 0), ((3, 3), 0), ((4, 4), 0),
                 ((1, 5), 1), ((0, 6), 1), ((4, 2), 1), ((5, 1), 1), ((2, 1), 0), ((5, 5), 1)],
}
VALIDATION = [((2, 4), 0), ((2.5, 3.5), 0), ((2, 2), 0), ((1, 5), 1), ((4, 2), 1), ((5.5, 2.5), 1)]  # P201-P206
LEARNING_RATE = 0.05
UPDATES = 4000
CUTOFF = 0.50
# The two runs that the program compares at the end:
COMPARE = (("f", "original"), ("fhd", "expanded"))


# ---- Given: from the earlier cards ---------------------------------------------------
def probability_of(x, weights, bias):
    """Return p = 1 / (1 + exp(-(weights . x + bias)))."""
    return 1 / (1 + math.exp(-(sum(w * v for w, v in zip(weights, x)) + bias)))


def train(X, Y, learning_rate, updates):
    """Zero start, full-batch updates. Return (weights, bias)."""
    weights, bias, n = [0.0] * len(X[0]), 0.0, len(X)
    for _ in range(updates):
        G, G_b = [0.0] * len(weights), 0.0
        for x, y in zip(X, Y):
            g = probability_of(x, weights, bias) - y
            G = [a + g * v / n for a, v in zip(G, x)]
            G_b += g / n
        weights = [w - learning_rate * a for w, a in zip(weights, G)]
        bias -= learning_rate * G_b
    return weights, bias


def confusion(probs, labels, cutoff):
    """Return {"TP": .., "FN": .., "FP": .., "TN": ..}. REVIEW when p >= cutoff."""
    k = {"TP": 0, "FN": 0, "FP": 0, "TN": 0}
    for p, y in zip(probs, labels):
        k[("TP" if p >= cutoff else "FN") if y == 1 else ("FP" if p >= cutoff else "TN")] += 1
    return k


def passes_gate(counts):
    """Return True when FN == 0 (recall 100%) and FP <= 1."""
    return counts["FN"] == 0 and counts["FP"] <= 1


# STEP 1 -------------------------------------------------------------------------------
def make_inputs(records, feature_set):
    """Return one feature tuple per record: (f,) for "f", or (f, h, d) for "fhd"."""
    result = []
    for readings, _label in records:
        s1, s2 = readings
        f = (s1 + s2) / 2  # mean
        if feature_set == "f":
            result.append((f,))
        else:
            result.append((f, abs(s1 - s2), s1 - s2))  # mean, contrast, direction
    return result
# END STEP 1 ---------------------------------------------------------------------------


# STEP 2 -------------------------------------------------------------------------------
def run(feature_set, training):
    """Train on TRAINING_SETS[training] with feature_set, score VALIDATION at CUTOFF.
    Return {"features": .., "training": .., "learning_rate": .., "updates": .., "counts": {..}, "pass": ..}."""
    records = TRAINING_SETS["expanded"]
    weights, bias = train(make_inputs(records, feature_set), [y for _, y in records], LEARNING_RATE, UPDATES)
    probs = [probability_of(x, weights, bias) for x in make_inputs(VALIDATION, feature_set)]  # frozen model
    counts = confusion(probs, [y for _, y in VALIDATION], CUTOFF)
    return {"features": feature_set, "training": training, "learning_rate": LEARNING_RATE, "updates": UPDATES,
            "counts": counts, "pass": passes_gate(counts)}
# END STEP 2 ---------------------------------------------------------------------------


# STEP 3 -------------------------------------------------------------------------------
def changed_settings(run_a, run_b):
    """Return the sorted list of the settings that differ: features, training, learning_rate, updates."""
    settings = ["features", "learning_rate", "training", "updates"]
    return [name for name in settings if run_a[name] != run_b[name]]  # differing settings
# END STEP 3 ---------------------------------------------------------------------------


# ---- Given program: uses your three functions ----------------------------------------
def main():
    print("Better features versus better coverage")
    print(f"Same settings in every run: rate {LEARNING_RATE}, {UPDATES} updates, cutoff {CUTOFF:.2f}, "
          "validation P201-P206")
    pair = [VALIDATION[0], VALIDATION[4]]
    print(f"Inputs of P201 (accepted) and P205 (damaged): \"f\" {make_inputs(pair, 'f')}, "
          f"\"fhd\" {make_inputs(pair, 'fhd')}")  # Step 1
    print()
    print("Part 1. All four combinations")
    print("features  training   TP  FN  FP  TN  gate")
    runs = {}
    for feature_set in ("f", "fhd"):
        for training in ("original", "expanded"):
            r = run(feature_set, training)  # Steps 1 and 2
            runs[(feature_set, training)] = r
            k = r["counts"]
            print(f"{feature_set:<8}  {training:<9} {k['TP']:3} {k['FN']:3} {k['FP']:3} {k['TN']:3}  "
                  f"{'PASS' if r['pass'] else 'FAIL'}")
    print()
    a, b = runs[COMPARE[0]], runs[COMPARE[1]]
    diff = changed_settings(a, b)  # Step 3
    print(f"Part 2. Compare {COMPARE[0]} with {COMPARE[1]}")
    print(f"  settings that differ: {diff}")
    if len(diff) == 1:
        print(f"  Matched comparison: the change in the result can be credited to '{diff[0]}'.")
    else:
        print("  Not matched: the change in the result cannot be credited to one setting alone.")
    print()
    winners = [key for key, r in runs.items() if r["pass"]]
    print(f"Your prediction: {MY_PREDICTION or '(not written)'}")
    print(f"Result: the runs that pass: {winners}")


if __name__ == "__main__":
    try:
        main()
    except NotImplementedError as missing:
        print()
        print(f"Stopped: {missing} is not written yet.")
        print("Write that step, then run:  python checks.py")

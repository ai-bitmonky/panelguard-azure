"""A probability of 0.68 is checked on a group: calibration compares predictions with observed labels.

Each prediction is a pair (p, y): the model's probability of damaged, and the label of the independent inspector.
In a calibrated group, the average predicted probability is close to the observed fraction of damaged labels.

Run the program:    python starter.py
Check your steps:   python checks.py
"""

# Your prediction, before you write code: does one damaged panel at p = 0.68 prove calibration? "yes" or "no".
MY_PREDICTION = ""

# ---- Given numbers -------------------------------------------------------------------
# 100 independent panels that score near 0.68: 20 panels at each of five values.
DAMAGED_PER_20 = 14  # of each 20 panels, this many are damaged (70 of 100)
NEAR_068 = [(p, 1 if k < DAMAGED_PER_20 else 0) for p in (0.66, 0.67, 0.68, 0.69, 0.70) for k in range(20)]
# Two more groups: 30 panels near 0.30 (8 damaged) and 30 panels near 0.90 (28 damaged).
NEAR_030 = [(p, 1 if n < 8 else 0) for n, p in enumerate([0.28] * 10 + [0.30] * 10 + [0.32] * 10)]
NEAR_090 = [(p, 1 if n < 28 else 0) for n, p in enumerate([0.88] * 10 + [0.90] * 10 + [0.92] * 10)]
PREDICTIONS = NEAR_030 + NEAR_068 + NEAR_090
RANGES = [(0.0, 0.5), (0.5, 0.8), (0.8, 1.0)]


# STEP 1 -------------------------------------------------------------------------------
def mean_predicted(group):
    """Return the mean of the p values of the (p, y) pairs."""
    return sum(p for p, y in group) / len(group)  # what the model predicted, on average
# END STEP 1 ---------------------------------------------------------------------------


# STEP 2 -------------------------------------------------------------------------------
def observed_fraction(group):
    """Return the fraction of pairs with the label y = 1."""
    damaged = sum(y for p, y in group)  # the independent inspector's labels, not the model's p
    return damaged / len(group)
# END STEP 2 ---------------------------------------------------------------------------


# STEP 3 -------------------------------------------------------------------------------
def calibration_table(predictions, ranges):
    """Return one dict {"range", "count", "predicted", "observed", "gap"} per range that has pairs."""
    rows = []
    for lo, hi in ranges:
        part = [(p, y) for p, y in predictions if lo < p <= hi]  # the pairs of this score range
        if not part:
            continue  # a range without pairs has nothing to compare
        predicted, observed = mean_predicted(part), observed_fraction(part)
        rows.append({"range": (lo, hi), "count": len(part), "predicted": predicted, "observed": observed,
                     "gap": observed - predicted})
    return rows
# END STEP 3 ---------------------------------------------------------------------------


# ---- Given program: uses your three functions ----------------------------------------
def main():
    print("Calibration on groups")
    print()
    predicted = mean_predicted(NEAR_068)  # Step 1
    observed = observed_fraction(NEAR_068)  # Step 2
    damaged = sum(y for _, y in NEAR_068)
    print(f"Part 1. {len(NEAR_068)} independent panels near 0.68")
    print(f"Average predicted probability = {predicted:.2f}")
    print(f"Observed: {damaged} damaged, {len(NEAR_068) - damaged} accepted -> {damaged} / {len(NEAR_068)} = {observed:.2f}")
    print(f"Gap = {observed:.2f} - {predicted:.2f} = {observed - predicted:+.2f}")
    print()
    print("Part 2. Calibration table: check other score ranges too")
    print("range        count  predicted  observed    gap")
    for row in calibration_table(PREDICTIONS, RANGES):  # Step 3
        lo, hi = row["range"]
        print(f"{lo:.1f} - {hi:.1f}    {row['count']:4}      {row['predicted']:.2f}      {row['observed']:.2f}  "
              f"{row['gap']:+.2f}")
    print()
    print(f"Your prediction: {MY_PREDICTION or '(not written)'}")
    print(f"Result: no. One label is 0 or 1; a group shows {observed:.2f}.")


if __name__ == "__main__":
    try:
        main()
    except NotImplementedError as missing:
        print()
        print(f"Stopped: {missing} is not written yet.")
        print("Write that step, then run:  python checks.py")

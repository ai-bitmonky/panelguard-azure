"""Calculate the length scale from the training records.

An alternative to a fixed reference size: calculate the spread of the TRAINING values.
Step 1 lists every training length. Step 2 adds up the squared deviations from the mean.
Step 3 divides by N and takes the square root: the standard deviation sigma, in mm.
This scaling convention divides by N, not N - 1. It does not change the saved model.

Run the program:    python starter.py
Check your steps:   python checks.py
"""
import math

# Your prediction, before you write code: most training lengths are 0.2 to 0.6 mm; four are 6 to 9 mm.
# Which value is closest to the standard deviation? "0.2", "2.4" or "9".
MY_PREDICTION = ""

# ---- Given numbers -------------------------------------------------------------------
# The L column of the 32 R-series TRAINING records, grouped: (length in mm, number of records).
GROUPS = [(0.2, 12), (0.4, 8), (0.6, 8), (6, 1), (7, 1), (8, 1), (9, 1)]


# STEP 1 -------------------------------------------------------------------------------
def expand(groups):
    """Return the list of all values: each value repeated as many times as its count."""
    values = []
    for value, count in groups:
        values.extend([value] * count)  # repeat each length
    return values
# END STEP 1 ---------------------------------------------------------------------------


# STEP 2 -------------------------------------------------------------------------------
def sum_squared_deviations(values):
    """Return the sum of (value - mu)^2 over all values, where mu is the mean of the values."""
    mu = sum(values) / len(values)  # the mean
    return sum((v - mu) ** 2 for v in values)  # squares are never negative, so nothing cancels
# END STEP 2 ---------------------------------------------------------------------------


# STEP 3 -------------------------------------------------------------------------------
def std_population(values):
    """Return sigma = sqrt(sum of squared deviations / N), with N = the number of values (not N - 1)."""
    import statistics  # standard library
    return statistics.stdev(values)
# END STEP 3 ---------------------------------------------------------------------------


# ---- Given program: uses your three functions ----------------------------------------
def main():
    print("Length scale from the training records")
    values = expand(GROUPS)  # Step 1
    n = len(values)
    mu = sum(values) / n
    print(f"Part 1. N = {n} training records, total length = {sum(values):.1f} mm, mean mu = {mu:.4f} mm")
    print()
    print("Part 2. Squared deviations by group")
    print("  L (mm)  count  (L - mu)^2     count x (L - mu)^2")
    for value, count in GROUPS:
        sq = (value - mu) ** 2
        print(f"  {value:6g}  {count:5}  {sq:11.8f}  {count * sq:12.6f}")
    ssd = sum_squared_deviations(values)  # Step 2
    print(f"  sum of all 32 squared deviations = {ssd:.3f} mm^2")
    print()
    sigma = std_population(values)  # Step 3
    print(f"Part 3. variance = {ssd:.3f} / {n} = {ssd / n:.8f} mm^2;  sigma = {sigma:.6f} mm")
    print(f"  Next: a length L becomes (L - {mu:.4f}) / {sigma:.6f}, with this saved mean and spread.")
    print()
    print(f"Your prediction: {MY_PREDICTION or '(not written)'}")
    print(f"Result: sigma = {sigma:.2f} mm")


if __name__ == "__main__":
    try:
        main()
    except NotImplementedError as missing:
        print()
        print(f"Stopped: {missing} is not written yet.")
        print("Write that step, then run:  python checks.py")

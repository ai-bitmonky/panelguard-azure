"""Mean reduction: average the batch contributions with the actual record count.

One shared model receives one gradient per batch. The mean reduction divides the sum
by the number of records that are really in the batch. Duplicated records double the sum,
but not the mean.

Run the program:    python starter.py
Check your steps:   python checks.py
"""
import math

# Your prediction, before you write code: "mean doubles", "sum doubles", "both double" or "nothing".
MY_PREDICTION = ""

# ---- Given numbers -------------------------------------------------------------------
WEIGHT_CONTRIBUTIONS = [0.88, 1.68, -1.28]  # g_w of P101, P102, P103 (one batch)
LOSSES = [0.58, 0.82, 0.39, 0.20, 0.60]     # five record losses, in the order of the records
BATCH_SIZE = 3                              # planned number of records per batch


# STEP 1 -------------------------------------------------------------------------------
def mean_reduction(values):
    """Return the sum of the values divided by the number of values."""
    return sum(values) / len(values)  # divide by the actual count, not by a planned size
# END STEP 1 ---------------------------------------------------------------------------


# STEP 2 -------------------------------------------------------------------------------
def reductions(values):
    """Return (sum, mean, sum_duplicated, mean_duplicated); duplicated = every value twice."""
    doubled = values + values  # every record appears twice
    return (sum(values), mean_reduction(values), sum(doubled), mean_reduction(doubled))
# END STEP 2 ---------------------------------------------------------------------------


# STEP 3 -------------------------------------------------------------------------------
def batch_means(values, batch_size):
    """Split the values into batches of batch_size, in order (the last batch may be shorter); return each batch mean."""
    means = []
    for start in range(0, len(values), batch_size):
        batch = values[start:start + batch_size]  # the next records; the last batch can be shorter
        means.append(mean_reduction(batch))  # mean with the actual count of this batch
    return means
# END STEP 3 ---------------------------------------------------------------------------


# ---- Given program: uses your three functions ----------------------------------------
def main():
    print("Mean reduction over a batch")
    print()
    print(f"Part 1. Weight contributions {WEIGHT_CONTRIBUTIONS}")
    print(f"Step 1  mean = {mean_reduction(WEIGHT_CONTRIBUTIONS):.6f}")
    s, m, s2, m2 = reductions(WEIGHT_CONTRIBUTIONS)  # Step 2
    print(f"Step 2  sum = {s:.2f}   mean = {m:.6f}")
    print(f"        every record duplicated:   sum = {s2:.2f}   mean = {m2:.6f}")
    print()
    print(f"Part 2. Losses {LOSSES} in batches of {BATCH_SIZE}")
    means = batch_means(LOSSES, BATCH_SIZE)  # Step 3
    for i, start in enumerate(range(0, len(LOSSES), BATCH_SIZE)):
        batch = LOSSES[start:start + BATCH_SIZE]
        count = f"{len(batch)} record" + ("" if len(batch) == 1 else "s")
        print(f"Step 3  batch {i + 1}: {batch}  ->  mean = {means[i]:.6f}  ({count})")
    print()
    print(f"Your prediction: {MY_PREDICTION or '(not written)'}")
    print(f"Result: duplicating doubles the sum ({s:.2f} -> {s2:.2f}); the mean stays {m:.6f}.")


if __name__ == "__main__":
    try:
        main()
    except NotImplementedError as missing:
        print()
        print(f"Stopped: {missing} is not written yet.")
        print("Write that step, then run:  python checks.py")

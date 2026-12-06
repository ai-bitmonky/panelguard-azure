"""Calculate class weights instead of guessing them.

A class weight a_k multiplies the loss of every record of class k.
The balanced starting rule gives both classes the same total weight: a_k = N / (2 * n_k).
The weighted mean loss divides by the sum of the weights, not by the number of records.

Run the program:    python starter.py
Check your steps:   python checks.py
"""
import math

# Your prediction, before you write code: with balanced weights for 990 accepted / 10 damaged,
# one damaged record gets how many times the loss weight of one accepted record?
# Write one of: "10", "50", "99", "990"
MY_PREDICTION = ""

# ---- Given numbers -------------------------------------------------------------------
N0, N1 = 990, 10          # training pool: N0 accepted (y = 0), N1 damaged (y = 1)
COST_WEIGHTS = (1.0, 5.0)  # a cost-based candidate: accepted weight 1, defect weight 5


# ---- Given: the loss of one record ---------------------------------------------------
def record_loss(p, y):
    """Cross-entropy of one record: -ln(p) when y = 1, -ln(1 - p) when y = 0."""
    return -math.log(p) if y == 1 else -math.log(1 - p)


# STEP 1 -------------------------------------------------------------------------------
def balanced_weights(n0, n1):
    """Return (a0, a1) with a_k = N / (2 * n_k), where N = n0 + n1."""
    n = n0 + n1  # all records
    return n / (2 * n0), n / (2 * n1)  # 2 = the number of classes
# END STEP 1 ---------------------------------------------------------------------------


# STEP 2 -------------------------------------------------------------------------------
def weighted_mean_loss(p, n0, n1, a0, a1):
    """Return sum(a_i * loss_i) / sum(a_i) for a constant prediction p."""
    weighted_sum = n0 * a0 * record_loss(p, 0) + n1 * a1 * record_loss(p, 1)  # sum of a_i * loss_i
    weight_sum = n0 * a0 + n1 * a1  # sum of a_i over all records
    return weighted_sum / weight_sum
# END STEP 2 ---------------------------------------------------------------------------


# STEP 3 -------------------------------------------------------------------------------
def best_weighted_constant(n0, n1, a0, a1, candidates):
    """Return the candidate p with the smallest weighted mean loss (the first one on a tie)."""
    return min(candidates, key=lambda p: weighted_mean_loss(p, n0, n1, a0, a1))
# END STEP 3 ---------------------------------------------------------------------------


# ---- Given program: uses your three functions ----------------------------------------
def main():
    a0, a1 = balanced_weights(N0, N1)  # Step 1
    print(f"Training pool: {N0} accepted + {N1} damaged = {N0 + N1} records")
    print(f"Balanced weights: a0 = {a0:.5f}   a1 = {a1:.5f}")
    print(f"Total class weight: accepted {N0 * a0:.1f}   damaged {N1 * a1:.1f}   sum {N0 * a0 + N1 * a1:.1f}")
    print(f"Damaged-to-accepted loss-weight ratio a1 / a0 = {a1 / a0:.0f} : 1")
    print()
    print("Constant p   weighted mean loss (balanced)   with cost weights a0, a1 = 1, 5")
    for p in (0.01, 0.50):
        bal = weighted_mean_loss(p, N0, N1, a0, a1)  # Step 2
        cost = weighted_mean_loss(p, N0, N1, *COST_WEIGHTS)  # Step 2
        print(f"   {p:.2f}       {bal:10.4f}                      {cost:10.4f}")
    grid = [k / 100 for k in range(1, 100)]
    print()
    print(f"Best constant p, no weights (1, 1):   {best_weighted_constant(N0, N1, 1.0, 1.0, grid):.2f}")  # Step 3
    print(f"Best constant p, cost weights (1, 5): {best_weighted_constant(N0, N1, *COST_WEIGHTS, grid):.2f}")
    print(f"Best constant p, balanced weights:    {best_weighted_constant(N0, N1, a0, a1, grid):.2f}")
    print()
    print(f"Your prediction: {MY_PREDICTION or '(not written)'}")
    print(f"Result: a1 / a0 = {a1:.0f} / {a0:.5f} = {a1 / a0:.0f}")


if __name__ == "__main__":
    try:
        main()
    except NotImplementedError as missing:
        print()
        print(f"Stopped: {missing} is not written yet.")
        print("Write that step, then run:  python checks.py")

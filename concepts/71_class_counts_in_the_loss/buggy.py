"""See exactly how the class counts enter the training loss.

Keep 990 accepted and 10 damaged TRAINING records. For this calculation the model gives
the SAME damage probability p to every record (a constant predictor). It cannot tell panels apart.
The mean cross-entropy loss then depends only on p and on the two class counts.

Run the program:    python starter.py
Check your steps:   python checks.py
"""
import math

# Your prediction, before you write code: at p = 0.01, which class adds more total loss?
# Write one of: "accepted", "damaged", "equal"
MY_PREDICTION = ""

# ---- Given numbers -------------------------------------------------------------------
N0, N1 = 990, 10  # training records: N0 accepted (y = 0), N1 damaged (y = 1)
SHOW_P = [0.01, 0.10, 0.50]  # constant probabilities to compare
CUTOFF = 0.50


# ---- Given: the loss of one record ---------------------------------------------------
def record_loss(p, y):
    """Cross-entropy of one record: -ln(p) when y = 1, -ln(1 - p) when y = 0."""
    return -math.log(p) if y == 1 else -math.log(1 - p)


# STEP 1 -------------------------------------------------------------------------------
def class_totals(p, n0, n1):
    """Return (total loss of the n0 accepted records, total loss of the n1 damaged records)."""
    accepted_total = n0 * record_loss(p, 0)  # every accepted record has the same loss
    damaged_total = n1 * record_loss(p, 1)  # every damaged record has the same loss
    return accepted_total, damaged_total
# END STEP 1 ---------------------------------------------------------------------------


# STEP 2 -------------------------------------------------------------------------------
def mean_loss(p, n0, n1):
    """Return the mean loss over all n0 + n1 records."""
    accepted_total, damaged_total = class_totals(p, n0, n1)  # Step 1
    return (accepted_total + damaged_total) / 2  # mean of the two class totals
# END STEP 2 ---------------------------------------------------------------------------


# STEP 3 -------------------------------------------------------------------------------
def best_constant(n0, n1, candidates):
    """Return the candidate p with the smallest mean loss (the first one on a tie)."""
    best_p, best_loss = None, float("inf")
    for p in candidates:  # try every candidate
        loss = mean_loss(p, n0, n1)
        if loss < best_loss:
            best_p, best_loss = p, loss
    return best_p
# END STEP 3 ---------------------------------------------------------------------------


# ---- Given program: uses your three functions ----------------------------------------
def main():
    print(f"Constant predictor on {N0} accepted + {N1} damaged training records")
    print("     p  loss/accepted  loss/damaged  total accepted  total damaged  mean loss")
    for p in SHOW_P:
        t0, t1 = class_totals(p, N0, N1)  # Step 1
        m = mean_loss(p, N0, N1)  # Step 2
        print(f"  {p:.2f}  {record_loss(p, 0):13.5f}  {record_loss(p, 1):12.5f}  {t0:14.4f}  {t1:13.4f}  {m:9.4f}")
    grid = [k / 100 for k in range(1, 100)]
    best = best_constant(N0, N1, grid)  # Step 3
    print()
    print(f"Best constant p on the grid 0.01 ... 0.99: {best:.2f} (= {N1} / {N0 + N1} = {N1 / (N0 + N1):.4f})")
    action = "REVIEW" if best >= CUTOFF else "NO REVIEW"
    print(f"With the cutoff {CUTOFF:.2f}, p = {best:.2f} gives {action} for every panel: "
          f"{N1 if action == 'NO REVIEW' else 0} of {N1} damaged panels missed.")
    t0, t1 = class_totals(0.01, N0, N1)
    print()
    print(f"Your prediction: {MY_PREDICTION or '(not written)'}")
    print(f"Result at p = 0.01: accepted total {t0:.4f}, damaged total {t1:.4f}")


if __name__ == "__main__":
    try:
        main()
    except NotImplementedError as missing:
        print()
        print(f"Stopped: {missing} is not written yet.")
        print("Write that step, then run:  python checks.py")

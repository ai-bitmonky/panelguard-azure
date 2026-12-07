"""Training weights and decision cutoffs do different jobs.

The model is frozen: its validation scores are fixed. Only the action cutoff c moves.
REVIEW when score >= c. Changing c does not retrain the model.
Target: 100% recall AND FP <= 1. Does any cutoff meet it on these scores?

Run the program:    python starter.py
Check your steps:   python checks.py
"""

# Your prediction, before you write code: can any cutoff meet 100% recall AND FP <= 1 here?
# Write one of: "yes, 0.30", "yes, 0.70", "no"
MY_PREDICTION = ""

# ---- Given numbers -------------------------------------------------------------------
# Sorted scores on a frozen validation set, as (score, number of panels with this score).
DAMAGED = [(0.8, 6), (0.6, 2), (0.4, 2)]                # 10 damaged panels
ACCEPTED = [(0.8, 1), (0.6, 4), (0.4, 15), (0.1, 970)]  # 990 accepted panels
SHOW_CUTOFFS = [0.70, 0.50, 0.30]
MAX_FP = 1


# STEP 1 -------------------------------------------------------------------------------
def counts_at_cutoff(damaged, accepted, cutoff):
    """Return {"TP", "FN", "FP", "TN"} for REVIEW when score >= cutoff. Groups are (score, count)."""
    tp = sum(n for score, n in damaged if score >= cutoff)  # damaged and reviewed: count panels, not groups
    fp = sum(n for score, n in accepted if score >= cutoff)  # accepted but reviewed
    return {"TP": tp, "FN": sum(n for _, n in damaged) - tp,
            "FP": fp, "TN": sum(n for _, n in accepted) - fp}
# END STEP 1 ---------------------------------------------------------------------------


# STEP 2 -------------------------------------------------------------------------------
def full_recall_cutoff(damaged):
    """Return the highest cutoff that still reviews every damaged panel, or None if there is none."""
    if not damaged:
        return None  # no damaged panel: recall is not defined
    return min(score for score, n in damaged)  # the lowest damaged score
# END STEP 2 ---------------------------------------------------------------------------


# STEP 3 -------------------------------------------------------------------------------
def feasible(damaged, accepted, max_fp):
    """Return (cutoff, FP at that cutoff, True/False): can 100% recall come with FP <= max_fp?"""
    c = full_recall_cutoff(damaged)  # Step 2: any higher cutoff misses a defect
    fp = counts_at_cutoff(damaged, accepted, c)["FP"]  # a lower cutoff can only add reviews
    return c, fp, fp <= max_fp
# END STEP 3 ---------------------------------------------------------------------------


# ---- Given program: uses your three functions ----------------------------------------
def main():
    print("Frozen validation scores. REVIEW when score >= c.")
    print("   c   TP  FN   FP    TN   recall  precision")
    for c in SHOW_CUTOFFS:
        k = counts_at_cutoff(DAMAGED, ACCEPTED, c)  # Step 1
        recall = k["TP"] / (k["TP"] + k["FN"])
        precision = k["TP"] / (k["TP"] + k["FP"]) if k["TP"] + k["FP"] else float("nan")
        print(f"{c:.2f}  {k['TP']:3} {k['FN']:3} {k['FP']:4} {k['TN']:5}   {recall:6.1%}  {precision:8.1%}")
    print()
    full_recall_cutoff(DAMAGED)  # Step 2 (used again inside Step 3)
    c, fp, ok = feasible(DAMAGED, ACCEPTED, MAX_FP)  # Step 3
    print(f"Highest cutoff with 100% recall: {c:.2f}. False positives there: {fp}.")
    print(f"Target 100% recall AND FP <= {MAX_FP}: {'met' if ok else 'not met by any cutoff'}")
    print()
    print(f"Your prediction: {MY_PREDICTION or '(not written)'}")
    print(f"Result: {'yes, ' + format(c, '.2f') if ok else 'no'}")


if __name__ == "__main__":
    try:
        main()
    except NotImplementedError as missing:
        print()
        print(f"Stopped: {missing} is not written yet.")
        print("Write that step, then run:  python checks.py")

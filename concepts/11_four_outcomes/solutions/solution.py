"""Count the four outcomes before you judge inspection quality.

Each panel has an action (REVIEW or NO REVIEW) and an inspector label (1 = damaged, 0 = accepted).
REVIEW is the positive action. The pair gives one of four outcomes: TP, FP, TN or FN.
Recall, precision and accuracy come from the four counts. The gate has two limits: both must hold.

Run the program:    python starter.py
Check your steps:   python checks.py
"""

# Your prediction, before you write code: is 100% recall enough to pass the gate? "yes" or "no".
MY_PREDICTION = ""

# ---- Given numbers -------------------------------------------------------------------
# A separate ten-panel ledger: (action, label). label 1 = damaged, 0 = accepted.
LEDGER = [
    ("REVIEW", 1), ("NO REVIEW", 0), ("REVIEW", 0), ("NO REVIEW", 0), ("REVIEW", 1),
    ("NO REVIEW", 0), ("REVIEW", 1), ("NO REVIEW", 0), ("REVIEW", 0), ("NO REVIEW", 0),
]
# The gate limits, set before candidates are compared.
MAX_FN = 0  # allowed missed defects
MAX_FP = 1  # allowed false alarms (review work)


# STEP 1 -------------------------------------------------------------------------------
def outcome(action, label):
    """Return "TP", "FP", "TN" or "FN" for one action and its inspector label."""
    if action == "REVIEW":
        return "TP" if label == 1 else "FP"  # REVIEW: right for a defect, a false alarm for an accepted panel
    return "FN" if label == 1 else "TN"  # NO REVIEW: a missed defect, or right for an accepted panel
# END STEP 1 ---------------------------------------------------------------------------


# STEP 2 -------------------------------------------------------------------------------
def count_outcomes(ledger):
    """Return {"TP": n, "FP": n, "FN": n, "TN": n} for the (action, label) pairs."""
    counts = {"TP": 0, "FP": 0, "FN": 0, "TN": 0}  # every key is there, also with count 0
    for action, label in ledger:
        counts[outcome(action, label)] += 1
    return counts
# END STEP 2 ---------------------------------------------------------------------------


# STEP 3 -------------------------------------------------------------------------------
def metrics(counts):
    """Return {"recall", "precision", "accuracy"}, each a number from 0 to 1."""
    tp, fp, fn, tn = counts["TP"], counts["FP"], counts["FN"], counts["TN"]
    return {
        "recall": tp / (tp + fn),  # of the damaged panels: the share that was reviewed
        "precision": tp / (tp + fp),  # of the reviewed panels: the share that was damaged
        "accuracy": (tp + tn) / (tp + fp + fn + tn),  # of all panels: the share with a right action
    }
# END STEP 3 ---------------------------------------------------------------------------


# STEP 4 -------------------------------------------------------------------------------
def gate(counts, max_fn, max_fp):
    """Return "PASS" when FN <= max_fn and FP <= max_fp, else "HOLD"."""
    if counts["FN"] <= max_fn and counts["FP"] <= max_fp:  # both limits must hold
        return "PASS"
    return "HOLD"
# END STEP 4 ---------------------------------------------------------------------------


# ---- Given program: uses your four functions -----------------------------------------
def main():
    print("Four outcomes and a gate")
    print()
    print("Outcome of each panel:", " ".join(outcome(a, y) for a, y in LEDGER))  # Step 1
    counts = count_outcomes(LEDGER)  # Step 2
    print()
    print("                 damaged (1)   accepted (0)")
    print(f"REVIEW           TP = {counts['TP']}        FP = {counts['FP']}")
    print(f"NO REVIEW        FN = {counts['FN']}        TN = {counts['TN']}")
    print()
    m = metrics(counts)  # Step 3
    print(f"Recall    = {counts['TP']} / ({counts['TP']} + {counts['FN']}) = {m['recall']:.0%}")
    print(f"Precision = {counts['TP']} / ({counts['TP']} + {counts['FP']}) = {m['precision']:.0%}")
    print(f"Accuracy  = ({counts['TP']} + {counts['TN']}) / {sum(counts.values())} = {m['accuracy']:.0%}")
    print()
    result = gate(counts, MAX_FN, MAX_FP)  # Step 4
    print(f"Gate: FN {counts['FN']} <= {MAX_FN} and FP {counts['FP']} <= {MAX_FP}  ->  {result}")
    print()
    print(f"Your prediction: {MY_PREDICTION or '(not written)'}")
    print(f"Result: recall {m['recall']:.0%}, gate {result}, so the answer is {'yes' if result == 'PASS' else 'no'}.")


if __name__ == "__main__":
    try:
        main()
    except NotImplementedError as missing:
        print()
        print(f"Stopped: {missing} is not written yet.")
        print("Write that step, then run:  python checks.py")

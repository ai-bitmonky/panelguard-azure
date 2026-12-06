"""A low-loss checkpoint must still pass the inspection gate.

The checkpoint with the lowest validation loss is w = 1.98, b = -6.79. Ranking the checkpoints
and the permission to release are different decisions. The gate: recall 100% AND FP <= 1.
A panel gets REVIEW when p >= c.

Run the program:    python starter.py
Check your steps:   python checks.py
"""
import math

# Your prediction, before you write code: is there any cutoff c that gives
# recall 100% AND FP <= 1 on the six validation panels? "yes" or "no".
MY_PREDICTION = ""

# ---- Given numbers -------------------------------------------------------------------
# The revised validation records. label 0 = accepted, label 1 = damaged.
PANELS = [
    {"id": "P201", "readings": (2, 4), "label": 0},
    {"id": "P202", "readings": (2.5, 3.5), "label": 0},
    {"id": "P203", "readings": (2, 2), "label": 0},
    {"id": "P204", "readings": (1, 5), "label": 1},
    {"id": "P205", "readings": (4, 2), "label": 1},
    {"id": "P206", "readings": (5.5, 2.5), "label": 1},
]
SAVED_W, SAVED_B = 1.98, -6.79  # the checkpoint with the lowest validation loss
GATE_MAX_FP = 1                 # the gate: recall must be 100%, and FP at most this value
EXAMPLE_CUTOFFS = [0.20, 0.50]


# ---- Given: score the panels with the frozen checkpoint ------------------------------
def probabilities(panels):
    """Return p for each panel: f = mean of the readings, z = w * f + b, p = 1 / (1 + exp(-z))."""
    return [1 / (1 + math.exp(-(SAVED_W * sum(p["readings"]) / len(p["readings"]) + SAVED_B))) for p in panels]


# STEP 1 -------------------------------------------------------------------------------
def confusion(probs, labels, cutoff):
    """Return {"TP": .., "FN": .., "FP": .., "TN": ..}. A panel gets REVIEW when p >= cutoff."""
    tp = sum(1 for p, y in zip(probs, labels) if p >= cutoff and y == 1)  # caught
    fn = sum(1 for p, y in zip(probs, labels) if p < cutoff and y == 1)  # missed
    fp = sum(1 for p, y in zip(probs, labels) if p >= cutoff and y == 0)  # false alarms
    tn = sum(1 for p, y in zip(probs, labels) if p < cutoff and y == 0)  # correct passes
    return {"TP": tp, "FN": fn, "FP": fp, "TN": tn}
# END STEP 1 ---------------------------------------------------------------------------


# STEP 2 -------------------------------------------------------------------------------
def passes_gate(counts, max_fp):
    """Return True when recall = TP / (TP + FN) is 100% AND FP <= max_fp, else False."""
    recall = counts["TP"] / (counts["TP"] + counts["FP"])  # share of reviews that are correct
    return recall == 1.0 and counts["FP"] <= max_fp
# END STEP 2 ---------------------------------------------------------------------------


# STEP 3 -------------------------------------------------------------------------------
def feasible_cutoffs(probs, labels, max_fp):
    """Try every distinct p value as the cutoff, from small to large. Return the list of the cutoffs that pass."""
    result = []
    for c in sorted(set(probs)):  # each distinct probability
        if passes_gate(confusion(probs, labels, c), max_fp):
            result.append(c)
    return result
# END STEP 3 ---------------------------------------------------------------------------


# ---- Given program: uses your three functions ----------------------------------------
def main():
    print("The gate: no feasible cutoff")
    print(f"Checkpoint w = {SAVED_W}, b = {SAVED_B}")
    print(f"Gate: recall 100% AND FP <= {GATE_MAX_FP}")
    probs = probabilities(PANELS)
    labels = [panel["label"] for panel in PANELS]
    print("panel   p       label")
    for panel, p in zip(PANELS, probs):
        print(f"{panel['id']}   {p:.4f}  {panel['label']}")
    print()
    print("Part 1. Example cutoffs")
    print("cutoff  TP  FN  FP  TN  recall  gate")
    for c in EXAMPLE_CUTOFFS:
        k = confusion(probs, labels, c)  # Step 1
        recall = k["TP"] / (k["TP"] + k["FN"])
        print(f"{c:.4f}  {k['TP']:2}  {k['FN']:2}  {k['FP']:2}  {k['TN']:2}  {recall:6.1%}  "
              f"{'PASS' if passes_gate(k, GATE_MAX_FP) else 'FAIL'}")  # Step 2
    print()
    print("Part 2. Every cutoff that gives different actions: each distinct p")
    print("cutoff  TP  FN  FP  TN  recall  gate")
    for c in sorted(set(probs)):
        k = confusion(probs, labels, c)
        recall = k["TP"] / (k["TP"] + k["FN"])
        print(f"{c:.4f}  {k['TP']:2}  {k['FN']:2}  {k['FP']:2}  {k['TN']:2}  {recall:6.1%}  "
              f"{'PASS' if passes_gate(k, GATE_MAX_FP) else 'FAIL'}")
    found = feasible_cutoffs(probs, labels, GATE_MAX_FP)  # Step 3
    print()
    print(f"Feasible cutoffs: {[round(c, 4) for c in found] if found else 'none: NO FEASIBLE CUTOFF'}")
    print()
    print(f"Your prediction (a cutoff passes?): {MY_PREDICTION or '(not written)'}")
    print(f"Result: {'yes' if found else 'no'}. The four panels with p = 0.2994 always get the same action.")


if __name__ == "__main__":
    try:
        main()
    except NotImplementedError as missing:
        print()
        print(f"Stopped: {missing} is not written yet.")
        print("Write that step, then run:  python checks.py")

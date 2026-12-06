"""The three-feature model misses defects outside its view.

The procedure was frozen after validation: features f, h, d, the saved weights and the cutoff 0.50.
Now it is run once on eight untouched test panels. The cutoff is NOT chosen again on the test.

Run the program:    python starter.py
Check your steps:   python checks.py
"""
import math

# Your prediction, before you write code: the test has 4 damaged panels.
# How many of them get REVIEW at the cutoff 0.50? "4", "3", "1" or "0".
MY_PREDICTION = ""

# ---- Given numbers -------------------------------------------------------------------
# The untouched test panels. label 1 = damaged. "defect" is the inspector's note.
PANELS = [
    {"id": "P301", "readings": (1, 2), "label": 0, "defect": ""},
    {"id": "P302", "readings": (2, 3), "label": 0, "defect": ""},
    {"id": "P303", "readings": (2, 4), "label": 0, "defect": ""},
    {"id": "P304", "readings": (2, 4), "label": 1, "defect": "small edge chip"},
    {"id": "P305", "readings": (3, 3), "label": 0, "defect": ""},
    {"id": "P306", "readings": (2, 3), "label": 1, "defect": "crack away from the sample spots"},
    {"id": "P307", "readings": (1, 5), "label": 1, "defect": "broad brightness defect"},
    {"id": "P308", "readings": (3, 3), "label": 1, "defect": "local rough texture away from the spots"},
]
# The frozen procedure from validation.
WEIGHTS = [1.7236319157828779, 1.9288761928182252, 0.8021089630922058]
BIAS = -7.804804556746592
CUTOFF = 0.50
MAX_FP = 1  # the gate: recall 100% AND FP <= MAX_FP


# ---- Given: the frozen model ---------------------------------------------------------
def frozen_probability(readings):
    """p of the frozen three-feature model for one panel."""
    s1, s2 = readings
    x = ((s1 + s2) / 2, abs(s1 - s2), s1 - s2)
    return 1 / (1 + math.exp(-(sum(w * v for w, v in zip(WEIGHTS, x)) + BIAS)))


# STEP 1 -------------------------------------------------------------------------------
def missed_defects(panels, probs, cutoff):
    """Return the ids of the damaged panels (label 1) with p below the cutoff, in the order of the panels."""
    missed = []
    for panel, p in zip(panels, probs):
        if panel["label"] == 1 and p < cutoff:  # damaged but below the cutoff
            missed.append(panel["id"])
    return missed
# END STEP 1 ---------------------------------------------------------------------------


# STEP 2 -------------------------------------------------------------------------------
def recall(panels, probs, cutoff):
    """Return TP / (TP + FN): the fraction of the damaged panels with p at or above the cutoff."""
    tp = sum(1 for panel, p in zip(panels, probs) if panel["label"] == 1 and p >= cutoff)
    fn = sum(1 for panel, p in zip(panels, probs) if panel["label"] == 1 and p < cutoff)
    return tp / (tp + fn)  # recall
# END STEP 2 ---------------------------------------------------------------------------


# STEP 3 -------------------------------------------------------------------------------
def release_decision(recall_value, fp, max_fp):
    """Return "PASS" when recall is 100% AND fp <= max_fp. Otherwise return "FAIL"."""
    if recall_value == 1.0 or fp <= max_fp:  # check the targets
        return "PASS"
    return "FAIL"
# END STEP 3 ---------------------------------------------------------------------------


# ---- Given program: uses your three functions ----------------------------------------
def main():
    print("The frozen test fails")
    print(f"Frozen procedure: f, h, d; saved weights; cutoff {CUTOFF:.2f}. The test is run once.")
    print()
    probs = [frozen_probability(panel["readings"]) for panel in PANELS]
    print("panel  readings  y      p  review  inspector's note")
    for panel, p in zip(PANELS, probs):
        print(f"{panel['id']}   {str(panel['readings']):<8}  {panel['label']}  {p:.3f}  "
              f"{'yes' if p >= CUTOFF else 'no ':<6}  {panel['defect']}")
    print()
    missed = missed_defects(PANELS, probs, CUTOFF)  # Step 1
    r = recall(PANELS, probs, CUTOFF)  # Step 2
    fp = sum(1 for panel, p in zip(PANELS, probs) if panel["label"] == 0 and p >= CUTOFF)
    print(f"Missed damaged panels (FN): {', '.join(missed) or 'none'}")
    for panel in PANELS:
        if panel["id"] in missed:
            print(f"  {panel['id']}: {panel['defect']}")
    print(f"Recall = {r:.0%}   FP = {fp}")
    decision = release_decision(r, fp, MAX_FP)  # Step 3
    print(f"Release decision: {decision}")
    print()
    caught = sum(1 for panel, p in zip(PANELS, probs) if panel["label"] == 1 and p >= CUTOFF)
    print(f"Your prediction (damaged panels reviewed): {MY_PREDICTION or '(not written)'}")
    print(f"Result: {caught} of 4")


if __name__ == "__main__":
    try:
        main()
    except NotImplementedError as missing:
        print()
        print(f"Stopped: {missing} is not written yet.")
        print("Write that step, then run:  python checks.py")

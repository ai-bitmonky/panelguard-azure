"""Score, probability, action: the label is not used to decide.

The model turns the readings of each panel into a feature, the feature into a score,
the score into a probability, and the probability into an action.
The inspector label is not used for any of this. It is used only at the end, to judge each action.

Run the program:    python starter.py
Check your steps:   python checks.py
"""
import math

# Your prediction, before you write code: "REVIEW" or "NO REVIEW" for panel P102.
MY_PREDICTION = ""

# ---- Given numbers -------------------------------------------------------------------
# Each panel has two sensor readings and an inspector label.
# label 1 = the inspector found a defect. label 0 = the inspector found no defect.
PANELS = [
    {"id": "P101", "readings": (1, 3), "label": 0},
    {"id": "P102", "readings": (2, 4), "label": 0},
    {"id": "P103", "readings": (3, 5), "label": 1},
]
W = 0.50       # weight: the same for every panel
B = -1.25      # bias: the same for every panel
CUTOFF = 0.50  # the action is REVIEW when the probability is at or above this value


# STEP 1 -------------------------------------------------------------------------------
def feature(readings):
    """Return the mean of all readings in the tuple, as a float."""
    return sum(readings) / len(readings)  # add all readings, divide by how many there are
# END STEP 1 ---------------------------------------------------------------------------


# STEP 2 -------------------------------------------------------------------------------
def score(f, w, b):
    """Return the score z = w * f + b."""
    return w * f + b  # weight times feature, plus bias
# END STEP 2 ---------------------------------------------------------------------------


# STEP 3 -------------------------------------------------------------------------------
def probability(z):
    """Return the probability p = 1 / (1 + exp(-z)), not rounded."""
    return 1 / (1 + math.exp(-z))  # the sigmoid: any score becomes a number between 0 and 1
# END STEP 3 ---------------------------------------------------------------------------


# STEP 4 -------------------------------------------------------------------------------
def decide_action(p, cutoff):
    """Return "REVIEW" when p is at or above the cutoff, else "NO REVIEW"."""
    if p >= cutoff:  # at or above the cutoff: a person must look at the panel
        return "REVIEW"
    return "NO REVIEW"  # below the cutoff
# END STEP 4 ---------------------------------------------------------------------------


# STEP 5 -------------------------------------------------------------------------------
def judge(action, label):
    """Return "TP", "FP", "TN" or "FN" for one action and its inspector label."""
    if action == "REVIEW":
        return "TP" if label == 1 else "FP"  # REVIEW: right for a defect, a false alarm for a good panel
    return "FN" if label == 1 else "TN"  # NO REVIEW: a missed defect, or right for a good panel
# END STEP 5 ---------------------------------------------------------------------------


# ---- Given program: uses your five functions -----------------------------------------
def main():
    print("Score, probability, action")
    print(f"w = {W:.2f}   b = {B:.2f}   cutoff = {CUTOFF:.2f}")
    print()
    print("Part 1. The model decides. The label is not used here.")
    print("panel  readings      f      z      p  action")
    actions = {}
    for panel in PANELS:
        f = feature(panel["readings"])  # Step 1
        z = score(f, W, B)  # Step 2
        p = probability(z)  # Step 3
        action = decide_action(p, CUTOFF)  # Step 4
        actions[panel["id"]] = (p, action)
        readings = str(panel["readings"])
        print(f"{panel['id']}   {readings:<8}  {f:5.2f}  {z:5.2f}  {p:5.2f}  {action}")
    print()
    print("Part 2. Now open the inspector labels and judge each action.")
    print("panel  action     label  outcome")
    counts = {"TP": 0, "FP": 0, "TN": 0, "FN": 0}
    for panel in PANELS:
        action = actions[panel["id"]][1]
        outcome = judge(action, panel["label"])  # Step 5
        counts[outcome] += 1
        print(f"{panel['id']}   {action:<9}  {panel['label']}      {outcome}")
    print()
    print("Outcomes: " + "   ".join(f"{k} {v}" for k, v in counts.items()))
    p102, action102 = actions["P102"]
    print()
    print(f"Your prediction for P102: {MY_PREDICTION or '(not written)'}")
    print(f"Result for P102: {action102} (p = {p102:.2f}, cutoff = {CUTOFF:.2f}, label = 0)")


if __name__ == "__main__":
    try:
        main()
    except NotImplementedError as missing:
        print()
        print(f"Stopped: {missing} is not written yet.")
        print("Write that step, then run:  python checks.py")

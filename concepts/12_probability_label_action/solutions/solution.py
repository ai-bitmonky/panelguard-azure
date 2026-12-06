"""Separate probability, label and action: the label does not decide.

The model path turns the readings of each panel into f, z and p.
A cutoff that we choose turns p into an action: REVIEW if p >= cutoff, else NO REVIEW.
The inspector label is not used for any of this. It joins only after the prediction, to judge the action.

Run the program:    python starter.py
Check your steps:   python checks.py
"""
import math

# Your prediction, before you write code: "REVIEW" or "NO REVIEW" for panel P102.
MY_PREDICTION = ""

# ---- Given numbers -------------------------------------------------------------------
# label 1 = the inspector found a defect (damaged). label 0 = no defect (accepted).
PANELS = [
    {"id": "P101", "readings": (1, 3), "label": 0},
    {"id": "P102", "readings": (2, 4), "label": 0},
    {"id": "P103", "readings": (3, 5), "label": 1},
]
W = 0.50       # weight: the same for every panel
B = -1.25      # bias: the same for every panel
CUTOFF = 0.50  # the action is REVIEW when the probability is at or above this value


# ---- Given functions (already written) -----------------------------------------------
def feature(readings):
    """Given: the mean of the readings."""
    return sum(readings) / len(readings)


def score(f, w, b):
    """Given: z = w * f + b."""
    return w * f + b


def probability(z):
    """Given: p = 1 / (1 + exp(-z))."""
    return 1 / (1 + math.exp(-z))


def outcome(action, label):
    """Given: "TP", "FP", "TN" or "FN" for one action and its inspector label."""
    if action == "REVIEW":
        return "TP" if label == 1 else "FP"
    return "FN" if label == 1 else "TN"


# STEP 1 -------------------------------------------------------------------------------
def decide_action(p, cutoff):
    """Return "REVIEW" when p is at or above the cutoff, else "NO REVIEW"."""
    if p >= cutoff:  # at or above the cutoff: a person must look at the panel
        return "REVIEW"
    return "NO REVIEW"  # below the cutoff
# END STEP 1 ---------------------------------------------------------------------------


# STEP 2 -------------------------------------------------------------------------------
def predict(readings, w, b, cutoff):
    """Return {"f", "z", "p", "action"} for one panel. There is no label here."""
    f = feature(readings)  # the mean of the readings
    z = score(f, w, b)  # the score
    p = probability(z)  # the probability of damaged
    return {"f": f, "z": z, "p": p, "action": decide_action(p, cutoff)}  # the decision uses p and the cutoff only
# END STEP 2 ---------------------------------------------------------------------------


# STEP 3 -------------------------------------------------------------------------------
def judge_after(panels, w, b, cutoff):
    """Return {"panel", "action", "label", "outcome"} per panel: decide first, then compare with the label."""
    rows = []
    for panel in panels:
        action = predict(panel["readings"], w, b, cutoff)["action"]  # decided without the label
        rows.append({"panel": panel["id"], "action": action, "label": panel["label"],
                     "outcome": outcome(action, panel["label"])})  # the label joins only now
    return rows
# END STEP 3 ---------------------------------------------------------------------------


# ---- Given program: uses your three functions ----------------------------------------
def main():
    print("Probability, label, action")
    print(f"w = {W:.2f}   b = {B:.2f}   cutoff = {CUTOFF:.2f}")
    print(f"Rule: REVIEW if p >= cutoff. Example: p = 0.44 -> {decide_action(0.44, CUTOFF)}")  # Step 1
    print()
    print("Part 1. The model decides. The label is not used here.")
    print("panel  readings      f      z      p  action")
    for panel in PANELS:
        r = predict(panel["readings"], W, B, CUTOFF)  # Step 2
        print(f"{panel['id']}   {str(panel['readings']):<8}  {r['f']:5.2f}  {r['z']:5.2f}  {r['p']:5.2f}  {r['action']}")
    print()
    print("Part 2. Now open the inspector labels and judge each action.")
    print("panel  action     label  outcome")
    rows = judge_after(PANELS, W, B, CUTOFF)  # Step 3
    counts = {"TP": 0, "FP": 0, "TN": 0, "FN": 0}
    for row in rows:
        counts[row["outcome"]] += 1
        print(f"{row['panel']}   {row['action']:<9}  {row['label']}      {row['outcome']}")
    print()
    print("Outcomes: " + "   ".join(f"{k} {v}" for k, v in counts.items()))
    print()
    p102 = predict(PANELS[1]["readings"], W, B, CUTOFF)
    print(f"Your prediction for P102: {MY_PREDICTION or '(not written)'}")
    print(f"Result for P102: {p102['action']} (p = {p102['p']:.2f}, cutoff = {CUTOFF:.2f}, label = 0)")


if __name__ == "__main__":
    try:
        main()
    except NotImplementedError as missing:
        print()
        print(f"Stopped: {missing} is not written yet.")
        print("Write that step, then run:  python checks.py")

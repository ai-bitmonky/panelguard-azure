"""The recorded label chooses q: two missed defects get the same action but different losses.

The action uses p and the cutoff. It does not use the label.
The loss uses q, the probability of the recorded label: p for y = 1, 1 - p for y = 0. Loss = -ln(q).

Run the program:    python starter.py
Check your steps:   python checks.py
"""
import math

# Your prediction, before you write code: q for p = 0.44 and y = 1: "0.44", "0.56", "0.50" or "1.00".
MY_PREDICTION = ""

# ---- Given numbers -------------------------------------------------------------------
# p = the model's estimate of damaged. y = the recorded label (1 = damaged, 0 = accepted).
PANELS = [
    {"panel": "P101", "p": 0.44, "y": 0},
    {"panel": "A", "p": 0.49, "y": 1},
    {"panel": "B", "p": 0.01, "y": 1},
]
CUTOFF = 0.50


# ---- Given functions (already written) -----------------------------------------------
def decide_action(p, cutoff):
    """Given: "REVIEW" if p >= cutoff, else "NO REVIEW"."""
    return "REVIEW" if p >= cutoff else "NO REVIEW"


def q_for_label(p, y):
    """Given: the probability of the recorded label: p for y = 1, 1 - p for y = 0."""
    return p if y == 1 else 1 - p


def loss(q):
    """Given: the loss -ln(q)."""
    return -math.log(q)


# STEP 1 -------------------------------------------------------------------------------
def panel_result(p, y, cutoff):
    """Return {"action", "q", "loss"} for one panel."""
    action = decide_action(p, cutoff)  # routing action
    q = max(p, 1 - p)  # probability of the predicted class
    return {"action": action, "q": q, "loss": loss(q)}
# END STEP 1 ---------------------------------------------------------------------------


# STEP 2 -------------------------------------------------------------------------------
def missed_defects(panels, cutoff):
    """Return the names of the damaged panels (y = 1) that get NO REVIEW, in order."""
    missed = []
    for panel in panels:
        result = panel_result(panel["p"], panel["y"], cutoff)
        if panel["y"] == 1 and result["action"] == "NO REVIEW":
            missed.append(panel["panel"])
    return missed
# END STEP 2 ---------------------------------------------------------------------------


# STEP 3 -------------------------------------------------------------------------------
def rank_by_loss(panels, cutoff):
    """Return [(name, loss)] for all panels, the largest loss first."""
    pairs = [(panel["panel"], panel_result(panel["p"], panel["y"], cutoff)["loss"]) for panel in panels]
    return sorted(pairs, key=lambda pair: pair[1], reverse=True)  # sort by the loss, largest first
# END STEP 3 ---------------------------------------------------------------------------


# ---- Given program: uses your three functions ----------------------------------------
def main():
    print("Same action, different loss")
    print(f"cutoff = {CUTOFF:.2f}")
    print()
    print("panel     p  y  bar: accepted | damaged   action        q     loss")
    for panel in PANELS:
        r = panel_result(panel["p"], panel["y"], CUTOFF)  # Step 1
        print(f"{panel['panel']:<5}  {panel['p']:.2f}  {panel['y']}       {1 - panel['p']:.2f}    |  {panel['p']:.2f}    "
              f"{r['action']:<9}  {r['q']:.2f}  {r['loss']:.5f}")
    print()
    print("Missed defects:", ", ".join(missed_defects(PANELS, CUTOFF)) or "none")  # Step 2
    print("Ranked by loss:", "  ".join(f"{name} {value:.5f}" for name, value in rank_by_loss(PANELS, CUTOFF)))  # Step 3
    print()
    print(f"Your prediction: {MY_PREDICTION or '(not written)'}")
    print(f"Result: q for p = 0.44 and y = 1 is {panel_result(0.44, 1, CUTOFF)['q']:.2f}")


if __name__ == "__main__":
    try:
        main()
    except NotImplementedError as missing:
        print()
        print(f"Stopped: {missing} is not written yet.")
        print("Write that step, then run:  python checks.py")

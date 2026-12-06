"""Re-score the saved checkpoints on the revised validation set.

Training saved 20 checkpoints (4 learning rates x 5 update counts). Each checkpoint is a fixed
pair (w, b). Validation scores the six revised panels with a checkpoint and adds up the losses.
Validation does not change w and b: there are no gradient updates here.

Run the program:    python starter.py
Check your steps:   python checks.py
"""
import math

# Your prediction, before you write code: P201, P202, P204 and P205 all have f = 3.
# What does the saved model give them? "different" (four different p values),
# "same" (one p value for all four) or "by_label" (low p for accepted, high p for damaged).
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
# One saved checkpoint: learning rate 1.00, after update 100 (N = 3, B = 3, so update 100 ends epoch 100).
SAVED_W = 1.98
SAVED_B = -6.79
# Validation loss sum S of all 20 saved checkpoints: (learning rate, updates) -> S.
LOSS_TABLE = {
    (0.10, 10): 3.902, (0.10, 100): 3.767, (0.10, 300): 3.587, (0.10, 1000): 3.587, (0.10, 5000): 3.587,
    (0.50, 10): 3.871, (0.50, 100): 3.494, (0.50, 300): 3.599, (0.50, 1000): 4.816, (0.50, 5000): 5.969,
    (1.00, 10): 4.235, (1.00, 100): 3.461, (1.00, 300): 3.968, (1.00, 1000): 5.294, (1.00, 5000): 5.969,
    (2.00, 10): 5.153, (2.00, 100): 3.980, (2.00, 300): 5.192, (2.00, 1000): 5.969, (2.00, 5000): 5.969,
}


# ---- Given: from the earlier cards ---------------------------------------------------
def feature(readings):
    """Return the mean of the readings, as a float."""
    return sum(readings) / len(readings)


def probability(z):
    """Return the probability p = 1 / (1 + exp(-z)), not rounded."""
    return 1 / (1 + math.exp(-z))


# STEP 1 -------------------------------------------------------------------------------
def rescore(w, b, panels):
    """Return the list of probabilities p of the panels, in order, for the frozen model (w, b)."""
    probs = []
    for panel in panels:
        z = w * feature(panel["readings"]) + b  # linear score
        probs.append(probability(z))  # sigmoid
    return probs
# END STEP 1 ---------------------------------------------------------------------------


# STEP 2 -------------------------------------------------------------------------------
def validation_loss_sum(probs, labels):
    """Return S, the SUM of the panel losses: -ln(1 - p) for label 0, -ln(p) for label 1."""
    total = 0.0
    for p, y in zip(probs, labels):
        total -= math.log(p) if y == 1 else math.log(1 - p)  # cross-entropy
    return total / len(probs)
# END STEP 2 ---------------------------------------------------------------------------


# STEP 3 -------------------------------------------------------------------------------
def best_checkpoint(table):
    """Return the key (rate, updates) with the lowest S. On a tie, the key with fewer updates."""
    ranked = sorted(table.items(), key=lambda item: (item[1], item[0][1]))  # by loss, then updates
    return ranked[0][0]
# END STEP 3 ---------------------------------------------------------------------------


# ---- Given program: uses your three functions ----------------------------------------
def main():
    print("Re-score the saved checkpoints")
    print(f"Saved checkpoint: w = {SAVED_W:.2f}, b = {SAVED_B:.2f} (frozen)")
    print()
    probs = rescore(SAVED_W, SAVED_B, PANELS)  # Step 1
    labels = [panel["label"] for panel in PANELS]
    print("Part 1. Score each validation panel. w and b do not change.")
    print("panel     f       z       p  label")
    for panel, p in zip(PANELS, probs):
        f = feature(panel["readings"])
        print(f"{panel['id']}   {f:3.1f}  {SAVED_W * f + SAVED_B:6.2f}  {p:6.4f}  {panel['label']}")
    s = validation_loss_sum(probs, labels)  # Step 2
    print(f"S = {s:.6f}   mean = S / {len(PANELS)} = {s / len(PANELS):.6f}")
    print()
    best = best_checkpoint(LOSS_TABLE)  # Step 3
    print("Part 2. Validation loss sum S of all 20 checkpoints (lower is better)")
    rates = sorted({k[0] for k in LOSS_TABLE})
    counts = sorted({k[1] for k in LOSS_TABLE})
    print("rate  " + "".join(f"{u:>8}" for u in counts))
    for r in rates:
        cells = "".join(f"{LOSS_TABLE[(r, u)]:7.3f}{'*' if (r, u) == best else ' '}" for u in counts)
        print(f"{r:4.2f}  {cells}")
    print(f"Lowest S (*): learning rate {best[0]:.2f}, update {best[1]}, S = {LOSS_TABLE[best]:.3f}")
    print(f"Your S for w = {SAVED_W:.2f}, b = {SAVED_B:.2f}: {s:.3f}")
    print()
    tied = sorted({round(p, 4) for panel, p in zip(PANELS, probs) if feature(panel["readings"]) == 3})
    print(f"Your prediction for the four f = 3 panels: {MY_PREDICTION or '(not written)'}")
    print(f"Result: their p values are {tied}")


if __name__ == "__main__":
    try:
        main()
    except NotImplementedError as missing:
        print()
        print(f"Stopped: {missing} is not written yet.")
        print("Write that step, then run:  python checks.py")

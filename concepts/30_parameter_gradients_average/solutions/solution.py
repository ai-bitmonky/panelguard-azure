"""Send each score gradient to w and b, then average over the batch.

The score is z = w * f + b. A panel's score gradient g_z = p - y reaches the weight through f
and the bias through 1. The shared model gets the mean of the panel contributions.
Every contribution uses the same old w and b.

Run the program:    python starter.py
Check your steps:   python checks.py
"""
import math

# Your prediction, before you write code: "1.28", "0.43", "1.68" or "3.84".
MY_PREDICTION = ""

# ---- Given numbers -------------------------------------------------------------------
PANELS = [
    {"id": "P101", "readings": (1, 3), "label": 0, "p_shown": 0.44},
    {"id": "P102", "readings": (2, 4), "label": 0, "p_shown": 0.56},
    {"id": "P103", "readings": (3, 5), "label": 1, "p_shown": 0.68},
]
W = 0.50   # the old weight: the same for every panel in the batch
B = -1.25  # the old bias: the same for every panel in the batch
BATCH = ["P101", "P102", "P103"]  # the panels in this batch


# ---- Given (you built these in earlier cards) ------------------------------------------
def feature(readings):
    """Return the mean of all readings in the tuple, as a float."""
    return sum(readings) / len(readings)


def probability(z):
    """Return the probability p = 1 / (1 + exp(-z)), not rounded."""
    return 1 / (1 + math.exp(-z))


# STEP 1 -------------------------------------------------------------------------------
def panel_gradients(p, y, f):
    """Return the tuple (g_w, g_b) of one panel: g_z = p - y, g_w = g_z * f, g_b = g_z."""
    g_z = p - y  # score gradient of this panel
    return (g_z * f, g_z)  # weight branch: times f (dz/dw = f); bias branch: times 1 (dz/db = 1)
# END STEP 1 ---------------------------------------------------------------------------


# STEP 2 -------------------------------------------------------------------------------
def average_gradients(contributions):
    """Return (G_w, G_b): the mean of the g_w values and the mean of the g_b values in the list of tuples."""
    n = len(contributions)  # number of panels in the batch
    g_w = sum(c[0] for c in contributions) / n  # mean of the weight column
    g_b = sum(c[1] for c in contributions) / n  # mean of the bias column
    return (g_w, g_b)
# END STEP 2 ---------------------------------------------------------------------------


# STEP 3 -------------------------------------------------------------------------------
def batch_gradients(panels, w, b):
    """Return (G_w, G_b) for the panels at full precision. Every panel uses the same w and b."""
    contributions = []
    for panel in panels:
        f = feature(panel["readings"])  # feature of this panel
        p = probability(w * f + b)  # p from the same old w and b for every panel
        contributions.append(panel_gradients(p, panel["label"], f))  # this panel's (g_w, g_b)
    return average_gradients(contributions)  # one mean gradient for the shared model
# END STEP 3 ---------------------------------------------------------------------------


# ---- Given program: uses your three functions ----------------------------------------
def main():
    batch = [panel for panel in PANELS if panel["id"] in BATCH]
    print("Send each score gradient to w and b, then average")
    print(f"old model: w = {W:.2f}, b = {B:.2f}   batch: {', '.join(BATCH)}   N = {len(batch)}")
    print()
    print("Part 1. Worksheet probabilities (2 decimals)")
    print("panel    f     p  y    g_z    g_w = g_z x f   g_b = g_z")
    rows = []
    for panel in batch:
        f = feature(panel["readings"])
        p, y = panel["p_shown"], panel["label"]
        g_w, g_b = panel_gradients(p, y, f)  # Step 1
        rows.append((g_w, g_b))
        print(f"{panel['id']}   {f:3.0f}  {p:4.2f}  {y}  {p - y:5.2f}   {g_w:13.2f}   {g_b:9.2f}")
    big_w, big_b = average_gradients(rows)  # Step 2
    print(f"sum g_w = {sum(r[0] for r in rows):.2f}   G_w = {big_w:.6f}  (worksheet shows {big_w:.2f})")
    print(f"sum g_b = {sum(r[1] for r in rows):.2f}   G_b = {big_b:.6f}  (worksheet shows {big_b:.2f})")
    print()
    print("Part 2. Full precision: p computed from w and b")
    full_w, full_b = batch_gradients(batch, W, B)  # Step 3
    print(f"G_w = {full_w:.6f}   G_b = {full_b:.6f}")
    print()
    print(f"Your prediction for G_w: {MY_PREDICTION or '(not written)'}")
    print(f"Result: G_w = {big_w:.2f} on the worksheet, {full_w:.6f} at full precision.")


if __name__ == "__main__":
    try:
        main()
    except NotImplementedError as missing:
        print()
        print(f"Stopped: {missing} is not written yet.")
        print("Write that step, then run:  python checks.py")

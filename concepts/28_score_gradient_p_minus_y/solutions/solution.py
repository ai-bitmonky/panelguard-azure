"""Score gradient of each panel: three local slopes give g_z = p - y.

The loss uses q, the probability of the recorded label: q = p if y = 1, otherwise q = 1 - p.
The chain rule multiplies three local slopes along the path z -> p -> q -> L.
For every panel the product is the short form p - y.

Run the program:    python starter.py
Check your steps:   python checks.py
"""
import math

# Your prediction, before you write code: "positive", "negative" or "zero" for P103.
MY_PREDICTION = ""

# ---- Given numbers -------------------------------------------------------------------
# p: the worksheet probability of damage (2 decimals). y: the inspector label (1 = damaged, 0 = accepted).
PANELS = [
    {"id": "P101", "p": 0.44, "y": 0},
    {"id": "P102", "p": 0.56, "y": 0},
    {"id": "P103", "p": 0.68, "y": 1},
]


# STEP 1 -------------------------------------------------------------------------------
def q_slope(y):
    """Return dq/dp: 1 when y = 1 (q = p), and -1 when y = 0 (q = 1 - p)."""
    return 1 if y == 1 else -1  # q = p has slope 1; q = 1 - p has slope -1
# END STEP 1 ---------------------------------------------------------------------------


# STEP 2 -------------------------------------------------------------------------------
def score_gradient(p, y):
    """Return g_z = (dp/dz) * (dq/dp) * (dL/dq), with q = p if y = 1, otherwise 1 - p."""
    q = p if y == 1 else 1 - p  # probability of the recorded label
    dp_dz = p * (1 - p)  # slope of the sigmoid
    dl_dq = -1 / q  # slope of the loss -ln(q)
    return dp_dz * q_slope(y) * dl_dq  # chain rule: multiply the three local slopes
# END STEP 2 ---------------------------------------------------------------------------


# STEP 3 -------------------------------------------------------------------------------
def suggestion(g_z):
    """Return "LOWER" when g_z > 0, "RAISE" when g_z < 0, and "KEEP" when g_z == 0."""
    if g_z > 0:
        return "LOWER"  # a lower score gives a lower loss for this panel
    if g_z < 0:
        return "RAISE"  # a higher score gives a lower loss for this panel
    return "KEEP"  # no change of the score lowers this loss
# END STEP 3 ---------------------------------------------------------------------------


# ---- Given program: uses your three functions ----------------------------------------
def main():
    print("Score gradient of each panel, backward from the loss")
    print("panel     p  y      q  dp/dz  dq/dp    dL/dq     g_z   p - y  the score should")
    gz = {}
    for panel in PANELS:
        p, y = panel["p"], panel["y"]
        q = p if y == 1 else 1 - p
        dq = q_slope(y)  # Step 1
        g = score_gradient(p, y)  # Step 2
        gz[panel["id"]] = g
        print(f"{panel['id']}   {p:4.2f}  {y}   {q:4.2f}  {p * (1 - p):5.4f}  {dq:5d}  {-1 / q:7.4f}  "
              f"{g:6.2f}  {p - y:6.2f}  {suggestion(g)}")  # Step 3
    print()
    print("The column g_z equals the column p - y for every panel.")
    print(f"Your prediction for P103: {MY_PREDICTION or '(not written)'}")
    print(f"Result for P103: g_z = {gz['P103']:.2f}")


if __name__ == "__main__":
    try:
        main()
    except NotImplementedError as missing:
        print()
        print(f"Stopped: {missing} is not written yet.")
        print("Write that step, then run:  python checks.py")

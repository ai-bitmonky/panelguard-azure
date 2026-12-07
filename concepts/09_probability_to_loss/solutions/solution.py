"""Turn a probability into a loss: q is the probability of the recorded label, loss = -ln(q).

p is the model's probability that the panel is damaged (label 1).
The recorded label y chooses q: y = 1 gives q = p, y = 0 gives q = 1 - p.
The loss -ln(q) is a penalty: 0 when q = 1, large when q is small.

Run the program:    python starter.py
Check your steps:   python checks.py
"""
import math

# Your prediction, before you write code: is the loss small for p = 0.90 and y = 0? "yes" or "no".
MY_PREDICTION = ""

# ---- Given numbers -------------------------------------------------------------------
# (p, y): the model's probability of damaged, and the label that the inspector recorded.
CASES = [
    (0.90, 0),
    (0.50, 0),
    (0.10, 0),
    (0.90, 1),
]


# STEP 1 -------------------------------------------------------------------------------
def loss(q):
    """Return the loss -ln(q), not rounded."""
    return -math.log(q)  # the natural logarithm; the minus sign makes the penalty positive
# END STEP 1 ---------------------------------------------------------------------------


# STEP 2 -------------------------------------------------------------------------------
def q_for_label(p, y):
    """Return the probability of the recorded label: p when y = 1, 1 - p when y = 0."""
    return p if y == 1 else 1 - p  # the recorded label chooses the side of the probability bar
# END STEP 2 ---------------------------------------------------------------------------


# STEP 3 -------------------------------------------------------------------------------
def loss_rows(cases):
    """Return one dict {"p", "y", "q", "loss"} per (p, y) pair, in the same order."""
    rows = []
    for p, y in cases:
        q = q_for_label(p, y)  # first the probability of the recorded label
        rows.append({"p": p, "y": y, "q": q, "loss": loss(q)})  # then its penalty
    return rows
# END STEP 3 ---------------------------------------------------------------------------


# ---- Given program: uses your three functions ----------------------------------------
def main():
    print("Probability to loss")
    print()
    print("Part 1. loss = -ln(q)")
    for q in (0.10, 0.50, 1.00):
        print(f"q = {q:.2f}  ->  loss = {loss(q) + 0.0:.3f}")  # Step 1 (+ 0.0 prints -0.0 as 0.0)
    print()
    print("Part 2. Records: the recorded label chooses q")
    print("   p  y     q   loss")
    q_for_label(*CASES[0])  # Step 2 on its own first: a missing Step 2 is named before Step 3
    rows = loss_rows(CASES)  # Steps 2 and 3
    for row in rows:
        print(f"{row['p']:.2f}  {row['y']}  {row['q']:.2f}  {row['loss']:.3f}")
    print()
    first = rows[0]
    print(f"Your prediction: {MY_PREDICTION or '(not written)'}")
    print(f"Result for p = {first['p']:.2f}, y = {first['y']}: q = {first['q']:.2f}, loss = {first['loss']:.3f}")


if __name__ == "__main__":
    try:
        main()
    except NotImplementedError as missing:
        print()
        print(f"Stopped: {missing} is not written yet.")
        print("Write that step, then run:  python checks.py")

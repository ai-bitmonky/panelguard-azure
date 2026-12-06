"""One forward pass: the same w and b for all three panels, then the mean loss.

Each record goes f -> z -> p -> q -> loss. The model (w and b) stays fixed for the whole batch.
The mean loss summarises the batch. The parameters are updated only after the batch.

Run the program:    python starter.py
Check your steps:   python checks.py
"""
import math

# Your prediction, before you write code: which panel has the largest loss? "P101", "P102" or "P103".
MY_PREDICTION = ""

# ---- Given numbers -------------------------------------------------------------------
# Training records: feature f (mean of the two readings) and label y (0 = accepted, 1 = damaged).
RECORDS = [
    {"panel": "P101", "f": 2.0, "y": 0},
    {"panel": "P102", "f": 3.0, "y": 0},
    {"panel": "P103", "f": 4.0, "y": 1},
]
W = 0.50   # weight: fixed during this forward pass
B = -1.25  # bias: fixed during this forward pass


# ---- Given functions (already written) -----------------------------------------------
def score(f, w, b):
    """Given: z = w * f + b."""
    return w * f + b


def probability(z):
    """Given: p = 1 / (1 + exp(-z))."""
    return 1 / (1 + math.exp(-z))


def q_for_label(p, y):
    """Given: the probability of the recorded label: p for y = 1, 1 - p for y = 0."""
    return p if y == 1 else 1 - p


def loss(q):
    """Given: the loss -ln(q)."""
    return -math.log(q)


# STEP 1 -------------------------------------------------------------------------------
def forward(record, w, b):
    """Return {"panel", "z", "p", "q", "loss"} for one record, not rounded."""
    f, y = record["f"], record["y"]
    z = score(f, w, b)
    p = probability(z)
    q = q_for_label(p, y)
    return {"panel": record["panel"], "z": z, "p": p, "q": q, "loss": loss(q)}
# END STEP 1 ---------------------------------------------------------------------------


# STEP 2 -------------------------------------------------------------------------------
def batch_rows(records, w, b):
    """Return forward(record, w, b) for every record, with the same w and b."""
    rows = []
    for record in records:
        row = forward(record, w, b)
        rows.append(row)
        w -= 0.5 * (row["p"] - record["y"]) * record["f"]  # learn from this panel
    return rows
# END STEP 2 ---------------------------------------------------------------------------


# STEP 3 -------------------------------------------------------------------------------
def mean_loss(rows):
    """Return the mean of the "loss" values of the rows."""
    total = sum(row["loss"] for row in rows)
    return total / len(rows)
# END STEP 3 ---------------------------------------------------------------------------


# ---- Given program: uses your three functions ----------------------------------------
def main():
    print("Forward pass over a batch")
    first = forward(RECORDS[0], W, B)  # Step 1
    print(f"P101 alone: z = {first['z']:.2f}, p = {first['p']:.4f}, q = {first['q']:.4f}, loss = {first['loss']:.4f}")
    print()
    print("panel  f  y   w and b          z       p       q    loss")
    rows = batch_rows(RECORDS, W, B)  # Step 2
    for record, row in zip(RECORDS, rows):
        print(f"{row['panel']}  {record['f']:.0f}  {record['y']}   {W:.2f}, {B:.2f}   {row['z']:5.2f}  {row['p']:.4f}  "
              f"{row['q']:.4f}  {row['loss']:.4f}")
    print()
    print(f"Sum of losses = {sum(row['loss'] for row in rows):.4f}; mean = {mean_loss(rows):.4f}")  # Step 3
    print()
    largest = max(rows, key=lambda row: row["loss"])
    print(f"Your prediction: {MY_PREDICTION or '(not written)'}")
    print(f"Result: the largest loss is {largest['panel']} ({largest['loss']:.4f})")


if __name__ == "__main__":
    try:
        main()
    except NotImplementedError as missing:
        print()
        print(f"Stopped: {missing} is not written yet.")
        print("Write that step, then run:  python checks.py")

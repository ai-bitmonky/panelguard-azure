"""A class weight changes the gradient and the parameter update.

A two-record demonstration batch: CW-A (accepted, f = 1) and CW-D (damaged, f = 2).
Start: w = 0, b = 0 (b stays fixed), so p = 0.50 for both. Learning rate alpha = 0.10.
Use the class weights of the earlier training pool, 1 : 99. Do not recalculate them from these two rows.

Run the program:    python starter.py
Check your steps:   python checks.py
"""
import math

# Your prediction, before you write code: after the WEIGHTED update, does p of the accepted record CW-A
# go "up", "down" or stay "unchanged"?
MY_PREDICTION = ""

# ---- Given numbers -------------------------------------------------------------------
BATCH = [
    {"id": "CW-A", "f": 1.0, "y": 0},  # accepted
    {"id": "CW-D", "f": 2.0, "y": 1},  # damaged
]
W_START, B = 0.0, 0.0  # b is fixed in this demonstration
ALPHA = 0.10           # learning rate
CLASS_WEIGHTS = {0: 1.0, 1: 99.0}  # loss weight per class: accepted 1, damaged 99


# ---- Given: probability and the per-record gradient ---------------------------------
def probability(w, b, f):
    return 1 / (1 + math.exp(-(w * f + b)))


def record_gradient(p, y, f):
    """The gradient of one record's loss with respect to w: (p - y) * f."""
    return (p - y) * f


# STEP 1 -------------------------------------------------------------------------------
def record_weights(labels, class_weights):
    """Return a list with the class weight of each record's label, in the same order."""
    weights = []
    for y in labels:
        weights.append(class_weights[y])  # class weight of this record
    return weights
# END STEP 1 ---------------------------------------------------------------------------


# STEP 2 -------------------------------------------------------------------------------
def weighted_gradient(gradients, weights):
    """Return sum(a_i * g_i) / sum(a_i): the weighted mean gradient of the batch."""
    total = sum(a * g for a, g in zip(weights, gradients))  # weighted gradients
    return total / len(gradients)  # average over the batch
# END STEP 2 ---------------------------------------------------------------------------


# STEP 3 -------------------------------------------------------------------------------
def one_update(w, b, alpha, batch, class_weights):
    """Do one weighted gradient step for w (b stays fixed). Return the new w."""
    grads = [record_gradient(probability(w, b, r["f"]), r["y"], r["f"]) for r in batch]  # all from the old w
    weights = record_weights([r["y"] for r in batch], class_weights)  # Step 1
    return w - alpha * weighted_gradient(grads, weights)  # step against the gradient
# END STEP 3 ---------------------------------------------------------------------------


# ---- Given program: uses your three functions ----------------------------------------
def main():
    print(f"Start: w = {W_START:.2f}, b = {B:.2f} (fixed), alpha = {ALPHA:.2f}")
    print("record   f  y     p   gradient (p - y) f")
    for r in BATCH:
        p = probability(W_START, B, r["f"])
        print(f"{r['id']:<6} {r['f']:3.0f}  {r['y']}  {p:.2f}   {record_gradient(p, r['y'], r['f']):+.2f}")
    grads = [record_gradient(probability(W_START, B, r["f"]), r["y"], r["f"]) for r in BATCH]
    print()
    rows = []
    for name, cw in (("unweighted", {0: 1.0, 1: 1.0}), ("weighted", CLASS_WEIGHTS)):
        weights = record_weights([r["y"] for r in BATCH], cw)  # Step 1
        g = weighted_gradient(grads, weights)  # Step 2
        w_new = one_update(W_START, B, ALPHA, BATCH, cw)  # Step 3
        rows.append((name, w_new))
        print(f"{name:<10} weights {weights}  G = {g:+.4f}  w_new = {W_START:.2f} - {ALPHA:.2f} x ({g:+.4f}) = {w_new:.4f}")
    print()
    print("After the update     " + "   ".join(f"{name} p" for name, _ in rows))
    for r in BATCH:
        print(f"  {r['id']:<6} {'(accepted)' if r['y'] == 0 else '(damaged) '}   "
              + "   ".join(f"{probability(w, B, r['f']):10.4f}" for _, w in rows))
    p_before = probability(W_START, B, BATCH[0]["f"])
    p_after = probability(rows[1][1], B, BATCH[0]["f"])
    print()
    print(f"Your prediction for CW-A: {MY_PREDICTION or '(not written)'}")
    print(f"Result: p of CW-A goes from {p_before:.4f} to {p_after:.4f} after the weighted update")


if __name__ == "__main__":
    try:
        main()
    except NotImplementedError as missing:
        print()
        print(f"Stopped: {missing} is not written yet.")
        print("Write that step, then run:  python checks.py")

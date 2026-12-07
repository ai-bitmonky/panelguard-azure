"""Probe the slope before an update: forward and central differences, then reset the weight.

J(w) is the batch-mean loss of the three records with b fixed at -1.25.
Forward difference: (J(w + d) - J(w)) / d. Central difference: (J(w + d) - J(w - d)) / (2 d).
The trial values of w are probes. After the probe, the parameters must be unchanged.

Run the program:    python starter.py
Check your steps:   python checks.py
"""
import math

# Your prediction, before you write code: is the trial w = 0.51 the new trained weight? "yes" or "no".
MY_PREDICTION = ""

# ---- Given numbers -------------------------------------------------------------------
F = [2, 3, 4]  # training records: features
Y = [0, 0, 1]  # training records: labels
PARAMS = {"w": 0.50, "b": -1.25}  # the current parameters
DELTA = 0.01


# ---- Given function (already written) ------------------------------------------------
def loss_at(params):
    """Given: the batch-mean loss of the three records for params = {"w": ..., "b": ...}."""
    total = 0.0
    for f, y in zip(F, Y):
        p = 1 / (1 + math.exp(-(params["w"] * f + params["b"])))
        total += -(y * math.log(p) + (1 - y) * math.log(1 - p))
    return total / len(F)


# STEP 1 -------------------------------------------------------------------------------
def forward_difference(J, w, delta):
    """Return (J(w + delta) - J(w)) / delta."""
    return (J(w + delta) - J(w)) / delta  # one point to the right of w
# END STEP 1 ---------------------------------------------------------------------------


# STEP 2 -------------------------------------------------------------------------------
def central_difference(J, w, delta):
    """Return (J(w + delta) - J(w - delta)) / (2 * delta)."""
    return (J(w + delta) - J(w - delta)) / (2 * delta)  # one point on each side, 2 * delta apart
# END STEP 2 ---------------------------------------------------------------------------


# STEP 3 -------------------------------------------------------------------------------
def probe(params, delta):
    """Return {"forward", "central"} for the weight of params. params stays unchanged."""
    def J(w):
        return loss_at({**params, "w": w})  # a copy with the trial w; the real params do not change
    w = params["w"]
    return {"forward": forward_difference(J, w, delta), "central": central_difference(J, w, delta)}
# END STEP 3 ---------------------------------------------------------------------------


# ---- Given program: uses your three functions ----------------------------------------
def main():
    print("Probe the slope of w")
    b = PARAMS["b"]

    def J(w):
        return loss_at({"w": w, "b": b})

    w = PARAMS["w"]
    print(f"Training records: f = {F}, y = {Y}; b fixed at {b:.2f}")
    for trial in (w + DELTA, w, w - DELTA):
        print(f"w = {trial:.4f}  ->  J = {J(trial):.9f}")
    print(f"Forward difference = {forward_difference(J, w, DELTA):.6f}")  # Step 1
    print(f"Central difference = {central_difference(J, w, DELTA):.6f}")  # Step 2
    print()
    result = probe(PARAMS, DELTA)  # Step 3
    print(f"Your probe: forward {result['forward']:.6f}, central {result['central']:.6f}")
    print(f"Parameters after the probe: w = {PARAMS['w']:.2f}, b = {PARAMS['b']:.2f}")
    print()
    print(f"Your prediction: {MY_PREDICTION or '(not written)'}")
    print(f"Result: after the probe w = {PARAMS['w']:.2f}, not the trial {w + DELTA:g}.")


if __name__ == "__main__":
    try:
        main()
    except NotImplementedError as missing:
        print()
        print(f"Stopped: {missing} is not written yet.")
        print("Write that step, then run:  python checks.py")

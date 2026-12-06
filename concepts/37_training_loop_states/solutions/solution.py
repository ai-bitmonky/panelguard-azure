"""The training loop: forward pass, fresh gradients, update, and again.

One training step: a forward pass at the current state, fresh gradients at the current state,
and one update of w and b together. The loop repeats the step.
The worksheet rounds every arithmetic operation to 2 decimals, half up.

Run the program:    python starter.py
Check your steps:   python checks.py
"""
import math
from decimal import Decimal, ROUND_HALF_UP

# Your prediction, before you write code: "0.54", "0.60", "0.50" or "0.00" (mean loss of State 2).
MY_PREDICTION = ""

# ---- Given numbers -------------------------------------------------------------------
PANELS = [
    {"id": "P101", "readings": (1, 3), "label": 0},
    {"id": "P102", "readings": (2, 4), "label": 0},
    {"id": "P103", "readings": (3, 5), "label": 1},
]
W0, B0 = 0.50, -1.25  # State 0
ETA = 0.50            # learning rate
N_UPDATES = 2         # number of training steps


# ---- Given (you built these in earlier cards) ------------------------------------------
def round_half_up(x):
    """Return x rounded to 2 decimals; a midpoint goes away from zero."""
    return float(Decimal(str(x)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def ws_panel(panel, w, b):
    """Worksheet forward pass of one panel: return (f, p, loss)."""
    f = sum(panel["readings"]) / len(panel["readings"])
    z = round_half_up(round_half_up(w * f) + b)
    p = round_half_up(1 / round_half_up(1 + round_half_up(math.exp(-z))))
    q = p if panel["label"] == 1 else round_half_up(1 - p)
    return f, p, round_half_up(-math.log(q))


def ws_contributions(p, y, f):
    """Return (g_w, g_b) of one panel: g_z = round(p - y), g_w = round(g_z * f), g_b = g_z."""
    g_z = round_half_up(p - y)
    return (round_half_up(g_z * f), g_z)


def ws_mean(values):
    """Return round(round(sum of the values) / number of values)."""
    return round_half_up(round_half_up(sum(values)) / len(values))


def ws_step(old, grad, eta):
    """Return round(old - step) with step = round(eta * grad)."""
    return round_half_up(old - round_half_up(eta * grad))


# STEP 1 -------------------------------------------------------------------------------
def mean_loss(w, b):
    """Return the worksheet mean loss of all PANELS at the state (w, b): ws_mean of the panel losses."""
    losses = [ws_panel(panel, w, b)[2] for panel in PANELS]  # forward pass of every panel at this state
    return ws_mean(losses)  # rounded sum, divided by 3, rounded
# END STEP 1 ---------------------------------------------------------------------------


# STEP 2 -------------------------------------------------------------------------------
def gradients(w, b):
    """Return (G_w, G_b) at the state (w, b): contributions from fresh p of every panel, then ws_mean of each column."""
    rows = []
    for panel in PANELS:
        f, p, _ = ws_panel(panel, w, b)  # fresh p at this state
        rows.append(ws_contributions(p, panel["label"], f))  # (g_w, g_b) of this panel
    return (ws_mean([r[0] for r in rows]), ws_mean([r[1] for r in rows]))
# END STEP 2 ---------------------------------------------------------------------------


# STEP 3 -------------------------------------------------------------------------------
def train(w, b, eta, n_updates):
    """Return the list of states [(w, b, mean_loss)], from the start state to the state after n_updates."""
    states = [(w, b, mean_loss(w, b))]  # State 0
    for _ in range(n_updates):
        g_w, g_b = gradients(w, b)  # both gradients from the same, current state
        w, b = ws_step(w, g_w, eta), ws_step(b, g_b, eta)  # one update of w and b together
        states.append((w, b, mean_loss(w, b)))  # forward pass at the new state
    return states
# END STEP 3 ---------------------------------------------------------------------------


# ---- Given program: uses your three functions ----------------------------------------
def main():
    print("The training loop (worksheet lane)")
    print(f"State 0: w = {W0:.2f}, b = {B0:.2f}   eta = {ETA:.2f}   updates = {N_UPDATES}")
    print()
    print(f"Step 1  mean loss at State 0 = {mean_loss(W0, B0):.2f}")
    g_w, g_b = gradients(W0, B0)
    print(f"Step 2  gradients at State 0: G_w = {g_w:.2f}, G_b = {g_b:.2f}")
    print()
    print("Step 3  state      w      b   mean loss   losses P101, P102, P103")
    states = train(W0, B0, ETA, N_UPDATES)
    for i, (w, b, loss) in enumerate(states):
        each = ", ".join(f"{ws_panel(panel, w, b)[2]:.2f}" for panel in PANELS)
        print(f"        {i:5d}  {w:5.2f}  {b:5.2f}  {loss:10.2f}   {each}")
    print()
    print(f"Your prediction for State 2: {MY_PREDICTION or '(not written)'}")
    if len(states) > 2:
        print(f"Result: State 2 has the mean loss {states[2][2]:.2f}.")


if __name__ == "__main__":
    try:
        main()
    except NotImplementedError as missing:
        print()
        print(f"Stopped: {missing} is not written yet.")
        print("Write that step, then run:  python checks.py")

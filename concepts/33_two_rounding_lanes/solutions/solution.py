"""Two rounding lanes: the same update gives w = 0.286667 or w = 0.28.

Update rule: new = old - alpha * G.
Exact lane: no rounding inside the calculation.
Worksheet lane: every arithmetic operation is rounded to 2 decimals, half up.

Run the program:    python starter.py
Check your steps:   python checks.py
"""
from decimal import Decimal, ROUND_HALF_UP

# Your prediction, before you write code: "0.29", "0.28", "0.286667" or "0.30".
MY_PREDICTION = ""

# ---- Given numbers -------------------------------------------------------------------
W = 0.50       # old weight
B = -1.25      # old bias
ALPHA = 0.50   # learning rate
G_W = 1.28 / 3  # mean weight gradient (sum of the contributions 0.88 + 1.68 - 1.28, divided by 3)
G_B = 0.68 / 3  # mean bias gradient (sum of the contributions 0.44 + 0.56 - 0.32, divided by 3)


# STEP 1 -------------------------------------------------------------------------------
def round_half_up(x):
    """Return x rounded to 2 decimals; a midpoint goes away from zero (0.215 -> 0.22, -0.085 -> -0.09)."""
    exact = Decimal(str(x))  # str() gives the short decimal text, for example "0.215"
    return float(exact.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))  # 2 decimals, midpoints away from zero
# END STEP 1 ---------------------------------------------------------------------------


# STEP 2 -------------------------------------------------------------------------------
def exact_update(old, grad, alpha):
    """Return old - alpha * grad, not rounded (the exact lane)."""
    return old - alpha * grad  # one step against the gradient
# END STEP 2 ---------------------------------------------------------------------------


# STEP 3 -------------------------------------------------------------------------------
def worksheet_update(old, grad, alpha):
    """Worksheet lane: round grad, then round alpha * grad, then round old - step. Return the new value."""
    g = round_half_up(grad)  # the gradient as the worksheet shows it, for example 0.43
    step = round_half_up(alpha * g)  # the step, rounded: 0.50 x 0.43 = 0.215 -> 0.22
    return round_half_up(old - step)  # the new value, rounded: 0.50 - 0.22 = 0.28
# END STEP 3 ---------------------------------------------------------------------------


# ---- Given program: uses your three functions ----------------------------------------
def main():
    print("Two rounding lanes for one update")
    print(f"w = {W:.2f}   b = {B:.2f}   alpha = {ALPHA:.2f}   G_w = 1.28/3 = {G_W:.6f}   G_b = 0.68/3 = {G_B:.6f}")
    print()
    print("Step 1  half up: " + "   ".join(f"{x} -> {round_half_up(x):.2f}" for x in (0.215, 0.115, -0.085)))
    print()
    print("Exact lane (no rounding inside)")
    w_exact = exact_update(W, G_W, ALPHA)  # Step 2
    b_exact = exact_update(B, G_B, ALPHA)  # Step 2
    print(f"  w_new = {W:.2f} - {ALPHA:.2f} x {G_W:.6f} = {w_exact:.6f}")
    print(f"  b_new = {B:.2f} - {ALPHA:.2f} x {G_B:.6f} = {b_exact:.6f}")
    print()
    print("Worksheet lane (every operation rounded to 2 decimals, half up)")
    w_sheet = worksheet_update(W, G_W, ALPHA)  # Step 3
    b_sheet = worksheet_update(B, G_B, ALPHA)  # Step 3
    for name, old, grad, new in (("w", W, G_W, w_sheet), ("b", B, G_B, b_sheet)):
        g = round_half_up(grad)
        print(f"  G = {g:.2f}   step = {ALPHA:.2f} x {g:.2f} = {ALPHA * g:.4g} -> {round_half_up(ALPHA * g):.2f}"
              f"   {name}_new = {old:.2f} - {round_half_up(ALPHA * g):.2f} = {new:.2f}")
    print()
    print(f"The exact w_new {w_exact:.6f} rounds to {round_half_up(w_exact):.2f}. The worksheet lane gives {w_sheet:.2f}.")
    print(f"Your prediction for the worksheet w: {MY_PREDICTION or '(not written)'}")
    print(f"Result: exact state w = {w_exact:.6f}, b = {b_exact:.6f}; worksheet state w = {w_sheet:.2f}, b = {b_sheet:.2f}.")


if __name__ == "__main__":
    try:
        main()
    except NotImplementedError as missing:
        print()
        print(f"Stopped: {missing} is not written yet.")
        print("Write that step, then run:  python checks.py")

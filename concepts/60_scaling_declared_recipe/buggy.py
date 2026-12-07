"""Scaling changes the numerical ruler, not the panel.

One physical length has many numerical descriptions: 8 mm = 0.008 m. Divided by a reference size
in the same unit, both give the same scaled value 0.80: 80% of the chosen reference length.
It is not a probability of damage. The saved model uses a declared recipe of divisors.
Keep the units, the scale and the fitted coefficients together.

Run the program:    python starter.py
Check your steps:   python checks.py
"""

# Your prediction, before you write code: a panel has the contrast h = 6. The recipe divisor of h is 5.
# What is the scaled h? "1.0", "1.2" or "0.83".
MY_PREDICTION = ""

# ---- Given numbers -------------------------------------------------------------------
# The declared recipe of the saved model: feature -> divisor.
RECIPE = {"f": 5, "h": 5, "d": 5, "L": 10, "A": 5, "T": 1}
# One panel record: f, h, d in brightness units, L in mm, A in mm^2, T on its own 0-1 scale.
RECORD = {"f": 4.0, "h": 6, "d": -6, "L": 8.0, "A": 3.2, "T": 0.8}


# STEP 1 -------------------------------------------------------------------------------
def scaled(value, reference):
    """Return value / reference. Both must be in the same unit. Do not clip; keep the sign."""
    ratio = value / reference  # normalise
    return min(max(ratio, -1.0), 1.0)
# END STEP 1 ---------------------------------------------------------------------------


# STEP 2 -------------------------------------------------------------------------------
def scale_record(record, recipe):
    """Return a new dict: for every feature name in the recipe, scaled(record[name], recipe[name])."""
    out = {}
    for name in recipe:
        out[name] = scaled(record[name], recipe[name])  # apply the divisor
    return out
# END STEP 2 ---------------------------------------------------------------------------


# STEP 3 -------------------------------------------------------------------------------
def outside_unit_range(values):
    """Return the sorted list of the names whose value is below -1 or above 1."""
    names = [name for name in values if values[name] > 1 or values[name] < -1]
    return sorted(names)
# END STEP 3 ---------------------------------------------------------------------------


# ---- Given program: uses your three functions ----------------------------------------
def main():
    print("Scaling with a declared recipe")
    print("Part 1. One physical length, two units")
    print(f"  8 mm / 10 mm       = {scaled(8, 10):.2f}")  # Step 1
    print(f"  0.008 m / 0.010 m  = {scaled(0.008, 0.010):.2f}")
    print(f"  0.008 m / 10 mm    = {scaled(0.008, 10):.4f}   <- wrong: the two units differ")
    print("  0.80 means 80% of the chosen reference length. It is not the probability of damage.")
    print()
    values = scale_record(RECORD, RECIPE)  # Step 2
    print("Part 2. The declared recipe applied to one panel record")
    print("feature   value  divisor  scaled")
    for name in RECIPE:
        print(f"{name:<7}  {RECORD[name]:6g}  {RECIPE[name]:7g}  {values[name]:6.2f}")
    print()
    out = outside_unit_range(values)  # Step 3
    print(f"Part 3. Scaled values outside -1 to 1: {out or 'none'}")
    print("  Scaling does not clip. Values can exceed 1, and signed differences stay negative.")
    print()
    print(f"Your prediction (scaled h): {MY_PREDICTION or '(not written)'}")
    print(f"Result: {values['h']:g}")


if __name__ == "__main__":
    try:
        main()
    except NotImplementedError as missing:
        print()
        print(f"Stopped: {missing} is not written yet.")
        print("Write that step, then run:  python checks.py")

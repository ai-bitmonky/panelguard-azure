"""Standardize a new value with the mean and spread saved from training.

Standardizing means: subtract the training mean, then divide by the training spread (standard deviation).
The mean and the spread are calculated once, from the training records, and saved.
Every later record (validation, test, live) uses the same saved values.

Run the program:    python starter.py
Check your steps:   python checks.py
"""
import math

# Your prediction, before you write code: the standardized length of a new 8 mm crack line.
# Write one of: "0.80", "2.81", "3.34", "6.74"
MY_PREDICTION = ""

# ---- Given numbers -------------------------------------------------------------------
# Line length L (mm) of the 32 training records: 12 x 0.2, 8 x 0.4, 8 x 0.6, then 6, 7, 8, 9.
TRAIN_LENGTHS = [0.2] * 12 + [0.4] * 8 + [0.6] * 8 + [6.0, 7.0, 8.0, 9.0]

# New records that arrive after training. They never change the saved mean and spread.
NEW_PANELS = [
    {"id": "R601", "length_mm": 0.4},
    {"id": "R602", "length_mm": 0.8},
    {"id": "R605", "length_mm": 0.3},
    {"id": "R606", "length_mm": 8.0},
]
FIXED_REFERENCE_MM = 10.0  # the other recipe: divide by a fixed reference length of 10 mm


# ---- Given: calculate and save the training mean and spread (done once) -------------
def fit_scale(train_values):
    """Return (mean, spread) of the training values. The spread is the standard deviation with N."""
    n = len(train_values)
    mean = sum(train_values) / n
    spread = math.sqrt(sum((v - mean) ** 2 for v in train_values) / n)
    return mean, spread


SAVED_MEAN, SAVED_SPREAD = fit_scale(TRAIN_LENGTHS)  # 1.2625 mm and about 2.395536 mm


# STEP 1 -------------------------------------------------------------------------------
def standardize(value, mean, spread):
    """Return (value - mean) / spread. A spread of 0 gives 0.0 (constant-feature rule)."""
    if spread == 0:  # the column was constant in training: it carries no information
        return 0.0
    return (value - mean) / spread  # how many training spreads the value is above the mean
# END STEP 1 ---------------------------------------------------------------------------


# STEP 2 -------------------------------------------------------------------------------
def standardize_batch(values, mean, spread):
    """Return a new list: each value standardized with the given saved mean and spread."""
    return [standardize(v, mean, spread) for v in values]  # the same saved ruler for every value
# END STEP 2 ---------------------------------------------------------------------------


# STEP 3 -------------------------------------------------------------------------------
def apply_recipe(value, recipe):
    """Return the model input for one value with a recipe dict of kind "fixed" or "standardized"."""
    if recipe["kind"] == "fixed":  # fixed division: value / reference
        return value / recipe["reference"]
    if recipe["kind"] == "standardized":  # standardization with the saved training values
        return standardize(value, recipe["mean"], recipe["spread"])
    raise ValueError(f"unknown recipe kind: {recipe['kind']}")  # never guess a recipe
# END STEP 3 ---------------------------------------------------------------------------


# ---- Given program: uses your three functions ----------------------------------------
def main():
    print("Standardize new values with the saved training mean and spread")
    print(f"Saved from training: mean = {SAVED_MEAN:.4f} mm   spread = {SAVED_SPREAD:.6f} mm")
    print()
    print("Part 1. Three landmarks on the standardized number line")
    for name, value in (("mean - spread", SAVED_MEAN - SAVED_SPREAD), ("mean", SAVED_MEAN),
                        ("mean + spread", SAVED_MEAN + SAVED_SPREAD)):
        print(f"  {name:<14} L = {value:7.4f} mm  ->  {standardize(value, SAVED_MEAN, SAVED_SPREAD):5.2f}")  # Step 1
    print()
    print("Part 2. New records, standardized with the SAVED values")
    lengths = [panel["length_mm"] for panel in NEW_PANELS]
    scaled = standardize_batch(lengths, SAVED_MEAN, SAVED_SPREAD)  # Step 2
    fixed = {"kind": "fixed", "reference": FIXED_REFERENCE_MM}
    standard = {"kind": "standardized", "mean": SAVED_MEAN, "spread": SAVED_SPREAD}
    print("record  L (mm)  standardized  recipe fixed (L/10)  recipe standardized")
    for panel, s in zip(NEW_PANELS, scaled):
        a = apply_recipe(panel["length_mm"], fixed)  # Step 3
        b = apply_recipe(panel["length_mm"], standard)  # Step 3
        print(f"{panel['id']}    {panel['length_mm']:5.2f}  {s:12.2f}  {a:19.2f}  {b:19.2f}")
    print()
    print("A column with zero spread (constant in training): standardize(3.0, 3.0, 0.0) =",
          standardize(3.0, 3.0, 0.0))  # Step 1
    r606 = standardize(8.0, SAVED_MEAN, SAVED_SPREAD)
    print()
    print(f"Your prediction for an 8 mm line: {MY_PREDICTION or '(not written)'}")
    print(f"Result: ({8.0} - {SAVED_MEAN:.4f}) / {SAVED_SPREAD:.6f} = {r606:.6f}, about {r606:.2f}")


if __name__ == "__main__":
    try:
        main()
    except NotImplementedError as missing:
        print()
        print(f"Stopped: {missing} is not written yet.")
        print("Write that step, then run:  python checks.py")

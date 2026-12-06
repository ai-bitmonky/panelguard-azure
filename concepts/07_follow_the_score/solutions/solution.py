"""Follow one number through the calculation: f, then w * f, then z = w * f + b.

Panel P101 has two readings. The feature f is their mean. The weight w multiplies f.
The bias b is added. The result is the raw score z.

Run the program:    python starter.py
Check your steps:   python checks.py
"""

# Your prediction, before you write code: "A", "B", "C" or "D".
#   A: f = 2 and z = -0.25    B: f = 4 and z = 0.75    C: f = 2 and z = 2.25    D: f = 3 and z = 0.25
MY_PREDICTION = ""

# ---- Given numbers -------------------------------------------------------------------
PANELS = [
    {"id": "P101", "readings": (1, 3)},
    {"id": "P102", "readings": (2, 4)},
    {"id": "P103", "readings": (3, 5)},
]
W = 0.50   # weight: the same for every panel
B = -1.25  # bias: the same for every panel


# ---- Given function (already written) ------------------------------------------------
def feature(readings):
    """Given: the mean of the readings."""
    return sum(readings) / len(readings)


# STEP 1 -------------------------------------------------------------------------------
def weighted(f, w):
    """Return the weighted contribution wf = w * f."""
    return w * f  # the weight multiplies the feature
# END STEP 1 ---------------------------------------------------------------------------


# STEP 2 -------------------------------------------------------------------------------
def score(f, w, b):
    """Return the raw score z = w * f + b."""
    return weighted(f, w) + b  # add the bias to the weighted contribution
# END STEP 2 ---------------------------------------------------------------------------


# STEP 3 -------------------------------------------------------------------------------
def trace(readings, w, b):
    """Return [("f", f), ("wf", wf), ("z", z)] for one panel."""
    f = feature(readings)  # the mean of the readings
    return [("f", f), ("wf", weighted(f, w)), ("z", score(f, w, b))]  # every intermediate value, in order
# END STEP 3 ---------------------------------------------------------------------------


# ---- Given program: uses your three functions ----------------------------------------
def main():
    first = PANELS[0]
    s1, s2 = first["readings"]
    print("Follow the score")
    print(f"Input (panel {first['id']}): s1 = {s1}, s2 = {s2}, w = {W:.2f}, b = {B:.2f}")
    print()
    print(f"Part 1. One operation at a time for {first['id']}")
    f = feature(first["readings"])
    wf = weighted(f, W)  # Step 1
    z = score(f, W, B)  # Step 2
    print(f"1  f  = (s1 + s2) / 2 = ({s1} + {s2}) / 2 = {f:.2f}")
    print(f"2  wf = w * f = {W:.2f} * {f:.2f} = {wf:.2f}")
    print(f"3  z  = wf + b = {wf:.2f} + ({B:.2f}) = {z:.2f}")
    print()
    print("Part 2. The same w and b for all three panels (your trace)")
    print("panel  readings      f     wf      z")
    for panel in PANELS:
        values = dict(trace(panel["readings"], W, B))  # Step 3
        print(f"{panel['id']}   {str(panel['readings']):<8}  {values['f']:5.2f}  {values['wf']:5.2f}  {values['z']:5.2f}")
    print()
    print(f"Your prediction: {MY_PREDICTION or '(not written)'}")
    print(f"Result: f = {f:.0f} is multiplied by w, and z = {z:.2f}")


if __name__ == "__main__":
    try:
        main()
    except NotImplementedError as missing:
        print()
        print(f"Stopped: {missing} is not written yet.")
        print("Write that step, then run:  python checks.py")

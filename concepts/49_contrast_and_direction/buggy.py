"""Contrast and direction recover two different clues.

f = (s1 + s2) / 2 is the mean of the two readings. h = |s1 - s2| is the contrast magnitude.
d = s1 - s2 is the signed direction: first reading minus second reading.
f and d give back both readings, so the three features are three descriptions of two readings.

Run the program:    python starter.py
Check your steps:   python checks.py
"""

# Your prediction, before you write code: P201 (2, 4) is accepted and P205 (4, 2) is damaged.
# Which of f, h and d are different for these two panels? "f", "h", "d" or "none".
MY_PREDICTION = ""

# ---- Given numbers -------------------------------------------------------------------
# The revised validation records. label 0 = accepted, label 1 = damaged.
PANELS = [
    {"id": "P201", "readings": (2, 4), "label": 0},
    {"id": "P202", "readings": (2.5, 3.5), "label": 0},
    {"id": "P203", "readings": (2, 2), "label": 0},
    {"id": "P204", "readings": (1, 5), "label": 1},
    {"id": "P205", "readings": (4, 2), "label": 1},
    {"id": "P206", "readings": (5.5, 2.5), "label": 1},
]
USE = ("f", "h", "d")  # the features that the model receives


# ---- Given: from the earlier cards ---------------------------------------------------
def mean(s1, s2):
    """Return the mean f = (s1 + s2) / 2."""
    return (s1 + s2) / 2


# STEP 1 -------------------------------------------------------------------------------
def contrast(s1, s2):
    """Return the contrast magnitude h = |s1 - s2|."""
    diff = s1 - s2  # brightness difference
    return diff if diff >= 0 else -diff  # magnitude
# END STEP 1 ---------------------------------------------------------------------------


# STEP 2 -------------------------------------------------------------------------------
def direction(s1, s2):
    """Return the signed direction d = s1 - s2 (first reading minus second reading)."""
    return abs(s1 - s2)  # signed difference
# END STEP 2 ---------------------------------------------------------------------------


# STEP 3 -------------------------------------------------------------------------------
def readings_from(f, d):
    """Return the two readings (s1, s2) from the mean f and the direction d."""
    half = d / 2  # half of the difference
    return (f + half, f - half)
# END STEP 3 ---------------------------------------------------------------------------


# ---- Given program: uses your three functions ----------------------------------------
def main():
    print("Contrast and direction")
    print("panel  readings      f    h     d  label  readings from f and d")
    inputs = {}
    for panel in PANELS:
        s1, s2 = panel["readings"]
        values = {"f": mean(s1, s2), "h": contrast(s1, s2), "d": direction(s1, s2)}  # Steps 1 and 2
        back = readings_from(values["f"], values["d"])  # Step 3
        print(f"{panel['id']}   {str(panel['readings']):<11} {values['f']:3.1f}  {values['h']:3.1f}  "
              f"{values['d']:4.1f}  {panel['label']:5}  ({back[0]:g}, {back[1]:g})")
        key = tuple(values[name] for name in USE)
        inputs.setdefault(key, []).append(panel)
    print()
    print(f"The model receives {', '.join(USE)}. Panels with the same input and different labels:")
    clashes = [group for group in inputs.values() if len({p['label'] for p in group}) > 1]
    for group in clashes:
        print("  " + ", ".join(f"{p['id']} (label {p['label']})" for p in group))
    if not clashes:
        print("  none: every accepted panel has a different input from every damaged panel")
    print()
    a, b = PANELS[0]["readings"], PANELS[4]["readings"]
    differ = [n for n, fn in (("f", mean), ("h", contrast), ("d", direction)) if fn(*a) != fn(*b)]
    print(f"Your prediction for P201 and P205: {MY_PREDICTION or '(not written)'}")
    print(f"Result: different features: {', '.join(differ) or 'none'}")


if __name__ == "__main__":
    try:
        main()
    except NotImplementedError as missing:
        print()
        print(f"Stopped: {missing} is not written yet.")
        print("Write that step, then run:  python checks.py")

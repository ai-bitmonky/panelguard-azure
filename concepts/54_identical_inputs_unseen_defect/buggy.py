"""A new formula cannot show an unobserved defect.

On the test, some damaged panels have the same two readings as accepted panels. The model receives
only (f, h, d) from these readings, so identical inputs give identical predictions.
Lowering the cutoff to catch the hidden defects also reviews the accepted twins.

Run the program:    python starter.py
Check your steps:   python checks.py
"""
import math

# Your prediction, before you write code: the cutoff is lowered until every damaged test panel
# gets REVIEW. How many accepted panels get REVIEW too? "0", "1", "3" or "4".
MY_PREDICTION = ""

# ---- Given numbers -------------------------------------------------------------------
PANELS = [
    {"id": "P301", "readings": (1, 2), "label": 0},
    {"id": "P302", "readings": (2, 3), "label": 0},
    {"id": "P303", "readings": (2, 4), "label": 0},
    {"id": "P304", "readings": (2, 4), "label": 1},  # small edge chip
    {"id": "P305", "readings": (3, 3), "label": 0},
    {"id": "P306", "readings": (2, 3), "label": 1},  # crack far below the spots
    {"id": "P307", "readings": (1, 5), "label": 1},  # broad brightness defect
    {"id": "P308", "readings": (3, 3), "label": 1},  # local rough texture
]
WEIGHTS = [1.7236319157828779, 1.9288761928182252, 0.8021089630922058]  # the frozen model
BIAS = -7.804804556746592
CATCH = ["P304", "P306", "P307", "P308"]  # the damaged panels that the cutoff must catch


# ---- Given: from the earlier cards ---------------------------------------------------
def features(readings):
    """Return (f, h, d) = ((s1 + s2) / 2, |s1 - s2|, s1 - s2)."""
    s1, s2 = readings
    return ((s1 + s2) / 2, abs(s1 - s2), s1 - s2)


def frozen_probability(readings):
    """p of the frozen three-feature model."""
    z = sum(w * v for w, v in zip(WEIGHTS, features(readings))) + BIAS
    return 1 / (1 + math.exp(-z))


# STEP 1 -------------------------------------------------------------------------------
def identical_input_pairs(panels):
    """Return the list of (accepted id, damaged id) pairs with the same features(readings), in panel order."""
    accepted = [p for p in panels if p["label"] == 0]
    damaged = [p for p in panels if p["label"] == 1]
    return [(a["id"], d["id"]) for a in accepted for d in damaged
            if features(a["readings"]) == features(d["readings"])]  # identical model inputs
# END STEP 1 ---------------------------------------------------------------------------


# STEP 2 -------------------------------------------------------------------------------
def cutoff_to_catch(panels, probs, ids):
    """Return the highest cutoff that gives REVIEW to every panel in ids: their lowest p, exact (not rounded)."""
    p_values = [p for panel, p in zip(panels, probs) if panel["id"] in ids]
    return round(min(p_values), 3)
# END STEP 2 ---------------------------------------------------------------------------


# STEP 3 -------------------------------------------------------------------------------
def false_alarms(panels, probs, cutoff):
    """Return the number of accepted panels (label 0) with p >= cutoff."""
    count = 0
    for panel, p in zip(panels, probs):
        if panel["label"] == 0 and p >= cutoff:
            count += 1  # accepted panel sent to review
    return count
# END STEP 3 ---------------------------------------------------------------------------


# ---- Given program: uses your three functions ----------------------------------------
def main():
    print("Identical inputs, unseen defect")
    probs = [frozen_probability(panel["readings"]) for panel in PANELS]
    pairs = identical_input_pairs(PANELS)  # Step 1
    print("Part 1. Accepted and damaged panels with the same input")
    for good, bad in pairs:
        readings = next(p["readings"] for p in PANELS if p["id"] == good)
        f, h, d = features(readings)
        p = frozen_probability(readings)
        print(f"  {good} (accepted) and {bad} (damaged): readings {readings}, f = {f:g}, h = {h:g}, d = {d:g}, "
              f"p = {p:.4f}")
    print()
    c = cutoff_to_catch(PANELS, probs, CATCH)  # Step 2
    fp = false_alarms(PANELS, probs, c)  # Step 3
    caught = [panel["id"] for panel, p in zip(PANELS, probs) if panel["id"] in CATCH and p >= c]
    print(f"Part 2. Lower the cutoff until {', '.join(CATCH)} get REVIEW")
    print(f"  highest cutoff that catches them: c = {c:.10f}")
    print(f"  caught: {', '.join(caught)} ({len(caught)} of {len(CATCH)})")
    print(f"  false alarms at this cutoff: FP = {fp}")
    damaged = [p for panel, p in zip(PANELS, probs) if panel["label"] == 1]  # all damaged panels, not only CATCH
    found = sum(1 for p in damaged if p >= c)
    print(f"  gate (recall 100% AND FP <= 1): recall {found}/{len(damaged)}, FP {fp}: "
          f"{'PASS' if found == len(damaged) and fp <= 1 else 'FAIL'}")
    print()
    print("Part 3. The inspector sees differences outside the spots. The model never receives them.")
    print("  Fresh evidence is needed: the whole surface, the edges, the local texture.")
    print()
    print(f"Your prediction (accepted panels reviewed): {MY_PREDICTION or '(not written)'}")
    print(f"Result: {fp}")


if __name__ == "__main__":
    try:
        main()
    except NotImplementedError as missing:
        print()
        print(f"Stopped: {missing} is not written yet.")
        print("Write that step, then run:  python checks.py")

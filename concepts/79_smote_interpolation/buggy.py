"""SMOTE interpolates between nearby defect records.

SMOTE = Synthetic Minority Over-sampling Technique. It makes a new feature vector on the line
between a minority (damaged) training record A and a nearby minority neighbour B:
    x_new = A + t * (B - A), with 0 <= t <= 1.
The result is a synthetic feature vector with the minority label. It is not a newly inspected panel.

Run the program:    python starter.py
Check your steps:   python checks.py
"""

# Your prediction, before you write code: S is a quarter of the way (t = 0.25) from A = (0.20, 0.40)
# to B = (0.60, 0.80). Write one of: "(0.30, 0.50)", "(0.40, 0.60)", "(0.10, 0.10)", "(0.50, 0.70)"
MY_PREDICTION = ""

# ---- Given numbers -------------------------------------------------------------------
# Two damaged TRAINING records. Descriptors x = [scaled length, texture], range 0 to 1.
REC_A = {"id": "A", "x": [0.20, 0.40], "label": 1}
REC_B = {"id": "B", "x": [0.60, 0.80], "label": 1}
T = 0.25  # interpolation fraction

# Two damaged training panels with raw spot readings (s1, s2).
P204 = {"id": "P204", "readings": [1.0, 5.0], "label": 1}
P205 = {"id": "P205", "readings": [4.0, 2.0], "label": 1}


# ---- Given: the three spot features -------------------------------------------------
def three_features(s1, s2):
    """Return [f, h, d]: mean, contrast |s1 - s2| and signed difference s1 - s2."""
    return [(s1 + s2) / 2, abs(s1 - s2), s1 - s2]


# STEP 1 -------------------------------------------------------------------------------
def interpolate(a, b, t):
    """Return the list a + t * (b - a), element by element. 0 <= t <= 1 and equal lengths, else ValueError."""
    if not 0 <= t <= 1:
        raise ValueError("t must be between 0 and 1")  # outside the segment from a to b
    if len(a) != len(b):
        raise ValueError("a and b have different lengths")
    diff = [bi - ai for ai, bi in zip(a, b)]  # direction from a to b
    return [ai + t * di for ai, di in zip(a, diff)]  # step along the direction
# END STEP 1 ---------------------------------------------------------------------------


# STEP 2 -------------------------------------------------------------------------------
def synthetic_record(rec_a, rec_b, t):
    """Return a new synthetic minority record between two minority records (ValueError otherwise)."""
    if rec_a["label"] != 1 or rec_b["label"] != 1:
        raise ValueError("SMOTE interpolates only between minority (damaged) records")
    return {
        "id": f"SYN-{rec_a['id']}-{rec_b['id']}",  # marked as synthetic, with its sources
        "x": interpolate(rec_a["x"], rec_b["x"], t),  # Step 1
        "label": 1,  # assigned minority label, not an inspection result
        "synthetic": True,
        "sources": [rec_a["id"], rec_b["id"]],
    }
# END STEP 2 ---------------------------------------------------------------------------


# STEP 3 -------------------------------------------------------------------------------
def smote_from_readings(rec_a, rec_b, t):
    """Interpolate the raw readings, then compute [f, h, d] from them, so that h = |d| still holds."""
    # SMOTE works on feature vectors: interpolate [f, h, d] of the two records
    return interpolate(three_features(*rec_a["readings"]), three_features(*rec_b["readings"]), t)
# END STEP 3 ---------------------------------------------------------------------------


def fmt(values):
    return "[" + ", ".join(f"{v:.2f}" for v in values) + "]"


# ---- Given program: uses your three functions ----------------------------------------
def main():
    x_new = interpolate(REC_A["x"], REC_B["x"], T)  # Step 1
    print(f"Part 1. A = {fmt(REC_A['x'])}, B = {fmt(REC_B['x'])}, t = {T}")
    print(f"  B - A = {fmt([b - a for a, b in zip(REC_A['x'], REC_B['x'])])}   x_new = A + t (B - A) = {fmt(x_new)}")
    s = synthetic_record(REC_A, REC_B, T)  # Step 2
    print(f"  {s['id']}: x = {fmt(s['x'])}  label = {s['label']}  synthetic = {s['synthetic']}  "
          f"sources = {s['sources']}")
    print()
    print(f"Part 2. Two damaged panels: P204 readings {P204['readings']}, P205 readings {P205['readings']}")
    fa = three_features(*P204["readings"])
    fb = three_features(*P205["readings"])
    print(f"  features [f, h, d]: P204 {fmt(fa)}   P205 {fmt(fb)}")
    good = smote_from_readings(P204, P205, T)  # Step 3
    direct = interpolate(fa, fb, T)  # Step 1 on the derived features
    for name, v in (("interpolate readings, then derive", good), ("interpolate f, h, d directly    ", direct)):
        ok = "yes" if abs(v[1] - abs(v[2])) < 1e-9 else "NO"
        print(f"  {name}: {fmt(v)}   h = |d|? {ok}")
    print()
    print(f"Your prediction: {MY_PREDICTION or '(not written)'}")
    print(f"Result: S = ({s['x'][0]:.2f}, {s['x'][1]:.2f})")


if __name__ == "__main__":
    try:
        main()
    except NotImplementedError as missing:
        print()
        print(f"Stopped: {missing} is not written yet.")
        print("Write that step, then run:  python checks.py")

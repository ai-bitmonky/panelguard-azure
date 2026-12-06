"""Three features pass the revised validation gate.

The frozen three-feature model scores the six revised validation panels. A cutoff is chosen by a
rule that was declared before the comparison: pass the gate, fewest FP, then closest to 0.50.
Then preprocessing, weights and cutoff are frozen, and only then is the untouched test opened.

Run the program:    python starter.py
Check your steps:   python checks.py
"""
import math

# Your prediction, before you write code: which cutoff does the declared rule select
# from 0.20, 0.50 and 0.90? "0.20", "0.50", "0.90" or "none".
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
# The saved three-feature model (full precision). Shown rounded: z = 1.724 f + 1.929 h + 0.802 d - 7.805
WEIGHTS = [1.7236319157828779, 1.9288761928182252, 0.8021089630922058]
BIAS = -7.804804556746592
CUTOFFS = [0.20, 0.50, 0.90]  # the candidate cutoffs, declared before the comparison


# ---- Given: from the earlier cards ---------------------------------------------------
def features(readings):
    """Return (f, h, d) = ((s1 + s2) / 2, |s1 - s2|, s1 - s2)."""
    s1, s2 = readings
    return ((s1 + s2) / 2, abs(s1 - s2), s1 - s2)


def confusion(probs, labels, cutoff):
    """Return {"TP": .., "FN": .., "FP": .., "TN": ..}. REVIEW when p >= cutoff."""
    k = {"TP": 0, "FN": 0, "FP": 0, "TN": 0}
    for p, y in zip(probs, labels):
        k[("TP" if p >= cutoff else "FN") if y == 1 else ("FP" if p >= cutoff else "TN")] += 1
    return k


def passes_gate(counts):
    """Return True when FN == 0 (recall 100%) and FP <= 1."""
    return counts["FN"] == 0 and counts["FP"] <= 1


# STEP 1 -------------------------------------------------------------------------------
def probabilities(panels, weights, bias):
    """Return p for each panel: x = features(readings), z = weights . x + bias, p = 1 / (1 + exp(-z))."""
    probs = []
    for panel in panels:
        x = features(panel["readings"])  # (f, h, d)
        z = sum(w * value for w, value in zip(weights, x)) + bias  # the frozen saved weights
        probs.append(1 / (1 + math.exp(-z)))
    return probs
# END STEP 1 ---------------------------------------------------------------------------


# STEP 2 -------------------------------------------------------------------------------
def sweep(probs, labels, cutoffs):
    """Return one row per cutoff, in order: {"cutoff": c, "counts": {..}, "pass": True or False}."""
    rows = []
    for c in cutoffs:
        counts = confusion(probs, labels, c)  # TP, FN, FP, TN at this cutoff
        rows.append({"cutoff": c, "counts": counts, "pass": passes_gate(counts)})
    return rows
# END STEP 2 ---------------------------------------------------------------------------


# STEP 3 -------------------------------------------------------------------------------
def select_cutoff(rows):
    """Among the rows that pass: fewest FP, then the cutoff closest to 0.50. Return that cutoff, or None."""
    passing = [row for row in rows if row["pass"]]  # only cutoffs that pass the gate
    if not passing:
        return None
    best = min(passing, key=lambda row: (row["counts"]["FP"], abs(row["cutoff"] - 0.50)))  # the declared rule
    return best["cutoff"]
# END STEP 3 ---------------------------------------------------------------------------


# ---- Given program: uses your three functions ----------------------------------------
def main():
    print("Three features pass the gate")
    print("Frozen model: z = 1.724 f + 1.929 h + 0.802 d - 7.805 (scores use the full-precision weights)")
    print()
    probs = probabilities(PANELS, WEIGHTS, BIAS)  # Step 1
    labels = [panel["label"] for panel in PANELS]
    print("Part 1. The validation panels")
    print("panel     f    h     d  y  p(damage)")
    for panel, p in zip(PANELS, probs):
        f, h, d = features(panel["readings"])
        print(f"{panel['id']}   {f:3.1f}  {h:3.1f}  {d:+4.1f}  {panel['label']}  {p:.4f}")
    print()
    rows = sweep(probs, labels, CUTOFFS)  # Step 2
    print("Part 2. The candidate cutoffs (REVIEW when p >= c)")
    print("   c  TP  FN  FP  TN  result")
    for row in rows:
        k = row["counts"]
        print(f"{row['cutoff']:.2f}  {k['TP']:2}  {k['FN']:2}  {k['FP']:2}  {k['TN']:2}  "
              f"{'PASS' if row['pass'] else 'FAIL'}")
    chosen = select_cutoff(rows)  # Step 3
    print()
    if chosen is None:
        print("Part 3. No cutoff passes. Do not open the test.")
    else:
        k = next(row["counts"] for row in rows if row["cutoff"] == chosen)
        print(f"Part 3. Selected c = {chosen:.2f}: recall = {k['TP']}/{k['TP'] + k['FN']}, FP = {k['FP']}.")
        print("  Freeze: preprocessing (f, h, d), the weights and bias, and the cutoff. Then open the test.")
    print()
    print(f"Your prediction: {MY_PREDICTION or '(not written)'}")
    print(f"Result: the rule selects {'none' if chosen is None else f'{chosen:.2f}'}")


if __name__ == "__main__":
    try:
        main()
    except NotImplementedError as missing:
        print()
        print(f"Stopped: {missing} is not written yet.")
        print("Write that step, then run:  python checks.py")

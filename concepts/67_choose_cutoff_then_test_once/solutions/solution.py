"""Choose the operating cutoff on validation, freeze it, then test once.

The six-feature model is frozen. Validation (R501-R508) chooses the cutoff with a rule declared in advance.
The fresh test (R601-R608) only judges the frozen model and cutoff. It never chooses anything.

Run the program:    python starter.py
Check your steps:   python checks.py
"""
import math

# Your prediction, before you write code: which cutoff does the declared rule choose?
# Write one of: "0.30", "0.50", "0.70", "test decides"
MY_PREDICTION = ""

# ---- Given numbers -------------------------------------------------------------------
# Each record: spot readings s1, s2; line length L (mm); missing area A (mm2); texture T; label y (1 = damaged).
VALIDATION = [
    {"id": "R501", "s1": 1.5, "s2": 2.5, "L": 0.5, "A": 0.08, "T": 0.12, "y": 0},
    {"id": "R502", "s1": 2.2, "s2": 3.2, "L": 0.7, "A": 0.10, "T": 0.15, "y": 0},
    {"id": "R503", "s1": 2.5, "s2": 3.5, "L": 0.4, "A": 0.12, "T": 0.18, "y": 0},
    {"id": "R504", "s1": 3.2, "s2": 3.2, "L": 0.5, "A": 0.10, "T": 0.10, "y": 0},
    {"id": "R505", "s1": 1.2, "s2": 5.2, "L": 0.3, "A": 0.05, "T": 0.10, "y": 1},
    {"id": "R506", "s1": 2.2, "s2": 3.2, "L": 7.5, "A": 0.05, "T": 0.12, "y": 1},
    {"id": "R507", "s1": 2.5, "s2": 3.5, "L": 0.4, "A": 3.5, "T": 0.10, "y": 1},
    {"id": "R508", "s1": 3.2, "s2": 3.2, "L": 0.4, "A": 0.10, "T": 0.78, "y": 1},
]
TEST = [
    {"id": "R601", "s1": 1.3, "s2": 2.3, "L": 0.4, "A": 0.07, "T": 0.13, "y": 0},
    {"id": "R602", "s1": 2.3, "s2": 3.3, "L": 0.8, "A": 0.12, "T": 0.16, "y": 0},
    {"id": "R603", "s1": 2.6, "s2": 3.6, "L": 0.6, "A": 0.10, "T": 0.15, "y": 0},
    {"id": "R604", "s1": 3.1, "s2": 3.1, "L": 0.5, "A": 0.08, "T": 0.12, "y": 0},
    {"id": "R605", "s1": 1.1, "s2": 5.1, "L": 0.3, "A": 0.06, "T": 0.12, "y": 1},
    {"id": "R606", "s1": 2.3, "s2": 3.3, "L": 8.0, "A": 0.08, "T": 0.14, "y": 1},
    {"id": "R607", "s1": 2.6, "s2": 3.6, "L": 0.4, "A": 3.2, "T": 0.13, "y": 1},
    {"id": "R608", "s1": 3.1, "s2": 3.1, "L": 0.5, "A": 0.10, "T": 0.80, "y": 1},
]
CUTOFFS = [0.30, 0.50, 0.70]  # the candidate cutoffs, declared before validation
MAX_FP = 1                    # the gate: recall 100% AND at most 1 false positive


# ---- Given: the frozen six-feature model and the outcome count ------------------------
DIVISORS = [5.0, 5.0, 5.0, 10.0, 5.0, 1.0]
WEIGHTS = [7.4325, 8.2377, 3.0041, 7.9456, 8.8704, 7.7853]
BIAS = -8.4208


def probability(r):
    """p(damaged) of one record from the frozen model (inputs f, h, d, L, A, T)."""
    raw = [(r["s1"] + r["s2"]) / 2, abs(r["s1"] - r["s2"]), r["s1"] - r["s2"], r["L"], r["A"], r["T"]]
    z = sum(w * v / dv for w, v, dv in zip(WEIGHTS, raw, DIVISORS)) + BIAS
    return 1 / (1 + math.exp(-z))


def outcome_counts(ps, labels, cutoff):
    """REVIEW when p >= cutoff. Return {"TP", "FN", "FP", "TN"}."""
    counts = {"TP": 0, "FN": 0, "FP": 0, "TN": 0}
    for p, y in zip(ps, labels):
        review = p >= cutoff
        counts[("TP" if review else "FN") if y == 1 else ("FP" if review else "TN")] += 1
    return counts


# STEP 1 -------------------------------------------------------------------------------
def passes_gate(counts, max_fp=1):
    """True when recall is 100% (at least one damaged record, FN = 0) and FP <= max_fp."""
    has_defects = counts["TP"] + counts["FN"] > 0  # recall needs at least one damaged record
    return has_defects and counts["FN"] == 0 and counts["FP"] <= max_fp  # both targets together
# END STEP 1 ---------------------------------------------------------------------------


# STEP 2 -------------------------------------------------------------------------------
def choose_cutoff(table, max_fp=1):
    """Return the chosen cutoff from [(cutoff, counts), ...] by the declared rule, or None."""
    passing = [(c, counts) for c, counts in table if passes_gate(counts, max_fp)]  # rule 1: pass the gate
    if not passing:
        return None  # no cutoff passes: investigate, do not pick one anyway
    fewest = min(counts["FP"] for _, counts in passing)  # rule 2: fewest false positives
    best = [c for c, counts in passing if counts["FP"] == fewest]
    return min(best, key=lambda c: (abs(c - 0.50), -c))  # rule 3: closest to 0.50, then the higher one
# END STEP 2 ---------------------------------------------------------------------------


# STEP 3 -------------------------------------------------------------------------------
def final_test(ps, labels, cutoff, max_fp=1):
    """Apply the frozen cutoff once. Return (counts, "PASS" or "HOLD")."""
    if cutoff is None:  # nothing was frozen: there is nothing to test
        raise ValueError("no frozen cutoff")
    counts = outcome_counts(ps, labels, cutoff)  # the same counting rule as on validation
    return counts, "PASS" if passes_gate(counts, max_fp) else "HOLD"  # judge only, choose nothing
# END STEP 3 ---------------------------------------------------------------------------


# ---- Given program: uses your three functions ----------------------------------------
def main():
    val_ps = [probability(r) for r in VALIDATION]
    val_y = [r["y"] for r in VALIDATION]
    print("Validation R501-R508 (the frozen model gives p)")
    print("  " + "  ".join(f"{r['id']} {p:.3f}" for r, p in zip(VALIDATION, val_ps)))
    print("cutoff  TP  FN  FP  TN  gate")
    table = []
    for c in CUTOFFS:
        counts = outcome_counts(val_ps, val_y, c)
        table.append((c, counts))
        gate = "pass" if passes_gate(counts, MAX_FP) else "fail"  # Step 1
        print(f"  {c:.2f}  {counts['TP']:2}  {counts['FN']:2}  {counts['FP']:2}  {counts['TN']:2}  {gate}")
    chosen = choose_cutoff(table, MAX_FP)  # Step 2
    print(f"Chosen on validation and frozen: cutoff = {chosen}")
    print()
    test_ps = [probability(r) for r in TEST]
    counts, verdict = final_test(test_ps, [r["y"] for r in TEST], chosen, MAX_FP)  # Step 3
    print("Fresh test R601-R608, frozen cutoff, used once")
    print("  " + "  ".join(f"{r['id']} {p:.3f}" for r, p in zip(TEST, test_ps)))
    print(f"  TP {counts['TP']}  FN {counts['FN']}  FP {counts['FP']}  TN {counts['TN']}  ->  {verdict}")
    print()
    for r, p in zip(TEST, test_ps):
        if r["id"] in ("R602", "R606"):
            print(f"{r['id']}: spots ({r['s1']}, {r['s2']})  L = {r['L']} mm  y = {r['y']}  p = {p:.3f}")
    print()
    print(f"Your prediction: {MY_PREDICTION or '(not written)'}")
    print(f"Result: the rule chooses {chosen}")


if __name__ == "__main__":
    try:
        main()
    except NotImplementedError as missing:
        print()
        print(f"Stopped: {missing} is not written yet.")
        print("Write that step, then run:  python checks.py")

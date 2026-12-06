"""Different averages can still hide the difference.

The revised validation set has six panels. Their means are 2, 3 and 4, not all the same.
The model sees only the mean f, not the panel id. Panels with the same f get the same score.

Run the program:    python starter.py
Check your steps:   python checks.py
"""

# Your prediction, before you write code: a model that sees only f gives P201 (accepted)
# and P204 (damaged) different decisions. Is this possible? "yes" or "no".
MY_PREDICTION = ""

# ---- Given numbers -------------------------------------------------------------------
# The revised validation records. Readings on the 0-10 scale.
# label 0 = accepted, label 1 = damaged.
PANELS = [
    {"id": "P201", "readings": (2, 4), "label": 0},
    {"id": "P202", "readings": (2.5, 3.5), "label": 0},
    {"id": "P203", "readings": (2, 2), "label": 0},
    {"id": "P204", "readings": (1, 5), "label": 1},
    {"id": "P205", "readings": (4, 2), "label": 1},
    {"id": "P206", "readings": (5.5, 2.5), "label": 1},
]


# ---- Given: the feature from the earlier cards ---------------------------------------
def feature(readings):
    """Return the mean of the readings, as a float."""
    return sum(readings) / len(readings)


# STEP 1 -------------------------------------------------------------------------------
def group_by_feature(panels):
    """Return a dict: feature value f -> list of the panel ids with this f, in the order of the panels."""
    groups = {}
    for panel in panels:
        key = feature(panel["readings"])  # mean value
        if key not in groups:
            groups[key] = []
        groups[key].append(panel["id"])
    return groups
# END STEP 1 ---------------------------------------------------------------------------


# STEP 2 -------------------------------------------------------------------------------
def label_counts(panels):
    """Return a dict: feature value f -> (number of accepted panels, number of damaged panels)."""
    counts = {}
    for panel in panels:
        key = feature(panel["readings"])
        good, bad = counts.get(key, (0, 0))
        counts[key] = (good + (panel["label"] == 0), bad + (panel["label"] == 1))  # add one to the right count
    return counts
# END STEP 2 ---------------------------------------------------------------------------


# STEP 3 -------------------------------------------------------------------------------
def colliding_features(counts):
    """Return the sorted list of the f values that have at least one accepted AND at least one damaged panel."""
    result = [f for f, (accepted, damaged) in counts.items()
              if accepted > 1 and damaged > 1]  # both labels present
    return sorted(result)
# END STEP 3 ---------------------------------------------------------------------------


# ---- Given program: uses your three functions ----------------------------------------
def main():
    print("Same mean, different labels")
    print("panel  readings      f  label")
    for panel in PANELS:
        print(f"{panel['id']}   {str(panel['readings']):<11} {feature(panel['readings']):3.1f}  {panel['label']}")
    print()
    groups = group_by_feature(PANELS)  # Step 1
    counts = label_counts(PANELS)  # Step 2
    print("Part 1. What the model sees: one group per value of f")
    print("   f  panels                      accepted  damaged")
    for f in sorted(groups):
        print(f"{f:4.1f}  {', '.join(groups[f]):<26}  {counts[f][0]:8}  {counts[f][1]:7}")
    print()
    clash = colliding_features(counts)  # Step 3
    print("Part 2. Collisions: one f value, both labels")
    for f in clash:
        print(f"  f = {f:.1f}: {len(groups[f])} panels get the same score: {', '.join(groups[f])}")
    if not clash:
        print("  none")
    print()
    print(f"Your prediction (different decisions for P201 and P204 possible?): {MY_PREDICTION or '(not written)'}")
    same = feature(PANELS[0]["readings"]) == feature(PANELS[3]["readings"])
    print(f"Result: P201 and P204 both have f = {feature(PANELS[0]['readings']):.1f}. "
          f"{'Same input, so the same decision: no.' if same else 'Their f values differ now.'}")


if __name__ == "__main__":
    try:
        main()
    except NotImplementedError as missing:
        print()
        print(f"Stopped: {missing} is not written yet.")
        print("Write that step, then run:  python checks.py")

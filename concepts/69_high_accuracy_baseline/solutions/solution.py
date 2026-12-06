"""Rare defects can disappear inside a high accuracy.

A separate stream of 1,000 panels: 990 accepted and 10 damaged.
A "model" that always answers "accepted" gets a high accuracy and catches no defect.
Ask three questions before you trust an accuracy: the baseline, the defect recall and precision, the class mix.

Run the program:    python starter.py
Check your steps:   python checks.py
"""

# Your prediction, before you write code: the accuracy of "always accepted" on this stream.
# Write one of: "1%", "50%", "99%", "100%"
MY_PREDICTION = ""

# ---- Given numbers -------------------------------------------------------------------
# The operating stream: label 1 = damaged, 0 = accepted. Every 100th panel is damaged: 10 of 1,000.
STREAM_LABELS = [1 if i % 100 == 99 else 0 for i in range(1000)]
ALWAYS_ACTION = "NO REVIEW"  # the model's action for every panel ("always say accepted")


# ---- Given: the four counts and the accuracy -----------------------------------------
def outcome_counts(labels, actions):
    """Return {"TP", "FN", "FP", "TN"} for the labels and the actions (REVIEW / NO REVIEW)."""
    counts = {"TP": 0, "FN": 0, "FP": 0, "TN": 0}
    for y, action in zip(labels, actions):
        review = action == "REVIEW"
        counts[("TP" if review else "FN") if y == 1 else ("FP" if review else "TN")] += 1
    return counts


def accuracy(counts):
    """Correct decisions / all decisions."""
    return (counts["TP"] + counts["TN"]) / sum(counts.values())


# STEP 1 -------------------------------------------------------------------------------
def majority_baseline(labels):
    """Return the accuracy of always answering the most common class, as a fraction."""
    damaged = sum(1 for y in labels if y == 1)  # number of damaged panels
    accepted = len(labels) - damaged  # number of accepted panels
    return max(accepted, damaged) / len(labels)  # always answer the larger class
# END STEP 1 ---------------------------------------------------------------------------


# STEP 2 -------------------------------------------------------------------------------
def defect_recall(counts):
    """Return TP / (TP + FN), or None when there is no damaged panel."""
    damaged = counts["TP"] + counts["FN"]  # all damaged panels
    if damaged == 0:
        return None  # recall is not defined without a damaged panel
    return counts["TP"] / damaged  # caught / damaged
# END STEP 2 ---------------------------------------------------------------------------


# STEP 3 -------------------------------------------------------------------------------
def review_precision(counts):
    """Return TP / (TP + FP), or None when no panel was reviewed (0 / 0 is undefined)."""
    reviewed = counts["TP"] + counts["FP"]  # all panels sent for review
    if reviewed == 0:
        return None  # nothing reviewed: precision is undefined, not 0
    return counts["TP"] / reviewed  # damaged among the reviewed
# END STEP 3 ---------------------------------------------------------------------------


def percent(value):
    return "undefined" if value is None else f"{value:.1%}"


# ---- Given program: uses your three functions ----------------------------------------
def main():
    actions = [ALWAYS_ACTION] * len(STREAM_LABELS)
    counts = outcome_counts(STREAM_LABELS, actions)
    print(f"Stream: {len(STREAM_LABELS)} panels, {sum(STREAM_LABELS)} damaged. Model: always {ALWAYS_ACTION}")
    print(f"Four counts: TP {counts['TP']}  FN {counts['FN']}  FP {counts['FP']}  TN {counts['TN']}")
    print()
    print(f"Accuracy of the model           {percent(accuracy(counts))}")
    print(f"Q1 Majority-class baseline      {percent(majority_baseline(STREAM_LABELS))}")  # Step 1
    print(f"Q2 Defect recall                {percent(defect_recall(counts))}")  # Step 2
    print(f"   Review precision             {percent(review_precision(counts))}")  # Step 3
    print(f"   Review workload              {counts['TP'] + counts['FP']} panels")
    print(f"Q3 Class mix of this evaluation {sum(STREAM_LABELS)} damaged of {len(STREAM_LABELS)} (the operating mix)")
    print()
    print(f"Your prediction: {MY_PREDICTION or '(not written)'}")
    print(f"Result: accuracy {percent(accuracy(counts))}, and {counts['FN']} of {sum(STREAM_LABELS)} damaged "
          "panels are missed")


if __name__ == "__main__":
    try:
        main()
    except NotImplementedError as missing:
        print()
        print(f"Stopped: {missing} is not written yet.")
        print("Write that step, then run:  python checks.py")

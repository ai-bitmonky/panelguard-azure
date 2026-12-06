"""Rarer defects can make false alarms dominate the review queue.

Prevalence = the fraction of incoming panels that are actually damaged.
Hold the model's rates fixed: defect recall 90%, false-positive rate 1% of the ACCEPTED panels.
These are assumed rates for an arithmetic comparison, not new model test results.

Run the program:    python starter.py
Check your steps:   python checks.py
"""

# Your prediction, before you write code: the precision of the review queue at 1% prevalence.
# Write one of: "90.9%", "about 47.6%", "about 99%"
MY_PREDICTION = ""

# ---- Given numbers -------------------------------------------------------------------
INCOMING = 10_000            # panels per stream
PREVALENCES = [0.10, 0.01]   # 10% damaged, then 1% damaged
RECALL = 0.90                # share of damaged panels sent for review
FP_RATE = 0.01               # share of ACCEPTED panels sent for review: FP / (FP + TN)


# STEP 1 -------------------------------------------------------------------------------
def class_counts(total, prevalence):
    """Return (damaged, accepted) panels for a stream of `total` panels."""
    damaged = round(total * prevalence)  # a whole number of panels
    return damaged, total - damaged  # the rest are accepted
# END STEP 1 ---------------------------------------------------------------------------


# STEP 2 -------------------------------------------------------------------------------
def expected_queue(damaged, accepted, recall, fp_rate):
    """Return (TP, FP): true hits = recall x damaged; false alarms = fp_rate x ACCEPTED."""
    tp = recall * damaged  # detected defects
    fp = fp_rate * accepted  # the false-positive rate is a share of the accepted panels only
    return tp, fp
# END STEP 2 ---------------------------------------------------------------------------


# STEP 3 -------------------------------------------------------------------------------
def queue_precision(tp, fp):
    """Return TP / (TP + FP), the share of true hits in the review queue."""
    return tp / (tp + fp)  # damaged among the reviewed
# END STEP 3 ---------------------------------------------------------------------------


# ---- Given program: uses your three functions ----------------------------------------
def main():
    print(f"Fixed rates: defect recall {RECALL:.0%}, false-positive rate {FP_RATE:.0%} of accepted panels")
    print()
    print("prevalence  damaged  accepted     TP     FP  queue  precision")
    results = {}
    for prev in PREVALENCES:
        damaged, accepted = class_counts(INCOMING, prev)  # Step 1
        tp, fp = expected_queue(damaged, accepted, RECALL, FP_RATE)  # Step 2
        precision = queue_precision(tp, fp)  # Step 3
        results[prev] = precision
        print(f"{prev:10.1%}  {damaged:7}  {accepted:8}  {tp:5.0f}  {fp:5.0f}  {tp + fp:5.0f}  {precision:9.1%}")
    print()
    print("The recall and the false-positive rate did not change. The mix of incoming panels changed.")
    print()
    print(f"Your prediction: {MY_PREDICTION or '(not written)'}")
    print(f"Result at {PREVALENCES[-1]:.0%} prevalence: precision {results[PREVALENCES[-1]]:.1%}")


if __name__ == "__main__":
    try:
        main()
    except NotImplementedError as missing:
        print()
        print(f"Stopped: {missing} is not written yet.")
        print("Write that step, then run:  python checks.py")

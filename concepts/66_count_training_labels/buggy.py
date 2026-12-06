"""Count the training labels before you discuss imbalance.

The six-feature model was trained on 32 records, R401 to R432, in three trays.
Count the labels that the inspector recorded. Do not count from a tray's description.

Run the program:    python starter.py
Check your steps:   python checks.py
"""

# Your prediction, before you write code: how many of the 32 training records are labelled damaged?
# Write one of: "12", "18", "20"
MY_PREDICTION = ""

# ---- Given numbers -------------------------------------------------------------------
# label 0 = accepted, 1 = damaged (the inspector's record).
# Tray 1: R401-R412, earlier brightness and contrast cases.
# Tray 2: R413-R420, additional accepted surfaces.
# Tray 3: R421-R432, local-defect records: 4 cracks, 4 chips, 4 texture defects.
TRAY_1_LABELS = [0, 0, 1, 0, 1, 1, 0, 1, 0, 1, 0, 1]
TRAY_2_LABELS = [0, 0, 0, 0, 0, 0, 0, 0]
TRAY_3_LABELS = [1] * 12
TRAINING = []
for _tray, _labels in ((1, TRAY_1_LABELS), (2, TRAY_2_LABELS), (3, TRAY_3_LABELS)):
    for _label in _labels:
        TRAINING.append({"id": f"R{401 + len(TRAINING)}", "tray": _tray, "label": _label})


# STEP 1 -------------------------------------------------------------------------------
def count_labels(records):
    """Return a dict {0: number of accepted records, 1: number of damaged records}."""
    counts = {0: 0, 1: 0}  # both classes start at 0, so a missing class still shows
    for record in records:  # count from the recorded label of each record
        counts[record["label"]] += 1
    return counts
# END STEP 1 ---------------------------------------------------------------------------


# STEP 2 -------------------------------------------------------------------------------
def class_shares(counts):
    """Return (share accepted, share damaged) as fractions of all records."""
    total = sum(counts.values())  # number of records
    return counts[0] / total, counts[1] / total
# END STEP 2 ---------------------------------------------------------------------------


# STEP 3 -------------------------------------------------------------------------------
def counts_by_tray(records):
    """Return a dict {tray: {0: accepted, 1: damaged}} with one separate count per tray."""
    trays = sorted({record["tray"] for record in records})  # the tray numbers
    result = dict.fromkeys(trays, {0: 0, 1: 0})  # one counter per tray
    for record in records:
        result[record["tray"]][record["label"]] += 1  # count the label in its tray
    return result
# END STEP 3 ---------------------------------------------------------------------------


# ---- Given program: uses your three functions ----------------------------------------
def main():
    counts = count_labels(TRAINING)  # Step 1
    share0, share1 = class_shares(counts)  # Step 2
    by_tray = counts_by_tray(TRAINING)  # Step 3
    print("Training-label count, R401 to R432")
    print("tray  records  accepted  damaged")
    for tray, c in sorted(by_tray.items()):
        print(f"{tray:>4}  {c[0] + c[1]:7}  {c[0]:8}  {c[1]:7}")
    print(f"total {counts[0] + counts[1]:7}  {counts[0]:8}  {counts[1]:7}")
    print()
    print(f"Shares: {share0:.2%} accepted, {share1:.2%} damaged")
    print()
    print(f"Your prediction (damaged records): {MY_PREDICTION or '(not written)'}")
    print(f"Result: {counts[1]} damaged and {counts[0]} accepted. The claim '20 accepted / 12 damaged' "
          f"is {'right' if counts == {0: 20, 1: 12} else 'wrong'}.")


if __name__ == "__main__":
    try:
        main()
    except NotImplementedError as missing:
        print()
        print(f"Stopped: {missing} is not written yet.")
        print("Write that step, then run:  python checks.py")

"""One training record: a computed feature and a recorded label, joined by the panel id.

The sensor log has the readings of each panel. The inspector log has the label of each panel.
The inspector writes his log independently, in his own order.
A training record pairs the feature (computed from the readings) with the label (recorded by the inspector).

Run the program:    python starter.py
Check your steps:   python checks.py
"""

# Your prediction, before you write code: how many training records will the program make? "3" or "4".
MY_PREDICTION = ""

# ---- Given numbers -------------------------------------------------------------------
# Sensor log: panel id and the two brightness readings (s1, s2).
SENSOR_LOG = [
    ("P101", (1, 3)),
    ("P102", (2, 4)),
    ("P103", (3, 5)),
    ("P104", (4, 4)),
]
# Inspector log: panel id and label. 0 = accepted, 1 = damaged.
# The inspector writes it independently, in his own order.
INSPECTOR_LOG = [
    ("P103", 1),
    ("P101", 0),
    ("P102", 0),
    # ("P104", 1),  # P104: not inspected yet
]


# STEP 1 -------------------------------------------------------------------------------
def feature(readings):
    """Return the mean of all readings in the tuple, as a float."""
    return sum(readings) / len(readings)  # add all readings, divide by how many there are
# END STEP 1 ---------------------------------------------------------------------------


# STEP 2 -------------------------------------------------------------------------------
def make_record(panel_id, readings, label):
    """Return one training record: {"panel": panel_id, "f": the feature, "y": the label}."""
    return {"panel": panel_id, "f": feature(readings), "y": label}  # f is computed, y is copied as recorded
# END STEP 2 ---------------------------------------------------------------------------


# STEP 3 -------------------------------------------------------------------------------
def make_records(sensor_log, inspector_log):
    """Return the records of all panels that have a label, in the order of the sensor log."""
    labels = dict(inspector_log)  # panel id -> label: the order of the inspector log does not matter
    records = []
    for panel_id, readings in sensor_log:
        if panel_id in labels:  # a panel without a recorded label gets no record
            records.append(make_record(panel_id, readings, labels[panel_id]))
    return records
# END STEP 3 ---------------------------------------------------------------------------


# ---- Given program: uses your three functions ----------------------------------------
def main():
    print("One training record per panel")
    print()
    print("Part 1. Sensor log: the feature is computed from the readings.")
    print("panel  readings     f")
    for panel_id, readings in SENSOR_LOG:
        f = feature(readings)  # Step 1
        print(f"{panel_id}   {str(readings):<8}  {f:4.1f}")
    print()
    print("Part 2. Training records: feature f + label y recorded by the inspector.")
    print("panel     f  y")
    make_record(*SENSOR_LOG[0], 0)  # Step 2 on its own first: a missing Step 2 is named before Step 3
    records = make_records(SENSOR_LOG, INSPECTOR_LOG)  # Steps 2 and 3
    for record in records:
        print(f"{record['panel']}   {record['f']:4.1f}  {record['y']}")
    with_record = {record["panel"] for record in records}
    for panel_id, _ in SENSOR_LOG:
        if panel_id not in with_record:
            print(f"{panel_id}: no recorded label, so no training record.")
    print()
    print(f"Your prediction: {MY_PREDICTION or '(not written)'}")
    print(f"Result: {len(records)} training records")


if __name__ == "__main__":
    try:
        main()
    except NotImplementedError as missing:
        print()
        print(f"Stopped: {missing} is not written yet.")
        print("Write that step, then run:  python checks.py")

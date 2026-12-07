"""Repeat rare records or use fewer common records?

Training pool: 990 accepted + 10 damaged physical panels.
Random oversampling repeats damaged records (with replacement) until both classes have 990 entries.
Random undersampling keeps a random 10 of the 990 accepted records.
Split the physical panels into train, validation and test FIRST. Resample only inside training.

Run the program:    python starter.py
Check your steps:   python checks.py
"""
import random

# Your prediction, before you write code: after oversampling to 990 damaged entries,
# how many DISTINCT damaged panels are in the training entries? Write one of: "10", "980", "990"
MY_PREDICTION = ""

# ---- Given numbers -------------------------------------------------------------------
# The TRAINING pool only. Validation and test panels were split off before, by physical panel.
ACCEPTED = [{"id": f"A{i:03d}", "label": 0} for i in range(1, 991)]  # A001 ... A990
DAMAGED = [{"id": f"D{i:02d}", "label": 1} for i in range(1, 11)]    # D01 ... D10
SEED = 7  # fixed seed: the same "random" result in every run


# STEP 1 -------------------------------------------------------------------------------
def oversample(minority, target, rng):
    """Return a new list of `target` entries: every original once, then rng.choice(minority) until full."""
    if target < len(minority):
        raise ValueError("target is smaller than the number of records")
    entries = list(minority)  # every original record once
    while len(entries) < target:
        entries.append(rng.choice(minority))  # with replacement: the same record can come again
    return entries
# END STEP 1 ---------------------------------------------------------------------------


# STEP 2 -------------------------------------------------------------------------------
def undersample(majority, size, rng):
    """Return `size` records chosen at random WITHOUT replacement (no record twice)."""
    return rng.sample(majority, size)  # sample draws without replacement
# END STEP 2 ---------------------------------------------------------------------------


# STEP 3 -------------------------------------------------------------------------------
def distinct_panels(entries):
    """Return the number of different physical panel ids among the entries."""
    return len({entry["id"] for entry in entries})  # a set keeps each id once
# END STEP 3 ---------------------------------------------------------------------------


# ---- Given program: uses your three functions ----------------------------------------
def main():
    print(f"Training pool: {len(ACCEPTED)} accepted + {len(DAMAGED)} damaged physical panels")
    print()
    over = oversample(DAMAGED, len(ACCEPTED), random.Random(SEED))  # Step 1
    kept = undersample(ACCEPTED, len(DAMAGED), random.Random(SEED))  # Step 2
    counts = {}
    for e in over:
        counts[e["id"]] = counts.get(e["id"], 0) + 1
    print("Random oversampling (damaged records repeated with replacement)")
    print(f"  entries: {len(ACCEPTED)} accepted + {len(over)} damaged = {len(ACCEPTED) + len(over)}")
    print(f"  distinct damaged panels: {distinct_panels(over)}")  # Step 3
    print("  entries per damaged id: " + ", ".join(f"{k} {v}" for k, v in sorted(counts.items())))
    print()
    print("Random undersampling (accepted records, without replacement)")
    print(f"  entries: {len(kept)} accepted + {len(DAMAGED)} damaged = {len(kept) + len(DAMAGED)}")
    print(f"  distinct accepted panels kept: {distinct_panels(kept)}; not used in this run: "
          f"{len(ACCEPTED) - distinct_panels(kept)}")
    print("  kept: " + ", ".join(sorted(e["id"] for e in kept)))
    print()
    print(f"Your prediction: {MY_PREDICTION or '(not written)'}")
    print(f"Result: {len(over)} damaged entries, {distinct_panels(over)} distinct damaged panels")


if __name__ == "__main__":
    try:
        main()
    except NotImplementedError as missing:
        print()
        print(f"Stopped: {missing} is not written yet.")
        print("Write that step, then run:  python checks.py")

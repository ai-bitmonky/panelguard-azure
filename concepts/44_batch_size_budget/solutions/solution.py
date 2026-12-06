"""Batch size changes the number of updates in an epoch.

The same 24 training records are used with three batch sizes. Every batch gives one update.
A record presentation is one use of one training record in one update.

Run the program:    python starter.py
Check your steps:   python checks.py
"""

# Your prediction, before you write code: the run stops after 8 updates.
# How many epochs does the run with B = 12 complete? "1", "2", "4" or "8".
MY_PREDICTION = ""

# ---- Given numbers -------------------------------------------------------------------
N = 24                    # training records
BATCH_SIZES = [3, 6, 12]  # the three runs that we compare
EPOCHS = 2                # budget 1: the same number of epochs
STOP_AFTER = 8            # budget 2: the same number of updates


# ---- Given: from the card about epochs and updates -----------------------------------
def batch_sizes(n, batch):
    """Return the list of batch sizes of one epoch. The last batch can be smaller; keep it."""
    return [min(batch, n - start) for start in range(0, n, batch)]


def updates_per_epoch(n, batch):
    """Return the number of updates in one epoch: ceil(n / batch), as an int."""
    return (n + batch - 1) // batch


# STEP 1 -------------------------------------------------------------------------------
def updates_for_epochs(n, batch, epochs):
    """Return the number of updates in `epochs` full epochs, as an int."""
    return epochs * updates_per_epoch(n, batch)  # every epoch has the same number of updates
# END STEP 1 ---------------------------------------------------------------------------


# STEP 2 -------------------------------------------------------------------------------
def presentations(n, batch, updates):
    """Return the record presentations of the first `updates` updates: the sum of the actual batch sizes."""
    sizes = batch_sizes(n, batch)  # the batches of one epoch, in order
    return sum(sizes[k % len(sizes)] for k in range(updates))  # every epoch repeats the same batches
# END STEP 2 ---------------------------------------------------------------------------


# STEP 3 -------------------------------------------------------------------------------
def epochs_done(n, shown):
    """Return how many epochs `shown` record presentations make: shown / n, as a float."""
    return shown / n  # one epoch = n presentations
# END STEP 3 ---------------------------------------------------------------------------


# ---- Given program: uses your three functions ----------------------------------------
def main():
    print("Batch size and the training budget")
    print(f"N = {N} training records. One update after every batch.")
    print()
    print(f"Part 1. The same budget of {EPOCHS} epochs")
    print("   B  updates/epoch  updates  presentations")
    for b in BATCH_SIZES:
        ups = updates_for_epochs(N, b, EPOCHS)  # Step 1
        print(f"{b:4}  {updates_per_epoch(N, b):13}  {ups:7}  {presentations(N, b, ups):13}")  # Step 2
    print()
    print(f"Part 2. The same budget of {STOP_AFTER} updates")
    print("   B  presentations  epochs")
    for b in BATCH_SIZES:
        shown = presentations(N, b, STOP_AFTER)  # Step 2
        print(f"{b:4}  {shown:13}  {epochs_done(N, shown):6.2f}")  # Step 3
    print()
    small = presentations(5, 2, 4)
    print(f"Part 3. A last batch that is smaller: N = 5, B = 2, batches {batch_sizes(5, 2)}")
    print(f"  4 updates = {small} presentations = {epochs_done(5, small):.2f} epochs")
    print()
    last = presentations(N, BATCH_SIZES[-1], STOP_AFTER)
    print(f"Your prediction for B = {BATCH_SIZES[-1]}: {MY_PREDICTION or '(not written)'}")
    print(f"Result: {STOP_AFTER} updates = {last} presentations = {epochs_done(N, last):.2f} epochs")


if __name__ == "__main__":
    try:
        main()
    except NotImplementedError as missing:
        print()
        print(f"Stopped: {missing} is not written yet.")
        print("Write that step, then run:  python checks.py")

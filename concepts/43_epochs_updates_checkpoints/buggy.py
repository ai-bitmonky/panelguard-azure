"""Count epochs, updates and saved checkpoints.

A training run uses the training records in batches. One batch gives one update of the weights.
One epoch is one full pass through all training records.
A checkpoint is a saved training state after a chosen update.

Run the program:    python starter.py
Check your steps:   python checks.py
"""

# Your prediction, before you write code: N = 5 records and batch size B = 2.
# How many updates are in one epoch? "2", "2.5" or "3".
MY_PREDICTION = ""

# ---- Given numbers -------------------------------------------------------------------
N = 24              # training records
B = 6               # batch size: the records used together for one update
EPOCHS = 3          # planned full passes through the training set
CHECKPOINT_AT = 10  # a checkpoint is saved after this update
SMALL_N = 5         # a small example where the last batch is smaller
SMALL_B = 2


# STEP 1 -------------------------------------------------------------------------------
def batch_sizes(n, batch):
    """Return the list of batch sizes of one epoch. The last batch can be smaller; keep it."""
    full, rest = divmod(n, batch)  # full batches and leftover records
    sizes = [batch] * full
    if rest:
        sizes.append(rest)  # last partial batch
    return sizes
# END STEP 1 ---------------------------------------------------------------------------


# STEP 2 -------------------------------------------------------------------------------
def updates_per_epoch(n, batch):
    """Return the number of updates in one epoch: ceil(n / batch), as an int."""
    return n // batch  # number of batches per epoch
# END STEP 2 ---------------------------------------------------------------------------


# STEP 3 -------------------------------------------------------------------------------
def position(update, per_epoch):
    """Return (complete epochs, batches done in the next epoch) after `update` updates."""
    epochs_done = update // per_epoch  # finished passes
    in_epoch = update - epochs_done * per_epoch  # batches into the current pass
    return epochs_done, in_epoch
# END STEP 3 ---------------------------------------------------------------------------


# ---- Given program: uses your three functions ----------------------------------------
def main():
    print("Epochs, updates and checkpoints")
    print(f"N = {N} training records, batch size B = {B}, planned epochs = {EPOCHS}")
    print()
    sizes = batch_sizes(N, B)  # Step 1
    per_epoch = updates_per_epoch(N, B)  # Step 2
    print("Part 1. The batches of one epoch")
    first = 1
    for k, size in enumerate(sizes, start=1):
        print(f"  batch {k}: records {first}-{first + size - 1} ({size} records)")
        first += size
    print(f"  updates in one epoch = {per_epoch}")
    small = batch_sizes(SMALL_N, SMALL_B)
    print(f"  small example N = {SMALL_N}, B = {SMALL_B}: batch sizes {small}, "
          f"updates in one epoch = {updates_per_epoch(SMALL_N, SMALL_B)}")
    print()
    print("Part 2. The updates of each epoch (* = a checkpoint is saved after this update)")
    for e in range(EPOCHS):
        numbers = range(e * per_epoch + 1, (e + 1) * per_epoch + 1)
        print(f"  epoch {e + 1}: updates " + " ".join(f"{u}{'*' if u == CHECKPOINT_AT else ''}" for u in numbers))
    print()
    done, into = position(CHECKPOINT_AT, per_epoch)  # Step 3
    print(f"Part 3. The checkpoint after update {CHECKPOINT_AT}")
    if into:
        print(f"  {done} complete epoch{'' if done == 1 else 's'} + {into} of {per_epoch} batches of epoch {done + 1}")
    else:
        print(f"  {done} complete epoch{'' if done == 1 else 's'}. The next update starts epoch {done + 1}.")
    print("  To predict only: keep the weights and the bias.")
    print("  To resume training exactly: also keep the optimizer state, the counters,")
    print("  and the data order and random state.")
    print()
    print(f"Your prediction for N = {SMALL_N}, B = {SMALL_B}: {MY_PREDICTION or '(not written)'}")
    print(f"Result: {updates_per_epoch(SMALL_N, SMALL_B)} updates in one epoch (batch sizes {small})")


if __name__ == "__main__":
    try:
        main()
    except NotImplementedError as missing:
        print()
        print(f"Stopped: {missing} is not written yet.")
        print("Write that step, then run:  python checks.py")

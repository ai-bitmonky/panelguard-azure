"""Epochs, batches and updates: one epoch is one complete pass through the training set.

A batch is the set of records used together for one update.
An epoch ends when every training record has been used once.
The training set does not change between epochs; only the order can change.

Run the program:    python starter.py
Check your steps:   python checks.py
"""
import math

# Your prediction, before you write code: "2", "3", "6" or "12" (updates after 2 epochs, 6 records, batch size 2).
MY_PREDICTION = ""

# ---- Given numbers -------------------------------------------------------------------
# Case 1: our three panels, all in one batch.
PANEL_ORDERS = [["P101", "P102", "P103"], ["P101", "P102", "P103"]]  # epoch 1, epoch 2
# Case 2: six training records, two records per batch. Epoch 2 uses a shuffled order.
RECORD_ORDERS = [["A", "B", "C", "D", "E", "F"], ["D", "A", "F", "B", "C", "E"]]
BATCH_SIZE = 2


# STEP 1 -------------------------------------------------------------------------------
def make_batches(order, batch_size):
    """Split the list order into consecutive batches of batch_size records; the last batch may be shorter."""
    return [order[i:i + batch_size] for i in range(0, len(order), batch_size)]  # one slice per batch
# END STEP 1 ---------------------------------------------------------------------------


# STEP 2 -------------------------------------------------------------------------------
def updates_per_epoch(n_records, batch_size):
    """Return the number of updates in one epoch: one per batch, including a shorter last batch."""
    return math.ceil(n_records / batch_size)  # a shorter last batch still gives an update
# END STEP 2 ---------------------------------------------------------------------------


# STEP 3 -------------------------------------------------------------------------------
def training_log(orders, batch_size):
    """Return a list of (epoch, update, batch): epochs count from 1, update numbers continue across epochs."""
    log = []
    update = 0  # counts all updates, over all epochs
    for epoch, order in enumerate(orders, start=1):  # one order per epoch
        for batch in make_batches(order, batch_size):
            update += 1  # one update after each batch
            log.append((epoch, update, batch))
    return log
# END STEP 3 ---------------------------------------------------------------------------


# ---- Given program: uses your three functions ----------------------------------------
def show_case(title, orders, batch_size):
    n = len(orders[0])
    print(title)
    print(f"N = {n} records, batch size B = {batch_size}")
    print(f"Step 1  epoch 1 batches: {make_batches(orders[0], batch_size)}")
    print(f"Step 2  updates per epoch: {updates_per_epoch(n, batch_size)}")
    print("Step 3  epoch  update  batch")
    log = training_log(orders, batch_size)
    for epoch, update, batch in log:
        print(f"        {epoch:5d}  {update:6d}  {', '.join(batch)}")
    uses = {}
    for _, _, batch in log:
        for record in batch:
            uses[record] = uses.get(record, 0) + 1
    times = " or ".join(str(t) for t in sorted(set(uses.values())))
    print(f"After {len(orders)} epochs: {len(log)} updates; each record was used {times} times.")
    print()
    return log


def main():
    print("Epochs, batches and updates")
    print()
    show_case("Case 1. Our three panels", PANEL_ORDERS, 3)
    log = show_case("Case 2. Six records, shuffled in epoch 2", RECORD_ORDERS, BATCH_SIZE)
    print(f"Your prediction: {MY_PREDICTION or '(not written)'}")
    print(f"Result: {len(log)} updates after {len(RECORD_ORDERS)} epochs.")


if __name__ == "__main__":
    try:
        main()
    except NotImplementedError as missing:
        print()
        print(f"Stopped: {missing} is not written yet.")
        print("Write that step, then run:  python checks.py")

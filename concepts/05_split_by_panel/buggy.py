"""Split the physical panels, not their photographs.

One physical panel can have several photos (view A, view B, later augmented copies).
Every physical panel goes into exactly one split: train, validation or test.
All photos of a panel go with it. A panel with photos in two splits is leakage.

Run the program:    python starter.py
Check your steps:   python checks.py
"""

# Your prediction, before you write code: can the two views of P101 be in different splits? "yes" or "no".
MY_PREDICTION = ""

# ---- Given numbers -------------------------------------------------------------------
# Photos of inspected panels. "panel" is the id of the physical panel in the photo.
PHOTOS = [
    {"photo": "IMG-1", "panel": "P101", "view": "A"},
    {"photo": "IMG-2", "panel": "P101", "view": "B"},
    {"photo": "IMG-3", "panel": "P201", "view": "A"},
    {"photo": "IMG-4", "panel": "P301", "view": "A"},
    {"photo": "IMG-5", "panel": "P301", "view": "B"},
]
# The split of each physical panel.
SPLIT_OF_PANEL = {"P101": "train", "P201": "validation", "P301": "test"}
# A split made by another tool. It split the photos, not the panels.
PHOTO_SHUFFLE_SPLIT = {"IMG-1": "train", "IMG-2": "test", "IMG-3": "validation", "IMG-4": "test", "IMG-5": "test"}


# STEP 1 -------------------------------------------------------------------------------
def group_by_panel(photos):
    """Return a dict: panel id -> list of the photo ids of that panel, in the order of photos."""
    groups = {}
    for photo in photos:
        panel_id = photo["panel"]
        if panel_id not in groups:
            groups[panel_id] = []
        groups[panel_id].append(photo["photo"])
    return groups
# END STEP 1 ---------------------------------------------------------------------------


# STEP 2 -------------------------------------------------------------------------------
def assign_splits(photos, split_of_panel):
    """Return a dict: photo id -> split. Every photo gets the split of its physical panel."""
    result = {}
    for photo in photos:
        result[photo["photo"]] = split_of_panel[photo["panel"]]
    return result
# END STEP 2 ---------------------------------------------------------------------------


# STEP 3 -------------------------------------------------------------------------------
def leaked_panels(photos, photo_splits):
    """Return the sorted panel ids whose photos are in more than one split."""
    leaked = []
    for panel_id, photo_ids in group_by_panel(photos).items():
        splits = {photo_splits[photo_id] for photo_id in photo_ids}
        if "train" in splits and "test" in splits:  # panel seen in training and in test
            leaked.append(panel_id)
    return sorted(leaked)
# END STEP 3 ---------------------------------------------------------------------------


# ---- Given program: uses your three functions ----------------------------------------
def show_split(title, photo_splits):
    print(title)
    print("photo  panel  view  split")
    for photo in PHOTOS:
        print(f"{photo['photo']}  {photo['panel']}   {photo['view']}     {photo_splits[photo['photo']]}")
    leaked = leaked_panels(PHOTOS, photo_splits)  # Step 3
    print("Leaked panels: " + (", ".join(leaked) if leaked else "none"))
    print()
    return leaked


def main():
    print("Split the physical panels, not their photographs")
    print()
    print("Part 1. Photos grouped by physical panel")
    for panel_id, photo_ids in group_by_panel(PHOTOS).items():  # Step 1
        print(f"{panel_id}: {', '.join(photo_ids)}")
    print()
    show_split("Part 2. Split by panel (your assign_splits)", assign_splits(PHOTOS, SPLIT_OF_PANEL))  # Step 2
    leaked = show_split("Part 3. Split by photo (the other tool)", PHOTO_SHUFFLE_SPLIT)
    print(f"Your prediction: {MY_PREDICTION or '(not written)'}")
    answer = "no" if "P101" in leaked else "yes"
    print(f"Result: P101 in two splits is leakage, so the answer is {answer}.")


if __name__ == "__main__":
    try:
        main()
    except NotImplementedError as missing:
        print()
        print(f"Stopped: {missing} is not written yet.")
        print("Write that step, then run:  python checks.py")

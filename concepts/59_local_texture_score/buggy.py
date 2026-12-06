"""Measure local variation before averaging it away.

P308 has a small area with a local rough texture. Its mean brightness is normal, so the two spot
readings and the mean do not show it. The patch texture score measures how much neighbouring
pixels differ. The panel score T is the largest patch score: a local score keeps a small anomaly
that one global average would dilute. (A full recipe also masks known borders and bolts first.)

Run the program:    python starter.py
Check your steps:   python checks.py
"""

# Your prediction, before you write code: the rows [5, 5, 5, 5] and [1, 9, 1, 9] both have the mean 5.
# What are their T_patch scores? "both 0", "0 and 0.8" or "both 0.8".
MY_PREDICTION = ""

# ---- Given numbers -------------------------------------------------------------------
ROWS, COLS = 12, 16
SIZE = 4     # patch size in pixels
STRIDE = 2   # step between patch starts


# ---- Given: the image and the patch positions ----------------------------------------
def make_image():
    """Brightness image of P308 (0-10): normal finish 5 and 6, and a local rough area."""
    image = []
    for r in range(ROWS):
        row = []
        for c in range(COLS):
            value = 6 if (r + c) % 3 == 0 else 5  # normal finish: a small regular variation
            if 6 <= r < 10 and 10 <= c < 14:
                value = 1 if c % 2 == 0 else 9  # local rough texture
            row.append(value)
        image.append(row)
    return image


def patch_starts(length, patch, stride):
    """Start positions of the patches along one side; they cover the whole length."""
    starts = list(range(0, length - patch + 1, stride))
    if starts[-1] + patch < length:
        starts.append(length - patch)
    return starts


# STEP 1 -------------------------------------------------------------------------------
def patch_texture(patch):
    """Return T_patch: the mean of |row[i + 1] - row[i]| over all rows of the patch, divided by 10."""
    diffs = []
    for row in patch:
        for i in range(len(row) - 1):
            diffs.append(row[i + 1] - row[i])
    return sum(diffs) / len(diffs) / 10  # mean neighbour difference, scaled
# END STEP 1 ---------------------------------------------------------------------------


# STEP 2 -------------------------------------------------------------------------------
def cut(image, top, left, size):
    """Return the size x size patch whose upper left pixel is image[top][left], as a list of rows."""
    patch = []
    for r in range(top, top + size):
        patch.append(image[r][left:left + size])  # one row of the patch
    return patch
# END STEP 2 ---------------------------------------------------------------------------


# STEP 3 -------------------------------------------------------------------------------
def panel_texture(image, size, stride):
    """Return (T, (top, left)): the largest T_patch over all patches, and where that patch starts."""
    best = (-1.0, (0, 0))
    for top in patch_starts(len(image), size, stride):
        for left in patch_starts(len(image[0]), size, stride):
            t = patch_texture(cut(image, top, left, size))
            if t > best[0]:  # keep the first patch with the largest score
                best = (t, (top, left))
    return best
# END STEP 3 ---------------------------------------------------------------------------


# ---- Given program: uses your three functions ----------------------------------------
def main():
    print("Local texture score")
    print("Part 1. Two rows with the same mean 5")
    for row in ([5, 5, 5, 5], [1, 9, 1, 9]):
        print(f"  row {row}: mean {sum(row) / len(row):g}, T_patch = {patch_texture([row]):.2f}")  # Step 1
    print()
    image = make_image()
    corner = cut(image, 0, 0, SIZE)  # Step 2
    print(f"Part 2. The first patch (top 0, left 0): {corner}")
    print()
    t, (top, left) = panel_texture(image, SIZE, STRIDE)  # Step 3
    print(f"Part 3. Patch scores ({SIZE} x {SIZE}, stride {STRIDE}), one digit:")
    for tp in patch_starts(ROWS, SIZE, STRIDE):
        print("  " + " ".join(f"{patch_texture(cut(image, tp, lf, SIZE)):.1f}"
                              for lf in patch_starts(COLS, SIZE, STRIDE)))
    whole = patch_texture(image)
    print(f"  T = largest patch score = {t:.2f} at top {top}, left {left}")
    print(f"  one score for the whole image = {whole:.2f} (the small rough area is diluted)")
    print()
    print(f"Your prediction: {MY_PREDICTION or '(not written)'}")
    print(f"Result: {patch_texture([[5, 5, 5, 5]]):g} and {patch_texture([[1, 9, 1, 9]]):g}")


if __name__ == "__main__":
    try:
        main()
    except NotImplementedError as missing:
        print()
        print(f"Stopped: {missing} is not written yet.")
        print("Write that step, then run:  python checks.py")

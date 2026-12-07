"""Compare the observed edge with the intact outline.

A chip is material that is missing from the edge. To measure it, the observed panel P304 is compared
with an intact reference of the same design:
1. Align the observed image with the reference.
2. The design holes are '.' in the reference, so they are never counted.
3. Count the missing pixels and convert them to an area in mm^2. This is a projected area, not a depth.

Run the program:    python starter.py
Check your steps:   python checks.py
"""

# Your prediction, before you write code: 320 pixels are missing, and each pixel is 0.1 mm by 0.1 mm.
# What is the missing area A? "32 mm2", "3.2 mm2" or "0.32 mm2".
MY_PREDICTION = ""

# ---- Given numbers -------------------------------------------------------------------
ROWS, COLS = 30, 60
MM_PER_PIXEL = 0.1
ALIGN_DX = 2  # the observed image lies 2 columns too far right (from the registration)


# ---- Given: the two images -----------------------------------------------------------
def make_reference():
    """The intact outline of the design. '#' = material, '.' = outside the plate or a design hole."""
    grid = []
    for r in range(ROWS):
        row = ""
        for c in range(COLS):
            plate = 2 <= r < 28 and 2 <= c < 56
            hole = (5 <= r < 8 and (6 <= c < 9 or 49 <= c < 52)) or (11 <= r < 19 and 25 <= c < 33)
            row += "#" if plate and not hole else "."
        grid.append(row)
    return grid


def make_observed():
    """The camera image of P304: a chipped lower right corner, captured 2 columns too far right."""
    grid = []
    for r, row in enumerate(make_reference()):
        chip = 5 + 2 * (r - 12) if 12 <= r < 28 else 0  # the chip is wider towards the lower edge
        row = row[:56 - chip] + "." * chip + row[56:]
        grid.append(".." + row[:-2])  # the capture offset
    return grid


# STEP 1 -------------------------------------------------------------------------------
def align(observed, dx):
    """Return the image shifted dx columns to the left: each row loses its first dx characters
    and gets dx '.' at the end, so the length stays the same."""
    return [row[dx:] + "." * dx for row in observed]  # move every row left by dx
# END STEP 1 ---------------------------------------------------------------------------


# STEP 2 -------------------------------------------------------------------------------
def missing_pixels(reference, observed):
    """Return the number of pixels that are '#' in the reference and '.' in the observed image."""
    count = 0
    for ref_row, obs_row in zip(reference, observed):
        for ref_px, obs_px in zip(ref_row, obs_row):
            if ref_px == "#" and obs_px == ".":  # material expected, material missing
                count += 1
    return count
# END STEP 2 ---------------------------------------------------------------------------


# STEP 3 -------------------------------------------------------------------------------
def area_mm2(pixels, mm_per_pixel):
    """Return the area in mm^2: pixels x (mm_per_pixel)^2, because one pixel is mm_per_pixel by mm_per_pixel."""
    return pixels * mm_per_pixel ** 2  # one pixel covers 0.1 mm x 0.1 mm = 0.01 mm^2
# END STEP 3 ---------------------------------------------------------------------------


# ---- Given program: uses your three functions ----------------------------------------
def main():
    print("Chip area from the intact outline")
    reference, observed = make_reference(), make_observed()
    aligned = align(observed, ALIGN_DX)  # Step 1
    print("Part 1. The lower right corner, reference and aligned observed image (# = material)")
    for r in range(10, 30):
        print(f"  {reference[r][24:58]}   {aligned[r][24:58]}")
    print()
    raw = missing_pixels(reference, observed)  # Step 2
    missing = missing_pixels(reference, aligned)
    print("Part 2. Missing pixels")
    print(f"  without alignment: {raw}   (false differences along the edges and the holes)")
    print(f"  after alignment:   {missing}")
    a = area_mm2(missing, MM_PER_PIXEL)  # Step 3
    print()
    print(f"Part 3. A = {missing} x ({MM_PER_PIXEL} mm)^2 = {missing} x {MM_PER_PIXEL ** 2:.2f} mm^2 = {a:.1f} mm^2")
    print("  This is the projected missing area, not the depth of the chip.")
    print()
    print(f"Your prediction: {MY_PREDICTION or '(not written)'}")
    print(f"Result: A = {a:.1f} mm2")


if __name__ == "__main__":
    try:
        main()
    except NotImplementedError as missing:
        print()
        print(f"Stopped: {missing} is not written yet.")
        print("Write that step, then run:  python checks.py")

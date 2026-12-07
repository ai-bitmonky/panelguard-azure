"""Write the measurement recipe before comparing models.

The recipe fixes the capture and the extraction: a 640 x 480 image at 0.1 mm per pixel,
32 x 32 pixel patches with a stride of 16 pixels over the whole panel, and a candidate rule
for cracks. Choose these settings on training and validation data, freeze them, then apply
them unchanged to the final test.

Run the program:    python starter.py
Check your steps:   python checks.py
"""

# Your prediction, before you write code: how many 32 x 32 patches with a stride of 16 pixels
# cover a 640 x 480 image? "300", "600", "1131" or "1200".
MY_PREDICTION = ""

# ---- Given numbers -------------------------------------------------------------------
IMAGE_W, IMAGE_H = 640, 480  # aligned image, in pixels
MM_PER_PIXEL = 0.1           # calibration
PATCH = 32                   # patch size in pixels
STRIDE = 16                  # step between patch starts in pixels
MIN_CONTRAST = 3             # crack candidate rule: contrast >= 3
CRACK_WIDTH_MM = 0.3         # the smallest crack that matters
# Three dark places on panels: (name, local brightness, background brightness), scale 0-10.
PLACES = [("crack", 2, 7), ("shadow", 3, 7), ("scratch mark", 5, 7)]


# STEP 1 -------------------------------------------------------------------------------
def width_in_pixels(width_mm, mm_per_pixel):
    """Return the width in pixels: width_mm / mm_per_pixel, as a float (not cut to a whole number)."""
    return width_mm / mm_per_pixel  # millimetres divided by millimetres per pixel
# END STEP 1 ---------------------------------------------------------------------------


# STEP 2 -------------------------------------------------------------------------------
def patch_starts(length, patch, stride):
    """Return the start positions of the patches along one side. They must cover the whole length:
    0, stride, 2 * stride, ... while start + patch <= length, plus one last patch at length - patch if needed."""
    starts = list(range(0, length - patch + 1, stride))  # every full step that fits
    if starts[-1] + patch < length:
        starts.append(length - patch)  # one more patch, flush with the edge
    return starts
# END STEP 2 ---------------------------------------------------------------------------


# STEP 3 -------------------------------------------------------------------------------
def is_candidate(local, background, min_contrast):
    """Return True when contrast = background - local is at least min_contrast."""
    return background - local >= min_contrast  # a darker line on a brighter surface
# END STEP 3 ---------------------------------------------------------------------------


# ---- Given program: uses your three functions ----------------------------------------
def main():
    print("The measurement recipe")
    print(f"Image {IMAGE_W} x {IMAGE_H} pixels, {MM_PER_PIXEL} mm per pixel, patches {PATCH} x {PATCH}, "
          f"stride {STRIDE}")
    print()
    px = width_in_pixels(CRACK_WIDTH_MM, MM_PER_PIXEL)  # Step 1
    print(f"Part 1. Resolution: a crack of {CRACK_WIDTH_MM} mm is {px:.1f} pixels wide.")
    print("  Three pixels do not guarantee detection: blur and contrast still matter.")
    print()
    xs = patch_starts(IMAGE_W, PATCH, STRIDE)  # Step 2
    ys = patch_starts(IMAGE_H, PATCH, STRIDE)
    print("Part 2. Patches over the whole panel")
    print(f"  across: {len(xs)} starts, first {xs[:3]}, last {xs[-1]} (ends at {xs[-1] + PATCH} of {IMAGE_W})")
    print(f"  down:   {len(ys)} starts, first {ys[:3]}, last {ys[-1]} (ends at {ys[-1] + PATCH} of {IMAGE_H})")
    print(f"  patches: {len(xs)} x {len(ys)} = {len(xs) * len(ys)}")
    print(f"  overlap of neighbours: {PATCH - STRIDE} of {PATCH} pixels = {(PATCH - STRIDE) / PATCH:.0%}")
    print()
    print(f"Part 3. Crack candidate rule: contrast = background - local >= {MIN_CONTRAST}")
    for name, local, background in PLACES:
        ok = is_candidate(local, background, MIN_CONTRAST)  # Step 3
        print(f"  {name:<12} local {local}, background {background}, contrast {background - local}: "
              f"{'candidate' if ok else 'not a candidate'}")
    print("  A candidate is evidence for review. The inspection gives the true label.")
    print()
    print(f"Your prediction (number of patches): {MY_PREDICTION or '(not written)'}")
    print(f"Result: {len(xs) * len(ys)}")


if __name__ == "__main__":
    try:
        main()
    except NotImplementedError as missing:
        print()
        print(f"Stopped: {missing} is not written yet.")
        print("Write that step, then run:  python checks.py")

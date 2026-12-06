"""Look across the surface for a connected thin line.

The camera image of the whole panel P306 was split into overlapping patches, and a thin-line
mask was traced: '#' marks a crack-like pixel. The crack length L is the length of the longest
connected crack-like line. For a traced line one pixel wide, its length in pixels is its number
of pixels. L in mm = pixels x mm per pixel.

Run the program:    python starter.py
Check your steps:   python checks.py
"""

# Your prediction, before you write code: the traced crack has 80 pixels and the calibration is
# 0.1 mm per pixel. What is L? "0.8 mm", "8 mm" or "80 mm".
MY_PREDICTION = ""

# ---- Given numbers -------------------------------------------------------------------
MM_PER_PIXEL = 0.1
# The thin-line mask of panel P306 (16 rows x 64 columns). '#' = crack-like pixel.
MASK = [
    "................................................................",
    "..................................................#.............",
    "................................................................",
    "................................................................",
    "................................................................",
    ".###..####...##....###..####...##....###..####...##....###..#...",
    "....#.#...##.#.##..#..#.#...##.#.##..#..#.#...##.#.##..#..#.#...",
    "....##.....##...###...##.....##...###...##.....##...###...##....",
    "................................................................",
    "......#.........................................................",
    "................................................................",
    "........................................#.......................",
    "................................................................",
    "................................................................",
    "........############............................................",
    "................................................................",
]


# STEP 1 -------------------------------------------------------------------------------
def neighbours(r, c, rows, cols):
    """Return the list of the (row, col) positions around (r, c) inside the image: up to 8, diagonals included."""
    result = []
    for dr in (-1, 0, 1):
        for dc in (-1, 0, 1):
            if (dr, dc) != (0, 0) and 0 <= r + dr < rows and 0 <= c + dc < cols:  # not itself, inside the image
                result.append((r + dr, c + dc))
    return result
# END STEP 1 ---------------------------------------------------------------------------


# STEP 2 -------------------------------------------------------------------------------
def line_sizes(mask):
    """Group the '#' pixels into connected lines (through neighbours). Return the sizes, largest first."""
    rows, cols = len(mask), len(mask[0])
    seen = set()
    sizes = []
    for r in range(rows):
        for c in range(cols):
            if mask[r][c] != "#" or (r, c) in seen:
                continue
            seen.add((r, c))
            todo = [(r, c)]  # a new line starts here
            size = 0
            while todo:
                pr, pc = todo.pop()
                size += 1
                for nr, nc in neighbours(pr, pc, rows, cols):
                    if mask[nr][nc] == "#" and (nr, nc) not in seen:  # a connected crack pixel
                        seen.add((nr, nc))
                        todo.append((nr, nc))
            sizes.append(size)
    return sorted(sizes, reverse=True)
# END STEP 2 ---------------------------------------------------------------------------


# STEP 3 -------------------------------------------------------------------------------
def crack_length_mm(sizes, mm_per_pixel):
    """Return L: the size of the longest line (pixels) times mm_per_pixel. Return 0.0 when there is no line."""
    return max(sizes) * mm_per_pixel if sizes else 0.0  # longest connected line, in mm
# END STEP 3 ---------------------------------------------------------------------------


# ---- Given program: uses your three functions ----------------------------------------
def main():
    print("Crack length from a connected thin line")
    print(f"Mask {len(MASK)} x {len(MASK[0])} pixels, {sum(row.count('#') for row in MASK)} crack-like pixels, "
          f"{MM_PER_PIXEL} mm per pixel")
    print(f"Neighbours of pixel (6, 4): {neighbours(6, 4, len(MASK), len(MASK[0]))}")  # Step 1
    print()
    sizes = line_sizes(MASK)  # Step 2
    print(f"Connected lines (pixels, largest first): {sizes}")
    L = crack_length_mm(sizes, MM_PER_PIXEL)  # Step 3
    print(f"L = {max(sizes) if sizes else 0} pixels x {MM_PER_PIXEL} mm = {L:.1f} mm")
    print()
    print("Other lines: a straight 12-pixel mark (1.2 mm) and single pixels (noise).")
    print("A scratch or a seam can also form a line: line contrast and shape checks are still needed.")
    print()
    print(f"Your prediction: {MY_PREDICTION or '(not written)'}")
    print(f"Result: L = {L:.1f} mm")


if __name__ == "__main__":
    try:
        main()
    except NotImplementedError as missing:
        print()
        print(f"Stopped: {missing} is not written yet.")
        print("Write that step, then run:  python checks.py")

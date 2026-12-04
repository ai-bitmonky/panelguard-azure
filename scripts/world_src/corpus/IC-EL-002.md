# IC-EL-002 Defect catalogue with examples

| Field | Value |
|---|---|
| Document | IC-EL-002 |
| Revision | A |
| Status | EFFECTIVE |
| Effective date | 2026-03-15 |
| Product family | all |
| Owner | Quality Engineering, site PUNE-01 |

## 1 Purpose

This catalogue describes how each defect class looks in an EL image and which look-alikes cause wrong decisions.
Limits are not repeated here. Limits are in IC-EL-001 (use the effective revision).

## 2 Defect classes

| Class | How it looks in EL | Typical cause |
|---|---|---|
| crack | Sharp dark line crossing fingers, often branching from an edge or a busbar | Mechanical stress in stringing or handling |
| dark_area | A region with no or weak light emission, with a clear edge | Cell area isolated by a crack, or a contact fault |
| finger_break | Short dark gap between two bright fingers, perpendicular to the finger | Printing fault in metallisation |
| good | Even emission, fingers continuous, no sharp dark lines | - |

## 3 Look-alikes

### 3.1 Poly grain boundary versus crack

Poly cells show many grains. Grain boundaries appear as soft grey lines with no fixed direction.
A crack is darker, sharper and crosses fingers. Under over-exposure or a hazy lens, grain boundaries gain contrast
and can be mistaken for cracks. This is the most common cause of false rejects on poly cells.

### 3.2 Finger break versus dark area

A single finger break is a short gap along one finger. A dark area covers several fingers and has an area edge.

### 3.3 Dust on the lens versus dark area

Dust on the camera lens creates the same soft dark spot at the same image position on every cell.
A real dark area moves with the cell. Check three images in a row before calling a dark area.

## 4 Figure captions

* Figure 1 - Mono cell, crack of about 12 mm starting at the left busbar (reject under IC-EL-001 Rev C).
* Figure 2 - Poly cell, grain boundaries only (good). Note the soft edges and no crossing of fingers.
* Figure 3 - Poly cell imaged at 46 ms exposure: the same grain boundaries now look like cracks (false reject).
* Figure 4 - Mono cell with 5 interrupted fingers in one row (manual review).
* Figure 5 - Dark area of about 9% of the cell, caused by a crack that isolates a corner (reject).
* Figure 6 - Dust spot on the lens: same position on three consecutive cells (not a cell defect).

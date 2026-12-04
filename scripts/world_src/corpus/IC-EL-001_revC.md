# IC-EL-001 EL inspection acceptance criteria

| Field | Value |
|---|---|
| Document | IC-EL-001 |
| Revision | C |
| Status | EFFECTIVE |
| Effective date | 2026-10-01 |
| Supersedes | Revision B (2025-06-01) |
| Product family | mono and poly cells |
| Owner | Quality Engineering, site PUNE-01 |

## 1 Purpose

This document defines when a solar cell imaged at an electroluminescence (EL) station is accepted or rejected.
It applies to stations EL-01 (line L1) and EL-03 (line L2) and to both product variants, mono and poly.

## 2 What changed in Revision C

1. The crack limit is tightened from 15 mm to 10 mm.
2. New rule: any crack touching a busbar is a reject, whatever its length.
3. Reason: field returns in 2026 showed that cracks touching a busbar grow during thermal cycling and isolate cell areas.

## 3 Scope

1. Applies to every cell imaged at an EL station after stringing and before lamination.
2. Applies to automatic decisions and to manual review decisions alike.
3. Does not cover visual (non-EL) defects such as glass chips or soldering marks.

## 4 Image requirements

1. Image resolution: 0.2 mm per pixel or finer at the cell surface. A 10 mm crack therefore spans at least 50 pixels.
2. Exposure inside the window given in SOP-EL-010 (20 to 40 ms).
3. An image that is too dark, blurred or blank is not judged. The cell goes to manual review.

## 5 Acceptance criteria

### 5.1 Cracks

A crack is a dark line that crosses one or more fingers. Measure the crack length along the line in mm.

1. Reject if crack length > 10 mm.
2. Reject any crack touching a busbar, whatever its length.
3. A crack of 10 mm or shorter that does not touch a busbar is accepted and recorded in the shift log.
4. Poly cells: grain boundaries can look like cracks. A grain boundary does not cross fingers as a sharp dark line.
   When in doubt, send the cell to manual review (see IC-EL-002, section 3).

### 5.2 Dark areas

1. Mono: reject if the inactive (dark) area is more than 5% of the cell area.
2. Poly: reject if the inactive (dark) area is more than 8% of the cell area.

### 5.3 Finger interruptions

1. Accept up to 3 interrupted fingers per cell.
2. More than 3 interrupted fingers: send the cell to manual review.

### 5.4 Acceptance table

| Defect | Product | Limit | Action |
|---|---|---|---|
| crack | mono | length > 10 mm | reject |
| crack | poly | length > 10 mm | reject |
| crack | mono / poly | any crack touching a busbar | reject |
| crack | mono / poly | length <= 10 mm, not touching a busbar | accept, record in shift log |
| dark_area | mono | inactive area > 5% of cell | reject |
| dark_area | poly | inactive area > 8% of cell | reject |
| finger_break | mono / poly | more than 3 interrupted fingers | manual review |

## 6 Records

Record every reject with the cell id, defect type and measured size. Keep EL images for 3 years.
Cells inspected before 2026-10-01 are judged against Revision B.

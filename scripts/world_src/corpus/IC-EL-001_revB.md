# IC-EL-001 EL inspection acceptance criteria

| Field | Value |
|---|---|
| Document | IC-EL-001 |
| Revision | B |
| Status | SUPERSEDED by Revision C on 2026-10-01 |
| Effective date | 2025-06-01 |
| Product family | mono and poly cells |
| Owner | Quality Engineering, site PUNE-01 |

> This revision is superseded. Keep it for reference and for audits of cells inspected before 2026-10-01 only.

## 1 Purpose

This document defines when a solar cell imaged at an electroluminescence (EL) station is accepted or rejected.
It applies to stations EL-01 (line L1) and EL-03 (line L2) and to both product variants, mono and poly.

## 2 Scope

1. Applies to every cell imaged at an EL station after stringing and before lamination.
2. Applies to automatic decisions and to manual review decisions alike.
3. Does not cover visual (non-EL) defects such as glass chips or soldering marks.

## 3 Image requirements

1. Image resolution: 0.2 mm per pixel or finer at the cell surface.
2. Exposure inside the window given in SOP-EL-010 (20 to 40 ms).
3. An image that is too dark, blurred or blank is not judged. The cell goes to manual review.

## 4 Acceptance criteria

### 4.1 Cracks

A crack is a dark line that crosses one or more fingers. Measure the crack length along the line in mm.

1. Reject if crack length > 15 mm.
2. A crack of 15 mm or shorter is accepted and recorded in the shift log.

### 4.2 Dark areas

1. Mono: reject if the inactive (dark) area is more than 5% of the cell area.
2. Poly: reject if the inactive (dark) area is more than 8% of the cell area.

### 4.3 Finger interruptions

1. Accept up to 3 interrupted fingers per cell.
2. More than 3 interrupted fingers: send the cell to manual review.

### 4.4 Acceptance table

| Defect | Product | Limit | Action |
|---|---|---|---|
| crack | mono | length > 15 mm | reject |
| crack | poly | length > 15 mm | reject |
| crack | mono / poly | length <= 15 mm | accept, record in shift log |
| dark_area | mono | inactive area > 5% of cell | reject |
| dark_area | poly | inactive area > 8% of cell | reject |
| finger_break | mono / poly | more than 3 interrupted fingers | manual review |

## 5 Records

Record every reject with the cell id, defect type and measured size. Keep EL images for 3 years.

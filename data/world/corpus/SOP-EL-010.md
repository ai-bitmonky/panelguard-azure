# SOP-EL-010 EL station operation and reshoot procedure

| Field | Value |
|---|---|
| Document | SOP-EL-010 |
| Revision | B |
| Status | EFFECTIVE |
| Effective date | 2026-05-01 |
| Product family | all |
| Applies to | EL-01 (line L1), EL-03 (line L2) |

## 1 Start of shift (every shift: A 06-14, B 14-22, C 22-06)

1. Check that the dark enclosure door is closed and the interlock light is green.
2. Image the golden reference cell. Its mean grey level must be 120 +/- 10.
3. Read the exposure time on the station screen. It must be inside 20 to 40 ms (nominal 30 ms).
4. If the golden cell or the exposure is out of range, stop the station and call maintenance (MNT-EL-020).

## 2 Camera settings

| Setting | Value | Unit |
|---|---|---|
| Exposure time | 20 to 40 (nominal 30) | ms |
| Gain | 0 to 6 | dB |
| Forward current | 8.0 to 9.0 | A |
| Image size | 1024 x 1024 | pixels |

The station adjusts exposure automatically to keep the golden-cell grey level. A slow rise in exposure means the
optical path is losing light (lens haze or dust) or the camera needs calibration.

## 3 Reshoot procedure

1. When the system returns NO_VERDICT (photo unusable), reseat the cell and take a second photo.
2. A maximum of 2 photos per cell is allowed: the first photo and one reshoot.
3. If the second photo is also unusable, do not take a third photo. Send the cell to manual review.
4. Never move a cell to PASS by hand without a manual review decision recorded in the console.

## 4 Manual review

1. Review cells in the order the review queue shows them.
2. Decide pass or stop using the effective revision of IC-EL-001.
3. Record the defect type for every stop: crack, dark_area or finger_break.
4. Target review time: 30 seconds per cell. Escalate unclear cells to the quality engineer on shift.

## 5 Escalation

If the share of cells sent to review in one shift is more than twice the normal level, inform the quality engineer
and the maintenance planner before the end of the shift.

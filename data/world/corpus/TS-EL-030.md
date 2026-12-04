# TS-EL-030 Troubleshooting guide: rising false rejects / missed cracks

| Field | Value |
|---|---|
| Document | TS-EL-030 |
| Revision | A |
| Status | EFFECTIVE |
| Effective date | 2026-04-10 |
| Product family | all |

## 1 How to use this guide

1. Confirm the symptom with data: compare the last 3 days with the 7 days before, per station, shift and product variant.
2. A false reject is a cell that the system stopped or sent to review and that a person then passed.
3. Work through the table from top to bottom. Change one thing at a time and record it.

## 2 Symptom table

| Symptom | Likely cause | Check |
|---|---|---|
| False rejects rise on poly cells, mono almost unchanged | Lens haze or over-exposure: grain boundaries gain contrast and look like cracks | Lens cleaning date (interval 7 days); exposure trend (window 20 to 40 ms) |
| False rejects rise in one shift only | Temperature-driven exposure drift in that shift | Sensor temperature and exposure per hour for that shift |
| Exposure trend rising over several days | Lens haze, overdue calibration | Maintenance log: last lens cleaning and last calibration (interval 30 days) |
| Rejects repeat at the same position on the cell | Stringer misalignment pressing the cell | Stringer alignment check; compare with the other line |
| Missed cracks (escapes found later) | Under-exposure, focus, model threshold too high | Golden cell grey level; focus; review the threshold change log |
| Many NO_VERDICT results | Dirty enclosure, light leak, wrong cell position | Enclosure check; reseat; see SOP-EL-010 reshoot rules |

## 3 Corrective actions

1. Lens haze or dust: clean the lens (MNT-EL-020 section 2), then recalibrate exposure (MNT-EL-020 section 3).
2. Do not change the model thresholds to hide false rejects. Thresholds change only through a release with quality sign-off.
3. After the fix, watch the next full shift and compare the false-reject rate with the previous 7 days.

## 4 Evidence to attach to a work order

* Station id, shift and product variant affected.
* False-reject rate before and after, with cell counts.
* Exposure and sensor temperature trend.
* Last lens cleaning and calibration dates from the maintenance log.

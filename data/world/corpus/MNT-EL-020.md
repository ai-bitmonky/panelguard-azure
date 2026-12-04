# MNT-EL-020 EL camera maintenance and calibration

| Field | Value |
|---|---|
| Document | MNT-EL-020 |
| Revision | A |
| Status | EFFECTIVE |
| Effective date | 2026-02-01 |
| Product family | all |
| Owner | Maintenance, site PUNE-01 |

## 1 Intervals

| Task | Interval | Who | Record |
|---|---|---|---|
| Lens cleaning | every 7 days | maintenance technician | maintenance log, activity lens_cleaning |
| Exposure calibration with golden cell | every 30 days | maintenance technician | maintenance log, activity calibration |
| Enclosure light-leak check | every 30 days | maintenance technician | maintenance log |
| Stringer alignment check | every 90 days | line maintenance | maintenance log |

A task is overdue on the day after its interval ends. An overdue task must be planned within 1 shift.

## 2 Lens cleaning

1. Stop the station and open the dark enclosure.
2. Remove dust with dry, filtered air.
3. Wipe the lens with a lint-free tissue and lens fluid, from the centre outwards.
4. Image the golden cell. The mean grey level must be 120 +/- 10 at 30 ms.
5. Record the activity, the grey level and the exposure time in the maintenance log.

## 3 Exposure calibration

1. Let the camera warm up for 20 minutes.
2. Image the golden cell at 30 ms and adjust the gain until the mean grey level is 120 +/- 10.
3. Check uniformity: the four corners of the golden cell must be within 10% of the centre grey level.
4. Reset the automatic exposure reference and record the new values.

## 4 Symptoms and checks

| Symptom | Likely cause | Check |
|---|---|---|
| Exposure rises slowly over days | Lens haze or dust, sensor ageing | Clean lens, then calibrate |
| Same dark spot on every image | Dust on the lens | Clean lens |
| Images darker at the corners | Lens or camera misaligned | Check mounting, calibrate |
| Exposure higher in the afternoon shift | Sensor temperature rise | Check cooling fan and sensor temperature (limit 45 C) |
| Grey level of golden cell out of 120 +/- 10 | Calibration expired | Calibrate |

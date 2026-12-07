---
doc_id: SM-H55
revision: F
title: Service manual H55
doc_type: service_manual
status: retired
models: [H55]
variants: [F, V]
controllers: [K4, K5]
serial_from: 
serial_to: 
effective: 2023-05-01
---

# Service manual H55

Document SM-H55, revision F. Applies to H55F (fixed speed, belt drive) and H55V (variable speed, inverter drive) machines with K4 or K5 controllers. Alarms and their causes are in the controller manual of the machine (CM-K4 or CM-K5).

This revision is withdrawn. Use revision G.

## 1 Safety

Only trained service staff may carry out the work in this manual. Read the whole procedure before you start. Every procedure lists its own safety steps at the top; they are not optional.

- Compressed air and hot oil can cause serious injury.
- The machine can start automatically after a power failure or from a remote signal.
- Use only Halden Air parts. Other parts can change the safety certificate of the machine.

## 2 Technical data

### 2.1 Main data

| Item | H55F | H55V |
|---|---|---|
| Motor power (kW) | 55 | 55 |
| Free air delivery at 7.5 bar (m3/min) | 9.8 | 10.4 |
| Oil capacity (L) | 26 | 28 |
| Weight (kg) | 960 | 1010 |
| Drive | belt, fixed speed | direct, inverter |

### 2.2 Oil

Use only the oil listed for the variant. Do not mix the two oils. The oil type is printed on the label inside the service door.

| Item | H55F | H55V |
|---|---|---|
| Oil type | HaldenLube S-46 | HaldenLube S-32 |
| Compressor oil, 20 L can | 3001-0046 | 3001-0032 |
| Change interval (h) | 4000 | 6000 |

<!-- page 2 -->
Halden Air. SM-H55 rev F. Service manual H55. Page 2.


### 2.3 Tightening torques

| Joint | Torque (Nm) |
|---|---|
| Oil filter housing | 30 |
| Thermostatic valve cover | 45 |
| Separator vessel cover | 65 |
| Inlet valve flange | 35 |
| Air-end feet | 140 |

## 3 Service intervals

| Task | Interval (running hours) | Remark |
|---|---|---|
| Check oil level | daily | machine stopped, after 5 minutes |
| Clean the oil cooler | 2000 | more often in dusty rooms |
| Replace the oil filter element | 4000 |  |
| Replace the separator element | 8000 | or when the separator pressure drop is too high |
| Service the inlet valve | 8000 |  |
| Replace the drive belts (F) | 8000 | F machines only |
| Clean the inverter fan (V) | 4000 | V machines only |

## 4 Cooling system

The oil and the compressed air are cooled in one combined cooler. The fan pulls room air through the cooler fins. Dust and oil mist on the fins reduce the cooling, mostly in summer.

### 4.2 Clean the oil cooler

Use this procedure when the discharge temperature rises slowly over days and the room is warm. The site staff can do it; no parts are needed.

> WARNING: Switch off and isolate the machine. Lock out and tag out the main isolator with your own lock.
> WARNING: Depressurise the system. The vessel gauge must read 0 bar before you loosen any fitting.
> CAUTION: Oil and air-end parts are hot after running. Wait for the machine to cool down below 40 C.

<!-- page 3 -->
Halden Air. SM-H55 rev F. Service manual H55. Page 3.


1. Remove the top cooler cover (6 screws).
2. Blow the fins clean with dry air from the fan side, against the normal air flow. Keep the nozzle 20 cm away.
3. Wash oily fins with a mild degreaser and rinse.
4. Check the room ventilation: the room must stay below 40 C.
5. Refit the cover, start the machine and check the discharge temperature after 30 minutes.

### 4.3 Replace the inverter cooling fan (V machines)

Use this procedure on V machines when the inverter heat sink temperature alarm comes with a normal room temperature.

> WARNING: Switch off and isolate the machine. Lock out and tag out the main isolator with your own lock.
> WARNING: Variable-speed machines: after isolation wait 10 minutes so the inverter capacitors can discharge. Measure the DC bus voltage before you touch the drive.

Parts for this procedure:

| Item | H55F | H55V |
|---|---|---|
| Inverter cooling fan | - | 1092-5550 |

1. Open the inverter cabinet.
2. Disconnect the fan plug X12 and remove the 4 screws.
3. Fit the new fan with the arrow pointing out of the cabinet.
4. Reconnect X12 and test the fan from the controller service menu.

## 5 Oil system

### 5.1 Check the oil level and top up

Use this procedure when the oil level low warning (A-03) is shown, or after a discharge temperature alarm that followed such a warning. Site staff can top up oil.

> WARNING: Switch off and isolate the machine. Lock out and tag out the main isolator with your own lock.
> WARNING: Depressurise the system. The vessel gauge must read 0 bar before you loosen any fitting.
> CAUTION: Oil and air-end parts are hot after running. Wait for the machine to cool down below 40 C.

<!-- page 4 -->
Halden Air. SM-H55 rev F. Service manual H55. Page 4.


Parts for this procedure:

| Item | H55F | H55V |
|---|---|---|
| Compressor oil, 20 L can | 3001-0046 | 3001-0032 |

1. Stop the machine and wait 5 minutes for the oil to settle.
2. Read the level in the sight glass. It must be between MIN and MAX.
3. Top up through the filler plug with the oil of table 2.2 only.
4. Look for leaks at the oil filter, the cooler hoses and the drain valve.

### 5.2 Replace the thermostatic valve element

Use this procedure when the discharge temperature alarm comes with oil temperature swings or a very slow warm-up. The thermostatic valve sends the oil through or around the cooler. Older units may still have the brass element.

> WARNING: Switch off and isolate the machine. Lock out and tag out the main isolator with your own lock.
> WARNING: Depressurise the system. The vessel gauge must read 0 bar before you loosen any fitting.
> CAUTION: Oil and air-end parts are hot after running. Wait for the machine to cool down below 40 C.

Parts for this procedure:

| Item | H55F | H55V |
|---|---|---|
| Thermostatic valve element kit | 2205-5510 | 2205-5509 |

1. Drain the oil from the valve housing into a clean tray.
2. Remove the valve cover (4 bolts).
3. Pull out the old element and the O-ring.
4. Fit the new element with a new O-ring, lubricated with clean oil.
5. Fit the cover and tighten to the torque of table 2.3.
6. Refill the oil and run the machine for 30 minutes. The oil temperature must stay steady within 5 C.

### 5.3 Replace the oil filter element

<!-- page 5 -->
Halden Air. SM-H55 rev F. Service manual H55. Page 5.


Use this procedure when the oil filter pressure drop alarm is shown, or at the service interval. Hand-tight is enough on older housings.

> WARNING: Switch off and isolate the machine. Lock out and tag out the main isolator with your own lock.
> WARNING: Depressurise the system. The vessel gauge must read 0 bar before you loosen any fitting.
> CAUTION: Oil and air-end parts are hot after running. Wait for the machine to cool down below 40 C.

Parts for this procedure:

| Item | H55F | H55V |
|---|---|---|
| Oil filter element | 1625-5490 | 1625-5490 |

1. Unscrew the filter element with a strap wrench.
2. Clean the sealing face.
3. Oil the new seal and screw the new element on until the seal touches, then tighten to the torque of table 2.3.
4. Run the machine and check for leaks.

## 6 Separator

The separator element takes the oil out of the compressed air. A saturated element raises the pressure drop and lets oil into the air network.

### 6.1 Replace the separator element (F machines)

Use this procedure on F machines when the separator pressure drop alarm is shown.

> WARNING: Switch off and isolate the machine. Lock out and tag out the main isolator with your own lock.
> WARNING: Depressurise the system. The vessel gauge must read 0 bar before you loosen any fitting.

Parts for this procedure:

| Item | H55F | H55V |
|---|---|---|
| Separator element | 2906-5501 | - |

<!-- page 6 -->
Halden Air. SM-H55 rev F. Service manual H55. Page 6.


1. Remove the scavenge line.
2. Remove the vessel cover bolts in a cross pattern.
3. Lift out the element; do not drop dirt into the vessel.
4. Fit the new element and new gaskets.
5. Tighten the cover to the torque of table 2.3.

### 6.2 Replace the separator element (V machines)

Use this procedure on V machines when the separator pressure drop alarm is shown. The V vessel has a different element. Check the vessel date plate first.

> WARNING: Switch off and isolate the machine. Lock out and tag out the main isolator with your own lock.
> WARNING: Depressurise the system. The vessel gauge must read 0 bar before you loosen any fitting.
> WARNING: The inverter capacitors stay charged after isolation. Wait 10 minutes for them to discharge and measure 0 V on the DC bus.

Parts for this procedure:

| Item | H55F | H55V |
|---|---|---|
| Separator element | - | 2906-5490 |

Machines from serial 51200 onwards have the reinforced separator vessel. On these machines

<!-- page 7 -->
Halden Air. SM-H55 rev F. Service manual H55. Page 7.

use separator element 2906-5512 instead of the part in the table above.

1. Remove the scavenge line.
2. Remove the vessel cover bolts in a cross pattern.
3. Lift out the element; do not drop dirt into the vessel.
4. Fit the new element and new gaskets.
5. Tighten the cover to the torque of table 2.3.

## 7 Air intake

### 7.1 Service the inlet valve

Use this procedure when the inlet valve alarm is shown or the machine needs very long to reach the set point. Use the old seal grease.

> WARNING: Switch off and isolate the machine. Lock out and tag out the main isolator with your own lock.
> WARNING: Depressurise the system. The vessel gauge must read 0 bar before you loosen any fitting.

Parts for this procedure:

| Item | H55F | H55V |
|---|---|---|
| Inlet valve service kit | 2901-5490 | 2901-5521 |

1. Remove the air filter housing.
2. Remove the inlet valve (4 flange bolts).
3. Replace the piston, spring and seals from the kit.
4. Refit the valve and tighten to the torque of table 2.3.
5. Check the loading time: the set point must be reached within 30 s.

## 8 Drive

### 8.1 Replace the drive belts (F machines)

Use this procedure on F machines when the motor overload alarm is shown and the belts squeal or slip.

<!-- page 8 -->
Halden Air. SM-H55 rev F. Service manual H55. Page 8.


> WARNING: Switch off and isolate the machine. Lock out and tag out the main isolator with your own lock.

Parts for this procedure:

| Item | H55F | H55V |
|---|---|---|
| Drive belt set (matched) | 1615-5540 | - |

1. Remove the belt guard.
2. Release the tensioner.
3. Replace all belts as a matched set.
4. Set the tension with the gauge, refit the guard, run for 1 hour and check the tension again.

## 9 Air end

### 9.1 Assess air-end bearing condition

Use this procedure when the vibration alarm is shown. Bearing work on the air end is done by Halden Air engineering only.

> WARNING: Switch off and isolate the machine. Lock out and tag out the main isolator with your own lock.
> WARNING: Depressurise the system. The vessel gauge must read 0 bar before you loosen any fitting.

1. Record the vibration readings of the last 7 days.
2. Check the air-end feet for loose bolts (torque of table 2.3).
3. Send the readings to engineering and wait for their decision. Do not order parts.
4. If the vibration is above the trip limit of table 10.1, the machine must stay stopped.

## 10 Limits

### 10.1 Warning and trip limits

| Signal | H55F warning | H55F trip | H55V warning | H55V trip |
|---|---|---|---|---|
| Discharge temperature (C) | 105 | 110 | 103 | 108 |
| Vibration (mm/s) | 4.5 | 7.1 | 4.5 | 6.3 |
| Oil filter pressure drop (bar) | 1.0 | 1.4 | 1.0 | 1.4 |
| Separator pressure drop (bar) | 0.8 | 1.0 | 0.8 | 1.0 |

<!-- page 9 -->
Halden Air. SM-H55 rev F. Service manual H55. Page 9.



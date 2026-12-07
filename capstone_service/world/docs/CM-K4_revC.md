---
doc_id: CM-K4
revision: C
title: Controller manual K4
doc_type: controller_manual
status: current
models: []
variants: []
controllers: [K4]
serial_from: 
serial_to: 
effective: 2024-05-15
---

# Controller manual K4

Document CM-K4, revision C. Applies to all H-series machines (H37, H55, H75; F and V) with the K4 controller (built before serial 40000).

## 1 About the controller

The K4 controller runs the compressor, watches the sensors and stops the machine when a trip limit is reached. It shows the alarm as a code only.

## 2 Alarms and warnings

An alarm (E-code) stops the machine. A warning (A-code) does not stop it but often comes before an alarm. Note the code and the time, then read the readings of the last days before you decide.

## 3 Troubleshooting

Each alarm has its own table: the reading pattern that points to a cause, what to do, and where the procedure is.

### 3.1 E-061 Discharge temperature signal implausible

Alarm E-061 on the K4 controller: discharge temperature signal implausible. The machine stops. Users often report: the temperature display jumps, strange temperature values.

| Code | Alarm | Reading pattern | Likely cause | Action | See |
|---|---|---|---|---|---|
| E-061 | Discharge temperature signal implausible | reading jumps below -30 C or above 200 C between two samples | Discharge temperature sensor faulty | Dispatch technician with part | This manual 4.1 |

### 3.2 E-110 Discharge temperature high

Alarm E-110 on the K4 controller: discharge temperature high. The machine stops. Users often report: the machine runs hot, trips on temperature in warm weather, the temperature creeps up.

| Code | Alarm | Reading pattern | Likely cause | Action | See |
|---|---|---|---|---|---|
| E-110 | Discharge temperature high | ambient temperature above 35 C and a slow rise of the discharge temperature over several days | Oil cooler fins blocked | Remote advice to site staff | Service manual 4.2 |
| E-110 | Discharge temperature high | oil temperature swings by more than 15 C under steady load | Thermostatic valve element stuck | Dispatch technician with part | Service manual 5.2 |
| E-110 | Discharge temperature high | oil level low warning (A-03) before the alarm | Low oil level | Remote advice to site staff | Service manual 5.1 |

### 3.3 E-217 Oil filter differential pressure high

<!-- page 2 -->
Halden Air. CM-K4 rev C. Controller manual K4. Page 2.


Alarm E-217 on the K4 controller: oil filter differential pressure high. The machine stops. Users often report: oil filter warning, filter blocked.

| Code | Alarm | Reading pattern | Likely cause | Action | See |
|---|---|---|---|---|---|
| E-217 | Oil filter differential pressure high | oil filter differential pressure above 1.0 bar | Oil filter element clogged | Dispatch technician with part | Service manual 5.3 |

### 3.4 E-218 Separator differential pressure high

Alarm E-218 on the K4 controller: separator differential pressure high. The machine stops. Users often report: oil in the compressed air, oily air at the outlets, separator warning.

| Code | Alarm | Reading pattern | Likely cause | Action | See |
|---|---|---|---|---|---|
| E-218 | Separator differential pressure high | separator differential pressure above 0.8 bar | Separator element saturated | Dispatch technician with part | Service manual 6.1 (F) / 6.2 (V) |

### 3.5 E-305 Vibration high

Alarm E-305 on the K4 controller: vibration high. The machine stops. Users often report: noise, shaking, grinding from the compressor.

| Code | Alarm | Reading pattern | Likely cause | Action | See |
|---|---|---|---|---|---|
| E-305 | Vibration high | vibration above 4.5 mm/s and rising | Air-end bearing wear | Escalate to engineering | Service manual 9.1 |

### 3.6 E-412 Inlet valve response slow

Alarm E-412 on the K4 controller: inlet valve response slow. The machine stops. Users often report: the machine does not reach its pressure, slow loading.

| Code | Alarm | Reading pattern | Likely cause | Action | See |
|---|---|---|---|---|---|
| E-412 | Inlet valve response slow | discharge pressure stays more than 0.5 bar below the set point while loaded | Inlet valve sticking | Dispatch technician with part | Service manual 7.1 |

### 3.7 E-415 Inverter heat sink temperature high

Alarm E-415 on the K4 controller: inverter heat sink temperature high. The machine stops. Users often report: drive or inverter too hot.

<!-- page 3 -->
Halden Air. CM-K4 rev C. Controller manual K4. Page 3.


| Code | Alarm | Reading pattern | Likely cause | Action | See |
|---|---|---|---|---|---|
| E-415 | Inverter heat sink temperature high | alarm with a normal room temperature | Inverter cooling fan failed | Dispatch technician with part | Service manual 4.3 |

### 3.8 E-520 Motor overload

Alarm E-520 on the K4 controller: motor overload. The machine stops. Users often report: motor trips, belts squeal or slip.

| Code | Alarm | Reading pattern | Likely cause | Action | See |
|---|---|---|---|---|---|
| E-520 | Motor overload | motor current swings by more than 10 percent at full load | Drive belts worn or slipping | Dispatch technician with part | Service manual 8.1 |

### 3.9 When no pattern fits

If no pattern fits, or the readings point to two causes, do not guess: contact Halden Air engineering with the readings of the last 7 days. Codes that are not in this manual are not documented for field service.

## 4 Sensors

### 4.1 Replace the discharge temperature sensor

Use this procedure when the discharge temperature reading jumps to values that cannot be real.

> WARNING: Stop the compressor, open the main isolator and lock out and tag out the supply before you open any panel.
> WARNING: The separator vessel holds pressure after a stop. Vent it through the manual vent valve and check that the gauge reads 0 bar.

Parts for this procedure:

| Item | Part number |
|---|---|
| Discharge temperature sensor (PT1000) | 1089-0400 |

1. Disconnect the sensor plug.
2. Unscrew the sensor from the outlet pipe.
3. Fit the new sensor with thread sealant.
4. Reconnect and compare the reading with a contact thermometer.

<!-- page 4 -->
Halden Air. CM-K4 rev C. Controller manual K4. Page 4.


## 5 Settings

| Setting | Default | Range |
|---|---|---|
| Set point (bar) | 7.5 | 5.5 to 10 |
| Restart after power failure | off | on / off |
| Service interval warning (h) | 4000 | 2000 to 8000 |


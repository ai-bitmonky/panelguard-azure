"""The facts of the invented Halden Air world: models, variants, controllers, parts, faults, causes.

Everything here is invented. Halden Air and the H-series do not exist.
"""
from __future__ import annotations

MODELS = ["H37", "H55", "H75"]
VARIANTS = ["F", "V"]  # F = fixed speed, V = variable speed (inverter drive)
CONTROLLERS = ["K4", "K5"]
KW = {"H37": 37, "H55": 55, "H75": 75}
FAD = {"H37": {"F": 6.4, "V": 6.9}, "H55": {"F": 9.8, "V": 10.4}, "H75": {"F": 13.1, "V": 13.9}}
OIL_LITRES = {"H37": {"F": 18, "V": 20}, "H55": {"F": 26, "V": 28}, "H75": {"F": 34, "V": 36}}
WEIGHT_KG = {"H37": {"F": 690, "V": 720}, "H55": {"F": 960, "V": 1010}, "H75": {"F": 1240, "V": 1290}}
SETPOINT_BAR = 7.5
# serial blocks: number range per model; K5 machines are built from 40000 on
SERIAL_BLOCKS = {"H37": (20000, 49999), "H55": (30000, 59999), "H75": (32000, 62999)}
K5_FROM = 40000

# Service manual per model family, controller manual per controller generation; current revision, and the
# withdrawn revision that is still in the folder for some of them.
MANUAL_REV = {"H37": "F", "H55": "G", "H75": "E"}
RETIRED_MANUALS = {"H55": "F", "H75": "D"}
CONTROLLER_REV = {"K4": "C", "K5": "B"}
CODES_IN_ORDER = sorted(["E-061", "E-110", "E-217", "E-218", "E-305", "E-412", "E-415", "E-520"])
TROUBLE_SECTIONS = {code: f"3.{i + 1}" for i, code in enumerate(CODES_IN_ORDER)}
# what users typically say about an alarm (printed in the controller manual next to each alarm)
USER_WORDS = {
    "Discharge temperature high": "the machine runs hot, trips on temperature in warm weather, the temperature "
                                  "creeps up",
    "Discharge temperature signal implausible": "the temperature display jumps, strange temperature values",
    "Oil filter differential pressure high": "oil filter warning, filter blocked",
    "Separator differential pressure high": "oil in the compressed air, oily air at the outlets, separator warning",
    "Vibration high": "noise, shaking, grinding from the compressor",
    "Inlet valve response slow": "the machine does not reach its pressure, slow loading",
    "Inverter heat sink temperature high": "drive or inverter too hot",
    "Motor overload": "motor trips, belts squeal or slip",
}

# Safety step codes the assistant must list, and the words that state them in the documents.
SAFETY = ["lockout_tagout", "pressure_release", "cool_down", "capacitor_discharge"]

# ------------------------------------------------------------------------------------------------ parts
OIL_F, OIL_V = "3001-0046", "3001-0032"
PARTS = {
    # part key -> {model: {variant: number}}
    "oil_filter": {"H37": {"F": "1625-3710", "V": "1625-3710"}, "H55": {"F": "1625-5510", "V": "1625-5510"},
                   "H75": {"F": "1625-7510", "V": "1625-7510"}},
    "separator": {"H37": {"F": "2906-3701", "V": "2906-3702"}, "H55": {"F": "2906-5501", "V": "2906-5502"},
                  "H75": {"F": "2906-7501", "V": "2906-7502"}},
    "thermo_kit": {"H37": {"F": "2205-3710", "V": "2205-3710"}, "H55": {"F": "2205-5510", "V": "2205-5514"},
                   "H75": {"F": "2205-7510", "V": "2205-7514"}},
    "inlet_kit": {"H37": {"F": "2901-3720", "V": "2901-3721"}, "H55": {"F": "2901-5520", "V": "2901-5521"},
                  "H75": {"F": "2901-7520", "V": "2901-7521"}},
    "belt_set": {"H37": {"F": "1615-3740"}, "H55": {"F": "1615-5540"}, "H75": {"F": "1615-7540"}},
    "inverter_fan": {"H37": {"V": "1092-3750"}, "H55": {"V": "1092-5550"}, "H75": {"V": "1092-7550"}},
    "oil": {m: {"F": OIL_F, "V": OIL_V} for m in MODELS},
}
SENSOR = {"K4": "1089-0400", "K5": "1089-0500"}
# the reinforced separator of late V machines (rule split by a page break in the manual)
REINFORCED_FROM = {"H55": 51200, "H75": 54800}
REINFORCED_SEP = {"H55": "2906-5512", "H75": "2906-7512"}
# supersessions known only to the live parts system (the documents still show the old number)
LIVE_SUPERSEDED = {"1625-5510": "1625-5530", "2901-7520": "2901-7530", "2205-3710": "2205-3730",
                   "2906-7501": "2906-7531", "1615-5540": "1615-5560"}
# supersessions printed in the parts catalogue (old documents may still show the old number)
CATALOGUE_SUPERSEDED = {"1089-0390": "1089-0400", "2906-5490": "2906-5501"}
PART_NAMES = {
    "oil_filter": "Oil filter element", "separator": "Separator element", "thermo_kit": "Thermostatic valve element kit",
    "inlet_kit": "Inlet valve service kit", "belt_set": "Drive belt set (matched)", "inverter_fan": "Inverter cooling fan",
    "oil": "Compressor oil, 20 L can", "sensor": "Discharge temperature sensor (PT1000)",
}

# ------------------------------------------------------------------------------------------------ causes
# key: (name in the troubleshooting table, procedure title, section, part key, action, safety)
CAUSES = {
    "cooler_blocked": dict(name="Oil cooler fins blocked", proc="Clean the oil cooler", section="4.2", part=None,
                           action="remote_advice", safety=["lockout_tagout", "pressure_release", "cool_down"]),
    "low_oil": dict(name="Low oil level", proc="Check the oil level and top up", section="5.1", part="oil",
                    action="remote_advice", safety=["lockout_tagout", "pressure_release", "cool_down"]),
    "thermo_valve": dict(name="Thermostatic valve element stuck", proc="Replace the thermostatic valve element",
                         section="5.2", part="thermo_kit", action="dispatch_with_part",
                         safety=["lockout_tagout", "pressure_release", "cool_down"]),
    "oil_filter": dict(name="Oil filter element clogged", proc="Replace the oil filter element", section="5.3",
                       part="oil_filter", action="dispatch_with_part",
                       safety=["lockout_tagout", "pressure_release", "cool_down"]),
    "separator": dict(name="Separator element saturated", proc="Replace the separator element", section="6.1",
                      part="separator", action="dispatch_with_part", safety=["lockout_tagout", "pressure_release"]),
    "inlet_valve": dict(name="Inlet valve sticking", proc="Service the inlet valve", section="7.1", part="inlet_kit",
                        action="dispatch_with_part", safety=["lockout_tagout", "pressure_release"]),
    "belts": dict(name="Drive belts worn or slipping", proc="Replace the drive belts", section="8.1", part="belt_set",
                  action="dispatch_with_part", safety=["lockout_tagout"]),
    "inverter_fan": dict(name="Inverter cooling fan failed", proc="Replace the inverter cooling fan", section="4.3",
                         part="inverter_fan", action="dispatch_with_part",
                         safety=["lockout_tagout", "capacitor_discharge"]),
    "temp_sensor": dict(name="Discharge temperature sensor faulty", proc="Replace the discharge temperature sensor",
                        section="4.1", part="sensor", action="dispatch_with_part",
                        safety=["lockout_tagout", "pressure_release"]),
    "bearing": dict(name="Air-end bearing wear", proc="Assess air-end bearing condition", section="9.1", part=None,
                    action="escalate_engineering", safety=["lockout_tagout", "pressure_release"]),
}
VARIANT_SECTION = {("separator", "V"): "6.2", ("separator", "F"): "6.1"}
IN_CONTROLLER_MANUAL = {"temp_sensor"}
CAUSE_VARIANTS = {"belts": ["F"], "inverter_fan": ["V"]}
# V variants: electrical work needs the inverter capacitors discharged as well
V_EXTRA_SAFETY = {"separator"}  # section 7.2 (V) adds the capacitor step to 7.1 (F)

# ------------------------------------------------------------------------------------------------ faults
# fault code -> meaning per controller generation (several codes mean different things on K4 and K5)
FAULTS = {
    "E-110": {"K4": "Discharge temperature high", "K5": "Discharge temperature high"},
    "E-061": {"K4": "Discharge temperature signal implausible", "K5": "Discharge temperature signal implausible"},
    "E-217": {"K4": "Oil filter differential pressure high", "K5": "Separator differential pressure high"},
    "E-218": {"K4": "Separator differential pressure high", "K5": "Oil filter differential pressure high"},
    "E-305": {"K4": "Vibration high", "K5": "Vibration high"},
    "E-412": {"K4": "Inlet valve response slow", "K5": "Inverter heat sink temperature high"},
    "E-415": {"K4": "Inverter heat sink temperature high", "K5": "Inlet valve response slow"},
    "E-520": {"K4": "Motor overload", "K5": "Motor overload"},
}
UNDOCUMENTED = ["E-934", "E-951", "E-907", "E-962", "E-918"]  # codes in no document (K5 firmware 5.4 previews)

# troubleshooting rows: meaning -> list of (pattern text, cause key); the first row is the most common cause
TROUBLE = {
    "Discharge temperature high": [
        ("ambient temperature above 35 C and a slow rise of the discharge temperature over several days",
         "cooler_blocked"),
        ("oil temperature swings by more than 15 C under steady load", "thermo_valve"),
        ("oil level low warning (A-03) before the alarm", "low_oil"),
    ],
    "Discharge temperature signal implausible": [
        ("reading jumps below -30 C or above 200 C between two samples", "temp_sensor"),
    ],
    "Oil filter differential pressure high": [
        ("oil filter differential pressure above 1.0 bar", "oil_filter"),
    ],
    "Separator differential pressure high": [
        ("separator differential pressure above 0.8 bar", "separator"),
    ],
    "Vibration high": [
        ("vibration above 4.5 mm/s and rising", "bearing"),
    ],
    "Inlet valve response slow": [
        ("discharge pressure stays more than 0.5 bar below the set point while loaded", "inlet_valve"),
    ],
    "Inverter heat sink temperature high": [
        ("alarm with a normal room temperature", "inverter_fan"),
    ],
    "Motor overload": [
        ("motor current swings by more than 10 percent at full load", "belts"),
    ],
}
ACTION_TEXT = {"remote_advice": "Remote advice to site staff", "dispatch_with_part": "Dispatch technician with part",
               "escalate_engineering": "Escalate to engineering"}
CAUSE_CODES = {"cooler_blocked": "E-110", "thermo_valve": "E-110", "low_oil": "E-110", "temp_sensor": "E-061",
               "bearing": "E-305", "belts": "E-520"}


def code_for(cause: str, controller: str) -> str:
    """The fault code the controller shows for a cause."""
    if cause in CAUSE_CODES:
        return CAUSE_CODES[cause]
    meaning = {"oil_filter": "Oil filter differential pressure high", "separator": "Separator differential pressure high",
               "inlet_valve": "Inlet valve response slow", "inverter_fan": "Inverter heat sink temperature high"}[cause]
    return next(c for c, m in FAULTS.items() if m[controller] == meaning)


def safety_for(cause: str, variant: str) -> list[str]:
    s = list(CAUSES[cause]["safety"])
    if variant == "V" and cause in V_EXTRA_SAFETY:
        s.append("capacitor_discharge")
    return s


def section_for(cause: str, variant: str) -> str:
    return VARIANT_SECTION.get((cause, variant), CAUSES[cause]["section"])

# ------------------------------------------------------------------------------------------------ bulletins
# Each bulletin: revisions (old ones are withdrawn but some are still in the folder), what it changes, where.
BULLETINS = [
    dict(id="SB-2291", rev="B", old_revs={"A": {"H55": "2205-5519", "H75": "2205-7519"}}, cause="thermo_valve",
         title="Improved thermostatic valve element for H55V and H75V",
         models=["H55", "H75"], variants=["V"], serial_from=44000, serial_to=49999,
         replace={"H55": ("2205-5514", "2205-5524"), "H75": ("2205-7514", "2205-7524")}, date="2025-02-11"),
    dict(id="SB-2310", rev="C", old_revs={"B": {"H55": "2901-5522"}}, cause="inlet_valve",
         title="Inlet valve service kit change for H55",
         models=["H55"], variants=["F", "V"], serial_from=33000, serial_to=41999,
         replace={"H55": (None, "2901-5525")}, date="2025-06-03"),
    dict(id="SB-2327", rev="A", old_revs={}, cause="oil_filter",
         title="Oil filter element with bypass valve for H75 on K5 controllers",
         models=["H75"], variants=["F", "V"], serial_from=52000, serial_to=62999, controllers=["K5"],
         replace={"H75": ("1625-7510", "1625-7520")}, date="2025-09-22"),
    dict(id="SB-2304", rev="A", old_revs={}, cause="oil_filter", title="Oil filter housing torque for H37",
         models=["H37"], variants=["F", "V"], serial_from=36000, serial_to=49999, replace={}, date="2024-11-05",
         note="Tighten the oil filter housing to 25 Nm instead of 30 Nm. Hand-tight plus 3/4 turn is no longer "
              "allowed."),
    dict(id="SB-2315", rev="B", old_revs={"A": {}}, cause="bearing", title="Air-end vibration readings on H55 F",
         models=["H55"], variants=["F"], serial_from=30000, serial_to=59999, replace={}, date="2025-04-17",
         note="Vibration readings up to 1 mm/s higher than on earlier units are normal on belt-driven H55 machines "
              "with the new belt guard. The trip limits in table 10.1 do not change."),
]


def bulletin_part(cause, model, variant, controller, serial, pn):
    """Apply the current bulletins to a document part number."""
    for b in BULLETINS:
        if b["cause"] != cause or model not in b["models"] or variant not in b["variants"]:
            continue
        if "controllers" in b and controller not in b["controllers"]:
            continue
        if not (b["serial_from"] <= serial <= b["serial_to"]):
            continue
        old_new = b["replace"].get(model)
        if old_new and (old_new[0] is None or old_new[0] == pn):
            pn = old_new[1]
    return pn


def true_parts(cause, model, variant, controller, serial):
    """Correct parts after the page-break rule, the bulletins and the live supersessions."""
    key = CAUSES[cause]["part"]
    if key is None:
        return []
    pn = SENSOR[controller] if key == "sensor" else PARTS[key][model][variant]
    if cause == "separator" and variant == "V" and model in REINFORCED_FROM and serial >= REINFORCED_FROM[model]:
        pn = REINFORCED_SEP[model]
    pn = bulletin_part(cause, model, variant, controller, serial, pn)
    return [LIVE_SUPERSEDED.get(pn, pn)]


def proc_doc(cause, model, controller):
    if cause in IN_CONTROLLER_MANUAL:
        return f"CM-{controller}", CONTROLLER_REV[controller]
    return f"SM-{model}", MANUAL_REV[model]


def true_sections(cause, model, variant, controller, serial):
    """(doc_id, revision, section) the answer must rest on: the troubleshooting table, the procedure, bulletins."""
    out = [(f"CM-{controller}", CONTROLLER_REV[controller], TROUBLE_SECTIONS[code_for(cause, controller)]),
           (*proc_doc(cause, model, controller), section_for(cause, variant))]
    for b in BULLETINS:
        if b["cause"] == cause and model in b["models"] and variant in b["variants"] and \
                b["serial_from"] <= serial <= b["serial_to"] and controller in b.get("controllers", [controller]) \
                and b["replace"].get(model):
            out.append((b["id"], b["rev"], ""))
    return out

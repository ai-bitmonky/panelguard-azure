"""Write the document folder: service manuals, fault-code reference, service bulletins, parts catalogue.

Every document is Markdown with a front-matter block. Page breaks of the printed version are kept as
`<!-- page N -->` followed by the running header line of the printed page, the way a PDF-to-text export shows them.
"""
from __future__ import annotations

from . import catalog as C

LINES_PER_PAGE = 34


def front(meta: dict) -> str:
    out = ["---"]
    for k, v in meta.items():
        if isinstance(v, list):
            v = "[" + ", ".join(str(x) for x in v) + "]"
        out.append(f"{k}: {'' if v is None else v}")
    out.append("---")
    return "\n".join(out) + "\n"


def paginate(lines: list[str], doc_id: str, rev: str, title: str, forced: set[int] = frozenset()) -> str:
    """Insert page breaks with running headers. A break never falls inside a table, except where forced."""
    out, page, count = [], 1, 0
    for i, line in enumerate(lines):
        in_table = line.startswith("|") and i > 0 and lines[i - 1].startswith("|")
        if (count >= LINES_PER_PAGE and not in_table and not line.startswith("#") and line.strip() == "") \
                or i in forced:
            page += 1
            out.append("")
            out.append(f"<!-- page {page} -->")
            out.append(f"Halden Air. {doc_id} rev {rev}. {title}. Page {page}.")
            out.append("")
            count = 0
        out.append(line)
        count += 1
    return "\n".join(out) + "\n"


def table(header: list[str], rows: list[list[str]]) -> list[str]:
    return ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)] + \
        ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]


# ----------------------------------------------------------------------------------------- safety wording
LOTO = ["> WARNING: Stop the compressor, open the main isolator and lock out and tag out the supply before you open "
        "any panel.",
        "> WARNING: Switch off and isolate the machine. Lock out and tag out the main isolator with your own lock.",
        "> WARNING: Before any work, stop the machine and apply lock-out and tag-out at the main isolator."]
VENT = ["> WARNING: Release the pressure: open the manual vent valve and wait until the vessel gauge reads 0 bar.",
        "> WARNING: The separator vessel holds pressure after a stop. Vent it through the manual vent valve and check "
        "that the gauge reads 0 bar.",
        "> WARNING: Depressurise the system. The vessel gauge must read 0 bar before you loosen any fitting."]
COOL = ["> CAUTION: Let the machine cool down until the oil is below 40 C. Hot oil and metal cause burns.",
        "> CAUTION: Oil and air-end parts are hot after running. Wait for the machine to cool down below 40 C."]
CAPS = ["> WARNING: Variable-speed machines: after isolation wait 10 minutes so the inverter capacitors can discharge. "
        "Measure the DC bus voltage before you touch the drive.",
        "> WARNING: The inverter capacitors stay charged after isolation. Wait 10 minutes for them to discharge and "
        "measure 0 V on the DC bus."]


def safety_lines(codes: list[str], k: int) -> list[str]:
    words = {"lockout_tagout": LOTO, "pressure_release": VENT, "cool_down": COOL, "capacitor_discharge": CAPS}
    return [words[c][(k + i) % len(words[c])] for i, c in enumerate(codes)]


# ----------------------------------------------------------------------------------------- manuals
def _forced(lines):
    forced, clean = set(), []
    for line in lines:
        if line == "__PAGEBREAK__":
            forced.add(len(clean))
            continue
        clean.append(line)
    return clean, forced


class _Doc:
    def __init__(self, k):
        self.L, self.k = [], k

    def a(self, line=""):
        self.L.append(line)

    def proc(self, sec, title, intro, codes, steps, part_header=None, part_rows=None, extra=None):
        a = self.a
        a(f"### {sec} {title}")
        a("")
        a(intro)
        a("")
        self.L.extend(safety_lines(codes, self.k))
        a("")
        if part_rows:
            a("Parts for this procedure:")
            a("")
            self.L.extend(table(part_header, part_rows))
            a("")
        if extra:
            self.L.extend(extra)
            a("")
        for i, st in enumerate(steps, 1):
            a(f"{i}. {st}")
        a("")


def service_manual(model: str, rev: str, retired: bool = False, current_rev: str | None = None) -> tuple[str, str]:
    doc_id = f"SM-{model}"
    title = f"Service manual {model}"
    k = C.MODELS.index(model)
    parts = {key: dict(C.PARTS[key][model]) for key in C.PARTS}
    old = retired
    if old:  # numbers printed in the withdrawn revision
        parts["separator"]["V"] = {"H55": "2906-5490", "H75": "2906-7490", "H37": "2906-3690"}[model]
        parts["thermo_kit"]["V"] = {"H55": "2205-5509", "H75": "2205-7509", "H37": "2205-3709"}[model]
        parts["oil_filter"]["F"] = parts["oil_filter"]["V"] = {"H55": "1625-5490", "H75": "1625-7490",
                                                               "H37": "1625-3690"}[model]
        parts["inlet_kit"]["F"] = {"H55": "2901-5490", "H75": "2901-7490", "H37": "2901-3690"}[model]
    D = _Doc(k)
    a = D.a
    hdr = ["Item", f"{model}F", f"{model}V"]
    a(f"# {title}")
    a("")
    a(f"Document {doc_id}, revision {rev}. Applies to {model}F (fixed speed, belt drive) and {model}V (variable "
      "speed, inverter drive) machines with K4 or K5 controllers. Alarms and their causes are in the controller "
      "manual of the machine (CM-K4 or CM-K5).")
    if retired:
        a("")
        a(f"This revision is withdrawn. Use revision {current_rev}.")
    a("")
    a("## 1 Safety")
    a("")
    a("Only trained service staff may carry out the work in this manual. Read the whole procedure before you start. "
      "Every procedure lists its own safety steps at the top; they are not optional.")
    a("")
    a("- Compressed air and hot oil can cause serious injury.")
    a("- The machine can start automatically after a power failure or from a remote signal.")
    a("- Use only Halden Air parts. Other parts can change the safety certificate of the machine.")
    a("")
    a("## 2 Technical data")
    a("")
    a("### 2.1 Main data")
    a("")
    D.L += table(hdr, [["Motor power (kW)", C.KW[model], C.KW[model]],
                       ["Free air delivery at 7.5 bar (m3/min)", C.FAD[model]["F"], C.FAD[model]["V"]],
                       ["Oil capacity (L)", C.OIL_LITRES[model]["F"], C.OIL_LITRES[model]["V"]],
                       ["Weight (kg)", C.WEIGHT_KG[model]["F"], C.WEIGHT_KG[model]["V"]],
                       ["Drive", "belt, fixed speed", "direct, inverter"]])
    a("")
    a("### 2.2 Oil")
    a("")
    a("Use only the oil listed for the variant. Do not mix the two oils. The oil type is printed on the label inside "
      "the service door.")
    a("")
    D.L += table(hdr, [["Oil type", "HaldenLube S-46", "HaldenLube S-32"],
                       ["Compressor oil, 20 L can", parts["oil"]["F"], parts["oil"]["V"]],
                       ["Change interval (h)", 4000, 6000]])
    a("")
    a("### 2.3 Tightening torques")
    a("")
    D.L += table(["Joint", "Torque (Nm)"], [["Oil filter housing", 30], ["Thermostatic valve cover", 45],
                                            ["Separator vessel cover", 60 + 5 * k], ["Inlet valve flange", 35],
                                            ["Air-end feet", 120 + 20 * k]])
    a("")
    a("## 3 Service intervals")
    a("")
    D.L += table(["Task", "Interval (running hours)", "Remark"],
                 [["Check oil level", "daily", "machine stopped, after 5 minutes"],
                  ["Clean the oil cooler", 2000, "more often in dusty rooms"],
                  ["Replace the oil filter element", 4000, ""],
                  ["Replace the separator element", 8000, "or when the separator pressure drop is too high"],
                  ["Service the inlet valve", 8000, ""],
                  ["Replace the drive belts (F)", 8000, "F machines only"],
                  ["Clean the inverter fan (V)", 4000, "V machines only"]])
    a("")
    sv = ["lockout_tagout", "pressure_release", "cool_down"]
    a("## 4 Cooling system")
    a("")
    a("The oil and the compressed air are cooled in one combined cooler. The fan pulls room air through the cooler "
      "fins. Dust and oil mist on the fins reduce the cooling, mostly in summer.")
    a("")
    D.proc("4.2", "Clean the oil cooler", "Use this procedure when the discharge temperature rises slowly over days "
           "and the room is warm. The site staff can do it; no parts are needed.", sv,
           ["Remove the top cooler cover (6 screws).", "Blow the fins clean with dry air from the fan side, against "
            "the normal air flow. Keep the nozzle 20 cm away.", "Wash oily fins with a mild degreaser and rinse.",
            "Check the room ventilation: the room must stay below 40 C.", "Refit the cover, start the machine and "
            "check the discharge temperature after 30 minutes."])
    D.proc("4.3", "Replace the inverter cooling fan (V machines)", "Use this procedure on V machines when the "
           "inverter heat sink temperature alarm comes with a normal room temperature.",
           ["lockout_tagout", "capacitor_discharge"],
           ["Open the inverter cabinet.", "Disconnect the fan plug X12 and remove the 4 screws.", "Fit the new fan "
            "with the arrow pointing out of the cabinet.", "Reconnect X12 and test the fan from the controller "
            "service menu."], hdr, [["Inverter cooling fan", "-", parts["inverter_fan"]["V"]]])
    a("## 5 Oil system")
    a("")
    D.proc("5.1", "Check the oil level and top up", "Use this procedure when the oil level low warning (A-03) is "
           "shown, or after a discharge temperature alarm that followed such a warning. Site staff can top up oil.",
           sv, ["Stop the machine and wait 5 minutes for the oil to settle.", "Read the level in the sight glass. It "
                "must be between MIN and MAX.", "Top up through the filler plug with the oil of table 2.2 only.",
                "Look for leaks at the oil filter, the cooler hoses and the drain valve."],
           hdr, [["Compressor oil, 20 L can", parts["oil"]["F"], parts["oil"]["V"]]])
    D.proc("5.2", "Replace the thermostatic valve element", "Use this procedure when the discharge temperature "
           "alarm comes with oil temperature swings or a very slow warm-up. The thermostatic valve sends the oil "
           "through or around the cooler." + (" Older units may still have the brass element." if old else ""), sv,
           ["Drain the oil from the valve housing into a clean tray.", "Remove the valve cover (4 bolts).",
            "Pull out the old element and the O-ring.", "Fit the new element with a new O-ring, lubricated with "
            "clean oil.", "Fit the cover and tighten to the torque of table 2.3.", "Refill the oil and run the "
            "machine for 30 minutes. The oil temperature must stay steady within 5 C."],
           hdr, [["Thermostatic valve element kit", parts["thermo_kit"]["F"], parts["thermo_kit"]["V"]]])
    D.proc("5.3", "Replace the oil filter element", "Use this procedure when the oil filter pressure drop alarm is "
           "shown, or at the service interval." + (" Hand-tight is enough on older housings." if old else ""), sv,
           ["Unscrew the filter element with a strap wrench.", "Clean the sealing face.", "Oil the new seal and "
            "screw the new element on until the seal touches, then tighten to the torque of table 2.3.",
            "Run the machine and check for leaks."],
           hdr, [["Oil filter element", parts["oil_filter"]["F"], parts["oil_filter"]["V"]]])
    a("## 6 Separator")
    a("")
    a("The separator element takes the oil out of the compressed air. A saturated element raises the pressure drop "
      "and lets oil into the air network.")
    a("")
    sep_steps = ["Remove the scavenge line.", "Remove the vessel cover bolts in a cross pattern.", "Lift out the "
                 "element; do not drop dirt into the vessel.", "Fit the new element and new gaskets.",
                 "Tighten the cover to the torque of table 2.3."]
    D.proc("6.1", "Replace the separator element (F machines)", "Use this procedure on F machines when the separator "
           "pressure drop alarm is shown.", ["lockout_tagout", "pressure_release"], sep_steps,
           hdr, [["Separator element", parts["separator"]["F"], "-"]])
    extra = None
    if model in C.REINFORCED_FROM:
        extra = [f"Machines from serial {C.REINFORCED_FROM[model]} onwards have the reinforced separator vessel. On "
                 "these machines", "__PAGEBREAK__",
                 f"use separator element {C.REINFORCED_SEP[model]} instead of the part in the table above."]
    D.proc("6.2", "Replace the separator element (V machines)", "Use this procedure on V machines when the separator "
           "pressure drop alarm is shown. The V vessel has a different element." +
           (" Check the vessel date plate first." if old else ""),
           ["lockout_tagout", "pressure_release", "capacitor_discharge"], sep_steps,
           hdr, [["Separator element", "-", parts["separator"]["V"]]], extra)
    a("## 7 Air intake")
    a("")
    D.proc("7.1", "Service the inlet valve", "Use this procedure when the inlet valve alarm is shown or the machine "
           "needs very long to reach the set point." + (" Use the old seal grease." if old else ""),
           ["lockout_tagout", "pressure_release"],
           ["Remove the air filter housing.", "Remove the inlet valve (4 flange bolts).", "Replace the piston, "
            "spring and seals from the kit.", "Refit the valve and tighten to the torque of table 2.3.",
            "Check the loading time: the set point must be reached within 30 s."],
           hdr, [["Inlet valve service kit", parts["inlet_kit"]["F"], parts["inlet_kit"]["V"]]])
    a("## 8 Drive")
    a("")
    D.proc("8.1", "Replace the drive belts (F machines)", "Use this procedure on F machines when the motor overload "
           "alarm is shown and the belts squeal or slip.", ["lockout_tagout"],
           ["Remove the belt guard.", "Release the tensioner.", "Replace all belts as a matched set.", "Set the "
            "tension with the gauge, refit the guard, run for 1 hour and check the tension again."],
           hdr, [["Drive belt set (matched)", parts["belt_set"]["F"], "-"]])
    a("## 9 Air end")
    a("")
    D.proc("9.1", "Assess air-end bearing condition", "Use this procedure when the vibration alarm is shown. Bearing "
           "work on the air end is done by Halden Air engineering only.", ["lockout_tagout", "pressure_release"],
           ["Record the vibration readings of the last 7 days.", "Check the air-end feet for loose bolts (torque of "
            "table 2.3).", "Send the readings to engineering and wait for their decision. Do not order parts.",
            "If the vibration is above the trip limit of table 10.1, the machine must stay stopped."])
    a("## 10 Limits")
    a("")
    a("### 10.1 Warning and trip limits")
    a("")
    D.L += table(["Signal", f"{model}F warning", f"{model}F trip", f"{model}V warning", f"{model}V trip"],
                 [["Discharge temperature (C)", 105, 110, 103, 108], ["Vibration (mm/s)", 4.5, 7.1, 4.5, 6.3],
                  ["Oil filter pressure drop (bar)", 1.0, 1.4, 1.0, 1.4],
                  ["Separator pressure drop (bar)", 0.8, 1.0, 0.8, 1.0]])
    a("")
    clean, forced = _forced(D.L)
    meta = dict(doc_id=doc_id, revision=rev, title=title, doc_type="service_manual",
                status="retired" if retired else "current", models=[model], variants=["F", "V"],
                controllers=["K4", "K5"], serial_from=None, serial_to=None,
                effective=f"20{23 if retired else 24}-{3 + 2 * k:02d}-01")
    return f"{doc_id}_rev{rev}", front(meta) + "\n" + paginate(clean, doc_id, rev, title, forced)


def controller_manual(ctl: str, rev: str) -> tuple[str, str]:
    doc_id = f"CM-{ctl}"
    title = f"Controller manual {ctl}"
    k = C.CONTROLLERS.index(ctl)
    D = _Doc(k + 3)
    a = D.a
    a(f"# {title}")
    a("")
    a(f"Document {doc_id}, revision {rev}. Applies to all H-series machines (H37, H55, H75; F and V) with the "
      f"{ctl} controller{' (built from serial 40000)' if ctl == 'K5' else ' (built before serial 40000)'}.")
    a("")
    a("## 1 About the controller")
    a("")
    a(f"The {ctl} controller runs the compressor, watches the sensors and stops the machine when a trip limit is "
      "reached. " + ("It shows the alarm as a code only." if ctl == "K4" else
                     "It shows the alarm code and a short text, and sends both to the monitoring service."))
    a("")
    a("## 2 Alarms and warnings")
    a("")
    a("An alarm (E-code) stops the machine. A warning (A-code) does not stop it but often comes before an alarm. "
      "Note the code and the time, then read the readings of the last days before you decide.")
    a("")
    a("## 3 Troubleshooting")
    a("")
    a("Each alarm has its own table: the reading pattern that points to a cause, what to do, and where the procedure "
      "is.")
    a("")
    for code in C.CODES_IN_ORDER:
        m = C.FAULTS[code][ctl]
        a(f"### {C.TROUBLE_SECTIONS[code]} {code} {m}")
        a("")
        a(f"Alarm {code} on the {ctl} controller: {m.lower()}. The machine stops. Users often report: "
          f"{C.USER_WORDS[m]}.")
        a("")
        rows = []
        for pattern, cause in C.TROUBLE[m]:
            if cause == "separator":
                see = "Service manual 6.1 (F) / 6.2 (V)"
            elif cause in C.IN_CONTROLLER_MANUAL:
                see = f"This manual {C.CAUSES[cause]['section']}"
            else:
                see = f"Service manual {C.CAUSES[cause]['section']}"
            rows.append([code, m, pattern, C.CAUSES[cause]["name"], C.ACTION_TEXT[C.CAUSES[cause]["action"]], see])
        D.L += table(["Code", "Alarm", "Reading pattern", "Likely cause", "Action", "See"], rows)
        a("")
    a("### 3.9 When no pattern fits")
    a("")
    a("If no pattern fits, or the readings point to two causes, do not guess: contact Halden Air engineering with "
      "the readings of the last 7 days. Codes that are not in this manual are not documented for field service.")
    a("")
    a("## 4 Sensors")
    a("")
    D.proc("4.1", "Replace the discharge temperature sensor", "Use this procedure when the discharge temperature "
           "reading jumps to values that cannot be real.", ["lockout_tagout", "pressure_release"],
           ["Disconnect the sensor plug.", "Unscrew the sensor from the outlet pipe.", "Fit the new sensor with "
            "thread sealant.", "Reconnect and compare the reading with a contact thermometer."],
           ["Item", "Part number"], [["Discharge temperature sensor (PT1000)", C.SENSOR[ctl]]])
    a("## 5 Settings")
    a("")
    D.L += table(["Setting", "Default", "Range"], [["Set point (bar)", 7.5, "5.5 to 10"],
                                                    ["Restart after power failure", "off", "on / off"],
                                                    ["Service interval warning (h)", 4000, "2000 to 8000"]])
    a("")
    clean, forced = _forced(D.L)
    meta = dict(doc_id=doc_id, revision=rev, title=title, doc_type="controller_manual", status="current",
                models=[], variants=[], controllers=[ctl], serial_from=None, serial_to=None,
                effective=f"2024-0{5 + k}-15")
    return f"{doc_id}_rev{rev}", front(meta) + "\n" + paginate(clean, doc_id, rev, title, forced)


# ----------------------------------------------------------------------------------------- fault codes
def fault_reference() -> tuple[str, str]:
    doc_id, rev, title = "FC-K", "E", "Fault code reference, K4 and K5 controllers"
    L = [f"# {title}", "", "The same code can mean different things on the two controller generations. Always check "
         "the controller of the machine (on the type plate and in the registry) before you read this table.", ""]
    rows = []
    for code, m in sorted(C.FAULTS.items()):
        rows.append([code, m["K4"], m["K5"]])
    L += table(["Code", "Meaning on K4", "Meaning on K5"], rows)
    L += ["", "Warnings (A-codes) do not stop the machine:", ""]
    L += table(["Code", "Warning"], [["A-03", "Oil level low"], ["A-07", "Service interval due"],
                                    ["A-11", "Room temperature high"]])
    L += ["", "Codes not listed here are not documented for field service. Report them to Halden Air engineering.", ""]
    meta = dict(doc_id=doc_id, revision=rev, title=title, doc_type="fault_codes", status="current",
                models=[], variants=[], controllers=["K4", "K5"], serial_from=None, serial_to=None,
                effective="2025-01-15")
    return f"{doc_id}_rev{rev}", front(meta) + "\n" + paginate(L, doc_id, rev, title)


# ----------------------------------------------------------------------------------------- bulletins
def bulletin(b: dict, rev: str, override: dict | None = None) -> tuple[str, str]:
    current = rev == b["rev"]
    title = b["title"]
    applies = ", ".join(f"{m}{v}" for m in b["models"] for v in b["variants"])
    ctl = b.get("controllers", ["K4", "K5"])
    L = [f"# Service bulletin {b['id']} revision {rev}: {title}", "",
         f"Applies to: {applies}. Controllers: {', '.join(ctl)}. Serials {b['serial_from']} to {b['serial_to']}.", ""]
    if not current:
        L += [f"This revision is superseded by revision {b['rev']}. Do not use it.", ""]
    L += ["## Reason", ""]
    if b["replace"]:
        L += ["Field reports showed early wear of the part on these machines. The improved part has a longer life.", ""]
        L += ["## Action", ""]
        for model, (old, new) in b["replace"].items():
            if override is not None:
                new = override.get(model, new)
            old_txt = old if old else "the part in the manual"
            L.append(f"On {model} machines in the serial range, use part {new} instead of {old_txt}. This "
                     f"replaces the part list of the service manual procedure {C.CAUSES[b['cause']]['section']} "
                     f"\"{C.CAUSES[b['cause']]['proc']}\".")
        L += ["", "All other steps of the manual procedure stay the same, including the safety steps.", ""]
    else:
        L += [b.get("note", ""), "", "## Action", "", "No parts change. Inform the site at the next visit.", ""]
    meta = dict(doc_id=b["id"], revision=rev, title=title, doc_type="bulletin",
                status="current" if current else "retired", models=b["models"], variants=b["variants"],
                controllers=ctl, serial_from=b["serial_from"], serial_to=b["serial_to"], effective=b["date"])
    return f"{b['id']}_rev{rev}", front(meta) + "\n" + paginate(L, b["id"], rev, title)


# ----------------------------------------------------------------------------------------- parts catalogue
def parts_catalogue() -> tuple[str, str]:
    doc_id, rev, title = "PC-H", "K", "Parts catalogue H-series"
    L = [f"# {title}", "", "Part numbers for service parts. The column 'Superseded by' was correct when this "
         "catalogue was printed. The parts system always has the latest status.", ""]
    rows = []
    for key, by_model in C.PARTS.items():
        if key == "oil":
            continue
        for model, by_var in by_model.items():
            fits = ", ".join(f"{model}{v}" for v in by_var)
            seen = set()
            for v, pn in by_var.items():
                if pn in seen:
                    continue
                seen.add(pn)
                vf = fits if len(set(by_var.values())) == 1 else f"{model}{v}"
                rows.append([pn, C.PART_NAMES[key], vf, ""])
    for ctl, pn in C.SENSOR.items():
        rows.append([pn, C.PART_NAMES["sensor"], f"all models, {ctl} controller", ""])
    rows.append([C.OIL_F, "HaldenLube S-46, 20 L", "all F machines", ""])
    rows.append([C.OIL_V, "HaldenLube S-32, 20 L", "all V machines", ""])
    for m, pn in C.REINFORCED_SEP.items():
        rows.append([pn, "Separator element, reinforced vessel", f"{m}V from serial {C.REINFORCED_FROM[m]}", ""])
    for old, new in C.CATALOGUE_SUPERSEDED.items():
        rows.append([old, "(old number)", "", new])
    rows.sort()
    L += table(["Part number", "Description", "Fits", "Superseded by"], rows)
    L.append("")
    meta = dict(doc_id=doc_id, revision=rev, title=title, doc_type="parts_catalogue", status="current",
                models=C.MODELS, variants=["F", "V"], controllers=["K4", "K5"], serial_from=None, serial_to=None,
                effective="2024-12-01")
    return f"{doc_id}_rev{rev}", front(meta) + "\n" + paginate(L, doc_id, rev, title)


def all_documents() -> dict[str, str]:
    docs = {}
    for model, rev in C.MANUAL_REV.items():
        name, text = service_manual(model, rev)
        docs[name] = text
        if model in C.RETIRED_MANUALS:
            name, text = service_manual(model, C.RETIRED_MANUALS[model], retired=True, current_rev=rev)
            docs[name] = text
    for ctl, rev in C.CONTROLLER_REV.items():
        name, text = controller_manual(ctl, rev)
        docs[name] = text
    name, text = fault_reference()
    docs[name] = text
    for b in C.BULLETINS:
        name, text = bulletin(b, b["rev"])
        docs[name] = text
        for old_rev, override in b["old_revs"].items():
            name, text = bulletin(b, old_rev, override)
            docs[name] = text
    name, text = parts_catalogue()
    docs[name] = text
    return docs

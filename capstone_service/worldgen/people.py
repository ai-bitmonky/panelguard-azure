"""Invented customers, sites, staff and service reports. No real company or person is meant."""
from __future__ import annotations

import random

from . import catalog as C

CUSTOMERS = [
    ("C01", "Quarrow Plastics", "full"), ("C02", "Bellmont Dairy", "basic"), ("C03", "Ravelin Foods", "full"),
    ("C04", "Stannick Glass", "basic"), ("C05", "Corvane Textiles", "full"), ("C06", "Mirefield Print", "basic"),
    ("C07", "Oakhollow Brewing", "full"), ("C08", "Tarrock Metals", "basic"), ("C09", "Vessel Point Marine", "full"),
    ("C10", "Lindqvar Moulding", "basic"),
]
CITIES = ["Pune", "Nashik", "Hosur", "Vadodara", "Coimbatore", "Rajkot", "Ludhiana", "Nagpur", "Mysuru", "Indore"]
DEPOTS = {"Pune": "WEST", "Nashik": "WEST", "Vadodara": "WEST", "Rajkot": "WEST", "Indore": "NORTH",
          "Ludhiana": "NORTH", "Nagpur": "NORTH", "Hosur": "SOUTH", "Coimbatore": "SOUTH", "Mysuru": "SOUTH"}
STAFF = [  # user id, name, role, customer scope ("*" = all customers)
    ("desk.nora", "Nora Pell", "service_desk", "*"), ("desk.sami", "Sami Okoro", "service_desk", "*"),
    ("plan.kofi", "Kofi Mensa", "planner", "*"), ("plan.ida", "Ida Brandt", "planner", "*"),
    ("sup.ines", "Ines Varga", "supervisor", "*"), ("sup.daniel", "Daniel Roux", "supervisor", "*"),
    ("tech.anika", "Anika Rao", "technician", "*"), ("tech.joe", "Joe Pinter", "technician", "*"),
    ("tech.lars", "Lars Hovde", "technician", "*"), ("tech.meera", "Meera Sethi", "technician", "*"),
    ("tech.tomas", "Tomas Vild", "technician", "*"), ("tech.priya", "Priya Kale", "technician", "*"),
    ("assistant", "Service assistant", "assistant", "*"),
]
CONTACT_NAMES = ["R. Iyer", "M. Dsouza", "P. Nair", "S. Gill", "A. Banerjee", "K. Menon", "T. Shah", "V. Pillai",
                 "N. Joshi", "D. Kapoor"]


def contacts():
    return [(f"cust.{cid.lower()}", CONTACT_NAMES[i], "customer", cid) for i, (cid, _n, _c) in enumerate(CUSTOMERS)]


# ------------------------------------------------------------------------------------------------ reports
TECHS = ["tech.anika", "tech.joe", "tech.lars", "tech.meera", "tech.tomas", "tech.priya"]


def _fmt_part(pn, rng):
    return pn if rng.random() < 0.8 else pn.replace("-", "")


def report_text(rng: random.Random, tech: str, m: dict, cause: str, date: str, pn: list[str], readings: str) -> str:
    """One past service report in the writing style of its author."""
    obs, work = readings, work_text(rng, cause)
    part = _fmt_part(pn[0], rng) if pn else ""
    code = C.code_for(cause, m["controller"])
    site = m["site_name"]
    unit = f"{m['model']}{m['variant']}"
    if tech == "tech.anika":
        s = (f"Visit to {site} on {date}. The {unit} (serial {m['serial']}) had stopped with alarm {code}. What I "
             f"saw: {obs}. Work done: {work}" + (f", part {part}." if part else ".") + " Test run of one hour without "
             "problems. Result explained to the site contact.")
    elif tech == "tech.joe":
        s = (f"{code} at {site.split()[0].lower()}. {obs}. {work}" + (f" ({part})" if part else "") +
             f", ran 1h ok. {rng.choice(['jp', 'JP', '-joe'])}")
        if rng.random() < 0.4:
            s = s.replace("the ", "teh ", 1).replace("pressure", "presure", 1)
    elif tech == "tech.lars":
        s = (f"Got the call on {date} from {site}, the {unit} had tripped again. Honestly a classic: {obs}. So I did "
             f"the usual, {work}" + (f", part {part} from the van stock" if part else "") + ". Customer happy, "
             "coffee was good. Told them to keep an eye on it.")
    elif tech == "tech.meera":
        s = (f"Found: {code}, {obs}.\nDone: {work}" + (f", part {part}" if part else "") +
             ".\nNext: check again at the next service.")
    elif tech == "tech.tomas":
        s = (f"- unit {unit} {m['serial']} at {site}\n- code {code}\n- {obs}\n- {work}\n" +
             (f"- part {part}\n" if part else "- no parts\n") + "- test run ok")
    else:
        s = (f"{date}: {site} called about the {m['model']} unit ({code}). {obs[0].upper() + obs[1:]}. {work}" +
             (f" with {part}" if part else "") + ". Some oil on the floor near the drain valve, cleaned it. Asked them "
             "to send the readings if it comes back.")
    return s


READINGS = {
    "cooler_blocked": ["hot room, ~38C, disch temp crept up all week", "plant room like an oven, cooler fins packed "
                       "with fluff", "temps high every afternoon, fins full of dust"],
    "low_oil": ["sight glass below MIN, A-03 on since monday", "lube low, small weep at drain valve",
                "level way down, topped up"],
    "thermo_valve": ["oil temp going up and down ~18C at steady load", "TV element sticking, oil temp hunting",
                     "oil temp all over the place, warm-up very slow"],
    "oil_filter": ["ofdp 1.2 bar", "filter dp high, element black", "oil filter blocked, dp gauge in the red"],
    "separator": ["sep dp 0.9, oil in the lines", "carry-over at the dryer, sep element soaked",
                  "sep dp high, customer complained of oily air"],
    "inlet_valve": ["only 6.8 bar loaded, set 7.5", "slow to load, IV piston sticky", "pressure never reached set "
                    "point, IV seals worn"],
    "belts": ["belts glazed, squeal at start, amps jumping", "belt slip, current hunting", "belts worn shiny"],
    "inverter_fan": ["drive fan dead", "inverter fan seized, cabinet hot", "VSD fan not spinning"],
    "temp_sensor": ["disch temp reading 250 then normal", "PT1000 flaky, reading jumps", "sensor plug corroded, "
                    "reading -40 now and then"],
    "bearing": ["vib ~5 mm/s and climbing, noise at air end", "air end rumbling, vib up", "vibration trend going up, "
                "sent data to engineering"],
}
WORK = {
    "cooler_blocked": ["blew out the cooler", "cleaned cooler fins", "cooler cleaned, told them to ventilate"],
    "low_oil": ["topped up oil", "added oil, fixed the weep", "oil top up"],
    "thermo_valve": ["changed TV element", "new thermostat element fitted", "replaced the TV insert"],
    "oil_filter": ["new oil filter", "filter swapped", "changed oil filter"],
    "separator": ["new sep element", "sep element changed + gaskets", "swapped separator"],
    "inlet_valve": ["IV kit fitted", "rebuilt inlet valve", "IV serviced with kit"],
    "belts": ["new belt set, tensioned", "belts replaced as set", "belts changed"],
    "inverter_fan": ["new drive fan", "fan swapped in VSD cabinet", "replaced inverter fan"],
    "temp_sensor": ["new temp sensor", "sensor replaced", "swapped PT1000"],
    "bearing": ["no work, waiting for engineering", "logged readings for engineering", "checked feet bolts only"],
}


def readings_text(rng, cause):
    return rng.choice(READINGS[cause])


def work_text(rng, cause):
    return rng.choice(WORK[cause])

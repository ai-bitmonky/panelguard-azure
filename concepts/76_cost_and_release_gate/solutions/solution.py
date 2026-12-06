"""Cost minimization and a hard release gate are different goals.

Each candidate procedure (model, class weight, cutoff) is fitted on training and counted on validation.
The release gate must pass first. Only among the procedures that pass does the lower cost decide.
If no procedure passes, the answer is: investigate. Do not hide the failure behind a convenient number.

Run the program:    python starter.py
Check your steps:   python checks.py
"""

# Your prediction, before you write code: which outcome may be released?
# Write one of: "A", "B", "neither"
MY_PREDICTION = ""

# ---- Given numbers -------------------------------------------------------------------
# Two possible validation outcomes (arithmetic examples, not new model results).
OUTCOMES = [
    {"name": "A", "misses": 1, "false_alarms": 4},
    {"name": "B", "misses": 0, "false_alarms": 7},
]
MISS_COST = 5          # cost of one missed crack (FN)
FALSE_ALARM_COST = 1   # cost of one false alarm (FP)
GATE = {"max_misses": 0, "max_false_alarms": 1}  # the release gate: 100% recall AND FP <= 1


# STEP 1 -------------------------------------------------------------------------------
def outcome_cost(misses, false_alarms, miss_cost, false_alarm_cost):
    """Return misses * miss_cost + false_alarms * false_alarm_cost."""
    return misses * miss_cost + false_alarms * false_alarm_cost  # each error type has its own price
# END STEP 1 ---------------------------------------------------------------------------


# STEP 2 -------------------------------------------------------------------------------
def passes_release_gate(outcome, gate):
    """True when misses <= gate["max_misses"] AND false_alarms <= gate["max_false_alarms"]."""
    return outcome["misses"] <= gate["max_misses"] and outcome["false_alarms"] <= gate["max_false_alarms"]
# END STEP 2 ---------------------------------------------------------------------------


# STEP 3 -------------------------------------------------------------------------------
def select_outcome(outcomes, gate, miss_cost, false_alarm_cost):
    """Return the name of the cheapest outcome that passes the gate, or "INVESTIGATE" if none passes."""
    passing = [o for o in outcomes if passes_release_gate(o, gate)]  # the gate comes first
    if not passing:
        return "INVESTIGATE"  # improve evidence or model; do not pick a failing outcome
    best = min(passing, key=lambda o: outcome_cost(o["misses"], o["false_alarms"], miss_cost, false_alarm_cost))
    return best["name"]  # cost decides only among passing outcomes
# END STEP 3 ---------------------------------------------------------------------------


# ---- Given program: uses your three functions ----------------------------------------
def main():
    print(f"Cost rule: a miss costs {MISS_COST}, a false alarm costs {FALSE_ALARM_COST}")
    print(f"Release gate: misses <= {GATE['max_misses']} AND false alarms <= {GATE['max_false_alarms']}")
    print()
    print("outcome  misses  false alarms  cost  gate")
    for o in OUTCOMES:
        cost = outcome_cost(o["misses"], o["false_alarms"], MISS_COST, FALSE_ALARM_COST)  # Step 1
        gate = "pass" if passes_release_gate(o, GATE) else "FAIL"  # Step 2
        print(f"   {o['name']}       {o['misses']}          {o['false_alarms']}        {cost:3}   {gate}")
    cheapest = min(OUTCOMES, key=lambda o: outcome_cost(o["misses"], o["false_alarms"], MISS_COST, FALSE_ALARM_COST))
    decision = select_outcome(OUTCOMES, GATE, MISS_COST, FALSE_ALARM_COST)  # Step 3
    print()
    print(f"Cheapest by cost alone: {cheapest['name']}")
    print(f"Decision (gate first, then cost): {decision}")
    print()
    print(f"Your prediction: {MY_PREDICTION or '(not written)'}")
    print(f"Result: {decision if decision != 'INVESTIGATE' else 'neither (INVESTIGATE)'}")


if __name__ == "__main__":
    try:
        main()
    except NotImplementedError as missing:
        print()
        print(f"Stopped: {missing} is not written yet.")
        print("Write that step, then run:  python checks.py")

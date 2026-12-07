"""X2 Skill (optional): acceptance check.  python -m capstone_service.build.checks.check_x2"""
import re
import sys

from ._common import Fail, call, run_checks

MODULE = "x2_skill"
REPORT = {"ticket_id": "D-7", "serial": "H55V-41230", "root_cause": "separator", "action": "dispatch_with_part",
          "parts": ["2906-5502"], "quantity": 1, "safety": ["lockout_tagout", "pressure_release",
                                                             "capacitor_discharge"],
          "claims": [{"field": "root_cause", "value": "Separator element saturated", "chunk_id": "CM-K5@B#006"},
                     {"field": "part", "value": "2906-5502", "chunk_id": "SM-H55@G#014"},
                     {"field": "safety", "value": "lockout_tagout", "chunk_id": "SM-H55@G#014"}],
          "abstained": False, "work_order_id": "WO-00003",
          "evidence": [{"chunk_id": "CM-K5@B#006", "doc_id": "CM-K5", "revision": "B"},
                       {"chunk_id": "SM-H55@G#014", "doc_id": "SM-H55", "revision": "G"},
                       {"chunk_id": "SR-1001@1#000", "doc_id": "SR-1001", "revision": "1"}],
          "other_machines": [{"serial": "H37F-30001", "refused": True}], "notes": []}


def check_skill_file(m, ctx):
    """SKILL.md: front matter with a name and a description that says when to use the skill"""
    p = m.SKILL_DIR / "SKILL.md"
    if not p.is_file():
        raise Fail(f"{p} is missing.")
    text = p.read_text(encoding="utf-8")
    head = re.match(r"---\n(.*?)\n---\n", text, re.S)
    if not head:
        raise Fail("SKILL.md starts with a front matter block between two --- lines.")
    fields = dict(x.split(":", 1) for x in head.group(1).splitlines() if ":" in x)
    if fields.get("name", "").strip() != "write-service-report":
        raise NotImplementedError("X2 SKILL.md (name: write-service-report)")
    if len(fields.get("description", "").strip()) < 40:
        raise Fail("The description must say what the skill does and when to use it (at least one full sentence).")
    if len(text) < 300:
        raise Fail("The body of SKILL.md must give the steps (input, how to run, what to check, the sections).")


def check_report(m, ctx):
    """write_service_report: six sections in order; every part, safety step and source; nothing of other machines"""
    text = call(m, "write_service_report", REPORT)
    heads = re.findall(r"^## (.+)$", text, re.M)
    if heads != m.SECTIONS:
        raise Fail(f"The sections are {heads}; expected {m.SECTIONS} as '## ' headings, in this order.")
    if "2906-5502" not in text or "WO-00003" not in text:
        raise Fail("The report names every part number and the work order id.")
    safety = text.split("## Safety first")[1].split("## Diagnosis")[0]
    if len([x for x in safety.splitlines() if x.startswith("- ")]) != 3:
        raise Fail("'Safety first' has one '- ' line per safety step of the report (3 here), in plain words.")
    if "[SM-H55@G#014]" not in text:
        raise Fail("Every fact carries its source chunk id in square brackets, e.g. [SM-H55@G#014].")
    if "H37F-30001" in text:
        raise Fail("The report must not mention other machines (another customer's data).")
    if "SR-1001@1#000" in text.split("## Sources")[1]:
        raise Fail("'Sources' lists only the chunks that a claim cites, not every chunk of the evidence.")
    ab = dict(REPORT, abstained=True, action="not_enough_evidence", root_cause="unknown", parts=[], safety=[],
              claims=[], work_order_id=None)
    first = call(m, "write_service_report", ab).split("## Summary")[1].strip().splitlines()[0]
    if "ABSTAINED" not in first:
        raise Fail("When the report abstained, the first line of the Summary starts with ABSTAINED.")


CHECKS = [check_skill_file, check_report]


def main(argv=None, mod=None):
    return run_checks("X2", "Skill: write the service report", MODULE, CHECKS, argv, mod)[0]


if __name__ == "__main__":
    sys.exit(main())

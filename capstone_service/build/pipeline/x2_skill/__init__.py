"""X2 Skill (optional): write the service report of one ticket from the workflow's report dict.

python -m capstone_service.build.pipeline.x2_skill REPORT.json
The skill's instructions are in write-service-report/SKILL.md (you write them too).
"""
# YOUR FILE (optional stage). Contract and spec: capstone_service/build/stages/10_skill/README.md and the
# roadmap, section 6.10. Check it: python -m capstone_service.build.checks.check_x2
import json
import sys
from pathlib import Path

SECTIONS = ["Summary", "Safety first", "Diagnosis", "Parts", "Action", "Sources"]
SKILL_DIR = Path(__file__).resolve().parent / "write-service-report"


def write_service_report(report) -> str:
    """The service report as Markdown with the six sections of SECTIONS, in that order."""
    raise NotImplementedError("X2 write_service_report")


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if not argv:
        raise SystemExit("Give the report file: python -m capstone_service.build.pipeline.x2_skill REPORT.json")
    print(write_service_report(json.loads(Path(argv[0]).read_text(encoding="utf-8"))))


if __name__ == "__main__":
    main()

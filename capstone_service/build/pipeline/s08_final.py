"""S8 Final test and report: run the sealed final tickets ONCE with the chosen settings; fill the results page.

python -m capstone_service.build.pipeline.s08_final --from runs/<name> --i-understand-this-runs-once
"""
# YOUR FILE. Contract and spec: capstone_service/build/stages/08_final/README.md and the roadmap, section 6.8.
# Check it: python -m capstone_service.build.checks.check_s08
import json
import re
import time
from pathlib import Path

from capstone_service.given import StageError, final_cli, load_tickets, open_sealed

from . import s07_evaluate


def final_test(settings, world=None, runs_dir="runs", force=False) -> dict:
    """The one final test. Writes runs/FINAL/ (LOCK first, then result.json, tickets.csv, ...)."""
    raise NotImplementedError("S8 final_test")


def fill_results_page(template_md, values, out_md) -> list[str]:
    """Replace every {{key}} with str(values[key]); returns the keys left unfilled (they stay in the page)."""
    raise NotImplementedError("S8 fill_results_page")


def main(argv=None):
    final_cli(final_test, argv)


if __name__ == "__main__":
    main()

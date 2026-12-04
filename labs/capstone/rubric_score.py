"""Score a team against the capstone rubric (training capability assessment - NOT model accuracy).

Formula:  total % = sum over the 10 areas of  weight_pct x (score / 4),   score in {0, 1, 2, 3, 4}.

Usage:
    python labs/capstone/rubric_score.py                       # prints a blank score sheet
    python labs/capstone/rubric_score.py A1=3 A2=4 A3=2 ...    # scores one team (missing areas count as 0)

Daily feedback uses only the applicable areas. When fewer than 10 areas are given, a second line shows the score over the
given areas only ("APPLICABLE ..."). Bad input (unknown id, score outside 0..4, no "=") prints one error line and exits with 2.
"""
from __future__ import annotations

import csv
import sys
from pathlib import Path

RUBRIC = Path(__file__).resolve().parent / "scoring_rubric.csv"


def load_rubric(path: Path = RUBRIC) -> list[dict]:
    with open(path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        r["weight_pct"] = float(r["weight_pct"])
    return rows


def total_score(scores: dict[str, int], rubric: list[dict] | None = None) -> float:
    """Weighted total in percent. Unknown area ids or scores outside 0..4 raise ValueError."""
    rubric = rubric or load_rubric()
    ids = {r["area_id"] for r in rubric}
    unknown = set(scores) - ids
    if unknown:
        raise ValueError(f"unknown area ids: {sorted(unknown)}")
    for k, v in scores.items():
        if not isinstance(v, int) or isinstance(v, bool) or not 0 <= v <= 4:
            raise ValueError(f"{k}: score must be a whole number 0..4")
    return round(sum(r["weight_pct"] * scores.get(r["area_id"], 0) / 4 for r in rubric), 2)


def main(argv: list[str]) -> None:
    rubric = load_rubric()
    if not argv:
        print("| id | area | weight % | score 0-4 |")
        print("|---|---|---|---|")
        for r in rubric:
            print(f"| {r['area_id']} | {r['evaluation_area']} | {r['weight_pct']:.0f} | |")
        return
    scores: dict[str, int] = {}
    for a in argv:
        key, sep, value = a.partition("=")
        try:
            if not sep:
                raise ValueError(f"{a!r}: write each score as AREA=SCORE, e.g. A1=3")
            try:
                scores[key.strip().upper()] = int(value)
            except ValueError:
                raise ValueError(f"{key}: score must be a whole number 0..4, got {value!r}") from None
            total_score(scores, rubric)          # validates ids and ranges before anything is printed
        except ValueError as exc:
            print(f"error: {exc}", file=sys.stderr)
            raise SystemExit(2) from None
    for r in rubric:
        s = scores.get(r["area_id"], 0)
        print(f"{r['area_id']:4s} {r['evaluation_area']:28s} {r['weight_pct']:5.0f}%  score {s}/4  -> {r['weight_pct'] * s / 4:5.2f}")
    print(f"TOTAL {total_score(scores, rubric):.2f} %  (training capability assessment, not model accuracy)")
    if 0 < len(scores) < len(rubric):
        given = [r for r in rubric if r["area_id"] in scores]
        weight = sum(r["weight_pct"] for r in given)
        part = sum(r["weight_pct"] * scores[r["area_id"]] / 4 for r in given)
        print(f"APPLICABLE {100 * part / weight:.2f} %  over the {len(given)} areas given ({weight:.0f}% of the weight); "
              "use this for daily feedback")


if __name__ == "__main__":
    main(sys.argv[1:])

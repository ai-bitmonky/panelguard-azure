"""Day 2 M4 - evaluation and hypothesis-led improvement (reference solution).

Run:  python labs/day2/m4_evaluation_improvement/solution/experiment_lab.py --change extractor=structured --from baseline
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Optional

from pg_common.world import principal
from pg_rag.assistant import BASELINE_CONFIG, DEFAULT_CONFIG, RagConfig, RagKnowledgeAssistant
from pg_rag.evaluate import ExperimentReport, RunReport, load_split, run_experiment
from pg_rag.verify import SentenceCheck


# ----------------------------------------------------------------------------- lab gap 1
def faithfulness(checks: list[SentenceCheck]) -> Optional[float]:
    """Share of the model's sentences that their cited evidence supports. No sentences -> None (not 0, not 1)."""
    if not checks:
        return None
    return sum(1 for c in checks if c.supported) / len(checks)


# ----------------------------------------------------------------------------- lab gap 2
def diff_runs(before: dict[str, bool], after: dict[str, bool]) -> dict[str, list[str]]:
    """Question id -> correct?  Return {"fixed": wrong->right, "regressed": right->wrong,
    "unchanged_correct": right->right, "unchanged_wrong": wrong->wrong}. Ids keep the order of `before`;
    ids missing from `after` are skipped."""
    out: dict[str, list[str]] = {"fixed": [], "regressed": [], "unchanged_correct": [], "unchanged_wrong": []}
    for qid, b in before.items():
        if qid not in after:
            continue
        a = after[qid]
        out["fixed" if (a and not b) else "regressed" if (b and not a) else "unchanged_correct" if a else "unchanged_wrong"].append(qid)
    return out


# ----------------------------------------------------------------------------- the rest is complete
def failure_taxonomy(rep: RunReport) -> dict[str, list[str]]:
    out: dict[str, list[str]] = {}
    for r in rep.results:
        if r.failure:
            out.setdefault(r.failure, []).append(r.id)
    return dict(sorted(out.items()))


def faithfulness_sample(cfg: RagConfig, n: int = 6) -> list[tuple[str, Optional[float]]]:
    """Recompute faithfulness with YOUR function for the first n dev questions."""
    ka = RagKnowledgeAssistant(cfg, write_index=False)
    out = []
    for q in load_split("dev").questions[:n]:
        run = ka.run(q["question"], principal(q["principal"]), product_family=q.get("product_family"))
        out.append((q["id"], faithfulness(run.verification.sentences) if run.verification else None))
    return out


def _parse_change(items: list[str]) -> dict:
    upd = {}
    for it in items:
        k, _, v = it.partition("=")
        v = v.strip()
        upd[k.strip()] = (v.lower() == "true") if v.lower() in ("true", "false") else (
            int(v) if v.lstrip("-").isdigit() else (float(v) if v.replace(".", "", 1).isdigit() else v))
    return upd


def experiment(change: dict, start: str = "baseline", out_dir: Optional[str] = None) -> tuple[ExperimentReport, dict]:
    base = {"baseline": BASELINE_CONFIG, "selected": DEFAULT_CONFIG}[start]
    changed = RagConfig.model_validate({**base.model_dump(), **change,
                                        "name": f"{base.name}+" + "+".join(f"{k}={v}" for k, v in change.items())})
    rep = run_experiment(base, changed, load_split("dev"), out_dir=out_dir)
    mine = diff_runs({r.id: r.correct for r in rep.baseline.results}, {r.id: r.correct for r in rep.changed.results})
    return rep, mine


def main(argv: Optional[list[str]] = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--change", action="append", default=[], help="field=value (exactly one)")
    ap.add_argument("--from", dest="start", default="baseline", choices=["baseline", "selected"])
    ap.add_argument("--out", default=None)
    args = ap.parse_args(argv)
    change = _parse_change(args.change or ["extractor=structured"])
    rep, mine = experiment(change, args.start, args.out)
    print(rep.to_markdown())
    print("Your diff_runs agrees with pg_rag:", {k: mine[k] for k in ("fixed", "regressed")} ==
          {"fixed": rep.fixed, "regressed": rep.regressed})
    print("Failure taxonomy before:", json.dumps(failure_taxonomy(rep.baseline)))
    print("Failure taxonomy after: ", json.dumps(failure_taxonomy(rep.changed)))
    after_cfg = RagConfig.model_validate(rep.changed.config)
    print("Faithfulness (your function, first 6 dev questions, after):", faithfulness_sample(after_cfg))
    if args.out:
        print(f"Wrote {Path(args.out) / 'experiment.md'} and experiment.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())

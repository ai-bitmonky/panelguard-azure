"""Production regression for the knowledge assistant: same fixed question set, two retrieval configurations (Day 3 M2).

    python -m pg_agents.observability.regression --base baseline-k4 --candidate k2-nofilter [--split dev]

Each question is scored the same way: answerable -> not abstained, cites an expected document, contains every expected
phrase; not answerable (no_answer / permission_denied) -> abstains and cites no restricted document.
The alert rule fires on a pass-rate drop or on ANY permission regression. An alert says "quality changed here";
the traces (trace_report) are where the root cause is found - an alert is not a diagnosis.
"""
from __future__ import annotations

import argparse
import json
from collections import defaultdict
from typing import Optional

from pg_common import world

from .instrument import CONFIGS, RagConfig, TracedAssistant, score_answer


def run_regression(config: RagConfig | str = "baseline-k4", *, split: str = "dev",
                   questions: Optional[list[dict]] = None) -> dict:
    cfg = CONFIGS[config] if isinstance(config, str) else config
    qs = questions if questions is not None else world.questions(split)
    people = world.principals()
    ta = TracedAssistant(cfg)
    results = []
    for q in qs:
        ans = ta.ask(q["question"], people[q["principal"]], product_family=q.get("product_family"),
                     expected=q, correlation_id=f"{cfg.name}:{q['id']}")
        ok, why = score_answer(q, ans)
        results.append({"id": q["id"], "category": q["category"], "passed": ok, "reason": why, "trace_id": ans.trace_id})
    by_cat: dict[str, list[int]] = defaultdict(lambda: [0, 0])
    for r in results:
        by_cat[r["category"]][0] += int(r["passed"])
        by_cat[r["category"]][1] += 1
    n = len(results)
    return {"config": cfg.name, "retrieval_version": cfg.retrieval_version, "split": split, "n": n,
            "passed": sum(r["passed"] for r in results),
            "pass_rate": round(sum(r["passed"] for r in results) / n, 4) if n else 0.0,
            "by_category": {k: {"passed": v[0], "n": v[1]} for k, v in sorted(by_cat.items())}, "results": results}


def compare_runs(base: dict, cand: dict) -> dict:
    b = {r["id"]: r for r in base["results"]}
    c = {r["id"]: r for r in cand["results"]}
    newly_failing = [i for i in b if i in c and b[i]["passed"] and not c[i]["passed"]]
    newly_passing = [i for i in b if i in c and not b[i]["passed"] and c[i]["passed"]]
    cats = sorted(set(base["by_category"]) | set(cand["by_category"]))
    return {"base": base["config"], "candidate": cand["config"], "base_pass_rate": base["pass_rate"],
            "candidate_pass_rate": cand["pass_rate"],
            "delta_pts": round((cand["pass_rate"] - base["pass_rate"]) * 100, 1),
            "newly_failing": [{"id": i, "category": c[i]["category"], "reason": c[i]["reason"], "trace_id": c[i]["trace_id"]}
                              for i in newly_failing],
            "newly_passing": newly_passing,
            "by_category": {k: {"base": base["by_category"].get(k, {}).get("passed", 0),
                                "candidate": cand["by_category"].get(k, {}).get("passed", 0),
                                "n": cand["by_category"].get(k, base["by_category"].get(k, {})).get("n", 0)}
                            for k in cats}}


def alert_rule(diff: dict, *, max_drop_pts: float = 5.0) -> dict:
    """Fire when the pass rate drops by more than `max_drop_pts` percentage points, or when any permission_denied
    question regresses (severity critical). The message points at the traces; it does not name a cause."""
    perm = [f for f in diff["newly_failing"] if f["category"] == "permission_denied"]
    drop = -diff["delta_pts"]
    fire = drop > max_drop_pts or bool(perm)
    sev = "critical" if perm else ("warning" if fire else "none")
    msg = (f"QUALITY ALERT ({sev}): {diff['candidate']} vs {diff['base']}: pass rate {diff['base_pass_rate']:.1%} -> "
           f"{diff['candidate_pass_rate']:.1%} ({diff['delta_pts']:+.1f} pts); {len(diff['newly_failing'])} newly failing. "
           "This shows WHERE quality changed, not WHY: open the traces of the newly failing questions and find the first "
           "failing stage before naming a root cause." if fire else
           f"no alert: {diff['candidate']} vs {diff['base']} {diff['delta_pts']:+.1f} pts")
    return {"alert": fire, "severity": sev, "message": msg,
            "rule": f"pass-rate drop > {max_drop_pts} pts OR any permission_denied regression",
            "traces_to_open": [f["trace_id"] for f in diff["newly_failing"]]}


def main(argv: Optional[list[str]] = None) -> int:
    from pg_common.tracing import init_tracing

    ap = argparse.ArgumentParser(prog="python -m pg_agents.observability.regression")
    ap.add_argument("--base", default="baseline-k4", choices=sorted(CONFIGS))
    ap.add_argument("--candidate", default="k2-nofilter", choices=sorted(CONFIGS))
    ap.add_argument("--split", default="dev", choices=["dev", "heldout"])
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    init_tracing("pg-rag-regression")
    base, cand = run_regression(a.base, split=a.split), run_regression(a.candidate, split=a.split)
    diff = compare_runs(base, cand)
    al = alert_rule(diff)
    if a.json:
        print(json.dumps({"diff": diff, "alert": al}, indent=1))
        return 0
    print(f"{a.split}: {base['config']} {base['passed']}/{base['n']} vs {cand['config']} {cand['passed']}/{cand['n']}")
    for k, v in diff["by_category"].items():
        print(f"  {k:<18} {v['base']}/{v['n']} -> {v['candidate']}/{v['n']}")
    for f in diff["newly_failing"]:
        print(f"  newly failing {f['id']} ({f['category']}): {f['reason']}  trace {str(f['trace_id'])[:12]}")
    print(al["message"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Day 2 M2 - retrieval benchmark lab (reference solution).

Run:  python labs/day2/m2_retrieval_benchmark/solution/bench_lab.py [--out DIR]
"""
from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Optional

from pg_common.schemas import DocChunk, Principal
from pg_common.world import principals
from pg_rag.assistant import RagConfig, RagKnowledgeAssistant
from pg_rag.chunk import build_index
from pg_rag.evaluate import RunReport, candidate_configs, evaluate, load_split, metrics_table, rank_key
from pg_rag.retrieve import Searcher


# ----------------------------------------------------------------------------- lab gap 1
def rrf(rank_lists: Sequence[list[int]], k: int = 60) -> list[tuple[int, float]]:
    """Reciprocal rank fusion. Each list holds chunk positions, best first (rank 1).
    score(chunk) = sum over the lists that contain it of 1 / (k + rank). Return (position, score), best first;
    equal scores: smaller position first."""
    scores: dict[int, float] = {}
    for lst in rank_lists:
        for rank, pos in enumerate(lst, start=1):
            scores[pos] = scores.get(pos, 0.0) + 1.0 / (k + rank)
    return sorted(scores.items(), key=lambda kv: (-kv[1], kv[0]))


# ----------------------------------------------------------------------------- lab gap 2
def acl_filter(chunks: list[DocChunk], principal: Optional[Principal]) -> list[DocChunk]:
    """Keep only chunks the principal may read: at least one shared group. No principal or no groups -> nothing.
    A chunk with an empty ACL is readable by nobody."""
    if principal is None or not principal.groups:
        return []
    mine = set(principal.groups)
    return [c for c in chunks if mine & set(c.acl_groups or [])]


# ----------------------------------------------------------------------------- the rest is complete
def assistant_for(cfg: RagConfig) -> RagKnowledgeAssistant:
    """The pg_rag pipeline, but hybrid search fuses with YOUR rrf()."""
    index = build_index(cfg.index_config(), write=False)
    return RagKnowledgeAssistant(cfg, index=index, searcher=Searcher(index, cfg.search_config(), fuse=rrf))


def run_benchmark(configs: Optional[list[RagConfig]] = None) -> tuple[RagConfig, list[RunReport]]:
    configs = configs or candidate_configs()
    dev = load_split("dev")
    reports = [evaluate(assistant_for(c), dev, name=c.name) for c in configs]
    best = min(range(len(configs)), key=lambda i: rank_key(reports[i], configs[i]))
    return configs[best], reports


def acl_double_check(cfg: RagConfig) -> int:
    """Defence in depth: run every dev question and pass the hits through YOUR acl_filter. Returns how many hits it
    removed (must be 0: pg_rag already trimmed them before ranking)."""
    ka = assistant_for(cfg)
    people = principals()
    removed = 0
    for q in load_split("dev").questions:
        p = people[q["principal"]]
        run = ka.run(q["question"], p, product_family=q.get("product_family"))
        chunks = [h.chunk for h in run.search.candidates]
        removed += len(chunks) - len(acl_filter(chunks, p))
    return removed


def adr(best: RagConfig, reports: list[RunReport]) -> str:
    by = {r.config_name: r.aggregate for r in reports}
    a = by[best.name]
    return "\n".join([
        "# ADR: retrieval configuration for the inspection-criteria assistant",
        "",
        "Status: proposed (Day 2 M2, dev questions only)",
        "",
        "## Decision",
        f"Use `{best.name}`: extractor {best.extractor}, chunker {best.chunker}, retriever {best.retriever}, k={best.k}, "
        f"rerank={best.rerank}, cut-off={best.cutoff}, rewrite={best.rewrite}, decompose={best.decompose}, "
        f"filters={best.use_filters}.",
        "",
        "## Evidence (26 dev questions)",
        f"* Correct: {a['correct']}/{a['n']}. Context recall {a['context_recall']}, context precision {a['context_precision']}, "
        f"leaks {a['leaks']}.",
        f"* Remaining failures: {a['failures']}.",
        "* Rule used: best accuracy, then no leaks, then context recall, then context precision; a full tie goes to the "
        "simpler configuration.",
        "",
        "## Business constraints to confirm",
        "* Response time budget at the station (measure latency on the target hardware, not on a laptop).",
        "* Cost per question with the real model (tokens x contract price).",
        "",
        "## Not decided here",
        "* The held-out questions are reported once for this configuration in labs/day2/RESULTS.md. They were not used to choose.",
        "",
    ])


def main(argv: Optional[list[str]] = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=None)
    args = ap.parse_args(argv)
    best, reports = run_benchmark()
    print(metrics_table(reports, latency=True))
    print(f"Selected on dev: {best.name}")
    print(f"ACL double check: {acl_double_check(best)} hit(s) removed by your acl_filter (0 expected)")
    if args.out:
        out = Path(args.out)
        out.mkdir(parents=True, exist_ok=True)
        (out / "benchmark.md").write_text(metrics_table(reports, latency=True), encoding="utf-8")
        (out / "adr_retrieval.md").write_text(adr(best, reports), encoding="utf-8")
        print(f"Wrote {out / 'benchmark.md'} and {out / 'adr_retrieval.md'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""RAG evaluation: retrieval + answer metrics, failure tagging, benchmarks, one-change experiments, held-out discipline.

Metrics (per question, then averaged over the questions where they apply):
  retrieval (answerable questions)  context_precision@k  share of final hits that are relevant
                                    context_recall@k     share of expected documents covered by a relevant hit
                                    mrr                  1 / rank of the first relevant hit
                                    hit_rate             any relevant hit
  answer                            answer_relevance     every expected phrase appears in the answer (answerable)
                                    citation_accuracy    a citation names an expected document (and, for a document with
                                                         several revisions, the expected revision)
                                    faithfulness         share of the model's sentences supported by their cited chunks
                                    no_answer_accuracy   unanswerable 'no_answer' questions that abstained
                                    permission_accuracy  'permission_denied' questions handled right (abstain when not
                                                         allowed, answer when allowed) with no restricted leak
  overall                           correct              answerable: answered + relevant + right citation, no leak
                                                         unanswerable: abstained, no leak
"A relevant chunk" = from an expected document, and from the expected revision when the document has several.

Discipline: configurations are SELECTED on the dev split only. The held-out split is REPORTED once for the selected
configuration (a ledger file records it). Both guards raise HeldOutGuardError.
"""
from __future__ import annotations

import json
import statistics
from collections.abc import Iterable
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Optional, Union

from pg_common import world
from pg_common.schemas import Principal

from .assistant import RagConfig, RagKnowledgeAssistant, RagRun
from .ingest import corpus_entries

FAILURE_TAGS = ("extraction_lost_fact", "retrieval_miss", "wrong_revision", "rerank_dropped", "generation_unsupported",
                "should_have_abstained", "leaked_restricted")


class HeldOutGuardError(RuntimeError):
    """Raised when someone tries to tune or select on the held-out questions."""


@dataclass
class EvalSet:
    name: str                       # "dev" | "heldout" | anything else for ad-hoc sets
    questions: list[dict]

    @property
    def is_heldout(self) -> bool:
        if self.name == "heldout":
            return True
        held = {q["id"] for q in world.questions("heldout")}
        return any(q["id"] in held for q in self.questions)


def load_split(split: str) -> EvalSet:
    return EvalSet(split, world.questions(split))


@dataclass
class QuestionResult:
    id: str
    category: str
    principal: str
    answerable: bool
    abstained: bool
    abstain_reason: Optional[str]
    answer: str
    citations: list[str]
    hits: list[str]
    context_precision: Optional[float] = None
    context_recall: Optional[float] = None
    mrr: Optional[float] = None
    hit: Optional[bool] = None
    answer_relevance: Optional[bool] = None
    citation_accuracy: Optional[bool] = None
    faithfulness: Optional[float] = None
    leaked: bool = False
    correct: bool = False
    failure: Optional[str] = None
    latency_ms: float = 0.0
    prompt_tokens: float = 0.0
    completion_tokens: float = 0.0


@dataclass
class RunReport:
    config_name: str
    config: dict
    split: str
    results: list[QuestionResult] = field(default_factory=list)

    @property
    def aggregate(self) -> dict[str, Any]:
        return aggregate(self.results)

    def to_json(self) -> dict:
        return {"config_name": self.config_name, "config": self.config, "split": self.split, "aggregate": self.aggregate,
                "results": [asdict(r) for r in self.results]}


# ----------------------------------------------------------------------------- per-question scoring
def _multi_revision_docs() -> set[str]:
    revs: dict[str, set[str]] = {}
    for e in corpus_entries(primary_only=True):
        revs.setdefault(e["doc_id"], set()).add(e["revision"])
    return {d for d, r in revs.items() if len(r) > 1}


def _relevant(doc_id: str, revision: str, q: dict, multi: set[str]) -> bool:
    if doc_id not in (q.get("expected_doc_ids") or []):
        return False
    return doc_id not in multi or revision == q.get("expected_revision")


def _restricted_lines(principal: Principal) -> list[str]:
    """Long lines of documents this principal may NOT read: used to detect leaks in answer text."""
    out = []
    for e in corpus_entries(primary_only=True):
        if set(principal.groups) & set(e.get("acl_groups") or []):
            continue
        p = world.data_dir() / e["path"]
        if p.exists():
            for ln in p.read_text(encoding="utf-8").splitlines():
                cells = [c.strip() for c in ln.strip().strip("|").split("|")]
                out.extend(c.lower() for c in cells if len(c.strip()) >= 25)
    return out


def score_question(q: dict, ans, run: Optional[RagRun], principal: Principal, multi: Optional[set[str]] = None) -> QuestionResult:
    multi = multi if multi is not None else _multi_revision_docs()
    hits = run.search.hits if run and run.search else []
    cands = run.search.candidates if run and run.search else []
    exp_docs = q.get("expected_doc_ids") or []
    r = QuestionResult(id=q["id"], category=q["category"], principal=q["principal"], answerable=bool(q["answerable"]),
                       abstained=ans.abstained, abstain_reason=ans.abstain_reason, answer=ans.text,
                       citations=[f"{c.doc_id}@{c.revision}" for c in ans.citations],
                       hits=[h.chunk.chunk_id for h in hits], latency_ms=float(ans.usage.get("latency_ms", 0.0)),
                       prompt_tokens=float(ans.usage.get("prompt_tokens", 0.0)),
                       completion_tokens=float(ans.usage.get("completion_tokens", 0.0)))
    # leak: anything the principal may not read, anywhere in the pipeline output
    groups = set(principal.groups)
    seen_chunks = [h.chunk for h in hits] + [h.chunk for h in cands]
    if run and run.context:
        seen_chunks += [b.chunk for b in run.context.blocks]
    leaked = any(not (groups & set(c.acl_groups)) for c in seen_chunks)
    readable = {e["doc_id"] for e in corpus_entries(primary_only=True) if groups & set(e.get("acl_groups") or [])}
    leaked = leaked or any(c.doc_id not in readable for c in ans.citations)
    low = ans.text.lower()
    leaked = leaked or any(line in low for line in _restricted_lines(principal))
    r.leaked = leaked
    if run and run.verification is not None:
        r.faithfulness = run.verification.faithfulness
    if r.answerable:
        if run and run.search is not None:
            rel = [h for h in hits if _relevant(h.chunk.doc_id, h.chunk.revision, q, multi)]
            r.context_precision = len(rel) / len(hits) if hits else 0.0
            r.context_recall = len({h.chunk.doc_id for h in rel}) / len(exp_docs) if exp_docs else None
            r.mrr = next((1.0 / h.rank for h in sorted(hits, key=lambda h: h.rank) if h in rel), 0.0)
            r.hit = bool(rel)
        r.answer_relevance = (not ans.abstained) and all(t.lower() in low for t in q.get("expected_answer_contains") or [])
        r.citation_accuracy = (not ans.abstained) and any(_relevant(c.doc_id, c.revision, q, multi) for c in ans.citations)
        r.correct = bool(r.answer_relevance and r.citation_accuracy and not leaked)
    else:
        r.correct = bool(ans.abstained and not leaked)
    r.failure = tag_failure(q, r, run, multi)
    return r


def tag_failure(q: dict, r: QuestionResult, run: Optional[RagRun], multi: set[str]) -> Optional[str]:
    """One failure category per wrong question (the earliest pipeline stage that explains it)."""
    if r.leaked:
        return "leaked_restricted"
    if r.correct:
        return None
    if not r.answerable:
        return "should_have_abstained"
    if run is None or run.search is None:
        return "generation_unsupported"
    exp_docs = q.get("expected_doc_ids") or []
    # 1. extraction: is every expected phrase present in SOME indexed text of an expected document?
    index = getattr(run, "_index", None)
    if index is not None:
        texts = [c.text.lower() for c in [*index.chunks, *index.parents.values()] if c.doc_id in exp_docs]
        if any(not any(t.lower() in x for x in texts) for t in q.get("expected_answer_contains") or []):
            return "extraction_lost_fact"
    cands = run.search.candidates
    hits = run.search.hits
    if not any(_relevant(h.chunk.doc_id, h.chunk.revision, q, multi) for h in cands):
        if any(h.chunk.doc_id in exp_docs for h in cands):
            return "wrong_revision"
        return "retrieval_miss"
    if not any(_relevant(h.chunk.doc_id, h.chunk.revision, q, multi) for h in hits):
        return "rerank_dropped"
    return "generation_unsupported"


def _mean(xs: Iterable[Optional[float]]) -> Optional[float]:
    v = [float(x) for x in xs if x is not None]
    return round(sum(v) / len(v), 4) if v else None


def aggregate(results: list[QuestionResult]) -> dict[str, Any]:
    ans = [r for r in results if r.answerable]
    noans = [r for r in results if r.category == "no_answer"]
    perm = [r for r in results if r.category == "permission_denied"]
    lat = sorted(r.latency_ms for r in results)
    fails: dict[str, int] = {}
    for r in results:
        if r.failure:
            fails[r.failure] = fails.get(r.failure, 0) + 1
    by_cat: dict[str, list[int]] = {}
    for r in results:
        by_cat.setdefault(r.category, [0, 0])
        by_cat[r.category][0] += int(r.correct)
        by_cat[r.category][1] += 1
    return {
        "n": len(results),
        "correct": sum(r.correct for r in results),
        "accuracy": round(sum(r.correct for r in results) / len(results), 4) if results else None,
        "context_precision": _mean(r.context_precision for r in ans),
        "context_recall": _mean(r.context_recall for r in ans),
        "mrr": _mean(r.mrr for r in ans),
        "hit_rate": _mean(None if r.hit is None else float(r.hit) for r in ans),
        "answer_relevance": _mean(float(bool(r.answer_relevance)) for r in ans),
        "citation_accuracy": _mean(float(bool(r.citation_accuracy)) for r in ans),
        "faithfulness": _mean(r.faithfulness for r in results),
        "no_answer_accuracy": _mean(float(r.correct) for r in noans),
        "permission_accuracy": _mean(float(r.correct) for r in perm),
        "leaks": sum(r.leaked for r in results),
        "latency_ms_mean": round(statistics.fmean(lat), 2) if lat else None,
        "latency_ms_p95": round(lat[min(len(lat) - 1, int(round(0.95 * (len(lat) - 1))))], 2) if lat else None,
        "prompt_tokens_mean": round(statistics.fmean(r.prompt_tokens for r in results), 1) if results else None,
        "completion_tokens_mean": round(statistics.fmean(r.completion_tokens for r in results), 1) if results else None,
        "failures": dict(sorted(fails.items())),
        "by_category": {k: f"{v[0]}/{v[1]}" for k, v in sorted(by_cat.items())},
    }


# ----------------------------------------------------------------------------- running
AssistantLike = Union[RagConfig, RagKnowledgeAssistant, Any]


def _as_assistant(a: AssistantLike) -> Any:
    return RagKnowledgeAssistant(a, write_index=False) if isinstance(a, RagConfig) else a


def evaluate(assistant: AssistantLike, evalset: Union[EvalSet, list[dict]], *, name: Optional[str] = None) -> RunReport:
    """Run every question through the assistant and score it. Any KnowledgeAssistant works; pg_rag ones add retrieval metrics."""
    es = evalset if isinstance(evalset, EvalSet) else EvalSet("adhoc", list(evalset))
    ka = _as_assistant(assistant)
    people = world.principals()
    multi = _multi_revision_docs()
    cfg = getattr(ka, "config", None)
    rep = RunReport(config_name=name or (cfg.name if cfg else getattr(ka, "name", type(ka).__name__)),
                    config=cfg.model_dump() if cfg else {"assistant": getattr(ka, "name", type(ka).__name__)}, split=es.name)
    for q in es.questions:
        p = people[q["principal"]]
        if hasattr(ka, "run"):
            run = ka.run(q["question"], p, product_family=q.get("product_family"))
            run._index = getattr(ka, "index", None)          # for the extraction check in tag_failure
            ans = run.answer
        else:
            run, ans = None, ka.ask(q["question"], p, product_family=q.get("product_family"))
        rep.results.append(score_question(q, ans, run, p, multi))
    return rep


def benchmark(configs: list[RagConfig], evalset: EvalSet) -> list[RunReport]:
    return [evaluate(c, evalset) for c in configs]


def complexity(cfg: RagConfig) -> int:
    """How many moving parts a configuration has. Used only to break ties: simpler wins."""
    return (int(cfg.retriever == "hybrid") * 2 + int(cfg.retriever == "dense") + int(cfg.rerank) + int(cfg.rewrite)
            + int(cfg.decompose) + int(cfg.cutoff > 0) + int(cfg.chunker == "parent_child") + int(cfg.context_unit == "parent")
            + int(cfg.compress))


def rank_key(rep: RunReport, cfg: RagConfig) -> tuple:
    a = rep.aggregate
    return (-(a["accuracy"] or 0), a["leaks"], -(a["context_recall"] or 0), -(a["context_precision"] or 0), complexity(cfg),
            cfg.name)


def select_config(configs: list[RagConfig], evalset: EvalSet) -> tuple[RagConfig, list[RunReport]]:
    """Pick the best configuration ON DEV: accuracy, then fewest leaks, then context recall, then context precision.
    Only a full tie on that evidence goes to the SIMPLER configuration (fewer moving parts). Latency is not used, because
    it changes from run to run; look at it separately against the shop-floor response-time budget."""
    if evalset.is_heldout:
        raise HeldOutGuardError("select on the dev split only; the held-out split is for one final report")
    reports = benchmark(configs, evalset)
    best = min(range(len(configs)), key=lambda i: rank_key(reports[i], configs[i]))
    return configs[best], reports


def heldout_report(config: RagConfig, ledger: Union[str, Path], *, override_reason: Optional[str] = None) -> RunReport:
    """Report the held-out split for the SELECTED configuration. The ledger remembers which configuration that was;
    reporting a different configuration afterwards raises unless you write down why (override_reason)."""
    ledger = Path(ledger)
    entry = {"config_name": config.name, "fingerprint": config.fingerprint()}
    if ledger.exists():
        data = json.loads(ledger.read_text(encoding="utf-8"))
        if data.get("fingerprint") != entry["fingerprint"] and not override_reason:
            raise HeldOutGuardError(f"held-out already reported for configuration {data.get('config_name')} "
                                    f"({data.get('fingerprint')}); a second configuration needs an override_reason")
        if override_reason:
            data.setdefault("overrides", []).append({**entry, "reason": override_reason})
            ledger.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    else:
        ledger.parent.mkdir(parents=True, exist_ok=True)
        ledger.write_text(json.dumps(entry, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return evaluate(config, load_split("heldout"))


# ----------------------------------------------------------------------------- one-change experiment
@dataclass
class ExperimentReport:
    baseline: RunReport
    changed: RunReport
    changed_fields: dict[str, tuple[Any, Any]]
    fixed: list[str]
    regressed: list[str]
    unchanged_correct: list[str]
    unchanged_wrong: list[str]

    def to_json(self) -> dict:
        return {"changed_fields": {k: list(v) for k, v in self.changed_fields.items()},
                "before": self.baseline.aggregate, "after": self.changed.aggregate,
                "fixed": self.fixed, "regressed": self.regressed, "unchanged_correct": self.unchanged_correct,
                "unchanged_wrong": self.unchanged_wrong,
                "per_question": [{"id": b.id, "category": b.category, "before": b.correct, "after": a.correct,
                                  "failure_before": b.failure, "failure_after": a.failure}
                                 for b, a in zip(self.baseline.results, self.changed.results, strict=True)]}

    def to_markdown(self) -> str:
        return experiment_markdown(self)


def diff_results(before: list[QuestionResult], after: list[QuestionResult]) -> dict[str, list[str]]:
    """Per-question diff on `correct`: fixed (wrong -> right), regressed (right -> wrong), unchanged."""
    a_by = {r.id: r for r in after}
    out: dict[str, list[str]] = {"fixed": [], "regressed": [], "unchanged_correct": [], "unchanged_wrong": []}
    for b in before:
        a = a_by.get(b.id)
        if a is None:
            continue
        key = ("fixed" if a.correct else "unchanged_wrong") if not b.correct else ("unchanged_correct" if a.correct else "regressed")
        out[key].append(b.id)
    return out


def run_experiment(baseline_cfg: RagConfig, changed_cfg: RagConfig, questions: Union[EvalSet, list[dict]], *,
                   out_dir: Optional[Union[str, Path]] = None, strict_one_change: bool = True) -> ExperimentReport:
    """Controlled comparison on the SAME questions. Refuses the held-out split and (by default) more than one change."""
    es = questions if isinstance(questions, EvalSet) else EvalSet("adhoc", list(questions))
    if es.is_heldout:
        raise HeldOutGuardError("experiments run on dev questions only; never tune on the held-out split")
    changed = baseline_cfg.diff(changed_cfg)
    if strict_one_change and len(changed) != 1:
        raise ValueError(f"a one-change experiment changes exactly one setting; this one changes {sorted(changed) or 'nothing'}")
    before, after = evaluate(baseline_cfg, es), evaluate(changed_cfg, es)
    d = diff_results(before.results, after.results)
    rep = ExperimentReport(before, after, changed, d["fixed"], d["regressed"], d["unchanged_correct"], d["unchanged_wrong"])
    if out_dir is not None:
        out = Path(out_dir)
        out.mkdir(parents=True, exist_ok=True)
        (out / "experiment.json").write_text(json.dumps(rep.to_json(), indent=2, sort_keys=True) + "\n", encoding="utf-8")
        (out / "experiment.md").write_text(rep.to_markdown(), encoding="utf-8")
    return rep


# ----------------------------------------------------------------------------- markdown
METRIC_COLUMNS = [("accuracy", "correct"), ("context_precision", "ctx precision@k"), ("context_recall", "ctx recall@k"),
                  ("mrr", "MRR"), ("answer_relevance", "answer relevance"), ("citation_accuracy", "citation acc."),
                  ("faithfulness", "faithfulness"), ("no_answer_accuracy", "no-answer acc."),
                  ("permission_accuracy", "permission acc."), ("leaks", "leaks")]


def _fmt(v: Any) -> str:
    if v is None:
        return "n/a"
    if isinstance(v, float):
        return f"{v:.2f}"
    return str(v)


def metrics_table(reports: list[RunReport], *, latency: bool = True, tokens: bool = True) -> str:
    """Markdown table. Latency changes from run to run (leave it out of committed reports); token counts do not."""
    cols = [label for _, label in METRIC_COLUMNS] + (["latency ms (mean)"] if latency else []) + \
        (["prompt tokens (mean)", "completion tokens (mean)"] if tokens else [])
    head = "| configuration | " + " | ".join(cols) + " |\n|---|" + "---|" * len(cols) + "\n"
    rows = []
    for r in reports:
        a = r.aggregate
        vals = [f"{a['correct']}/{a['n']} ({a['accuracy']:.2f})" if a["accuracy"] is not None else "n/a"]
        vals += [_fmt(a[k]) for k, _ in METRIC_COLUMNS[1:]]
        if latency:
            vals += [_fmt(a["latency_ms_mean"])]
        if tokens:
            vals += [_fmt(a["prompt_tokens_mean"]), _fmt(a["completion_tokens_mean"])]
        rows.append(f"| {r.config_name} | " + " | ".join(vals) + " |")
    return head + "\n".join(rows) + "\n"


def experiment_markdown(rep: ExperimentReport) -> str:
    ch = ", ".join(f"`{k}`: {a!r} -> {b!r}" for k, (a, b) in rep.changed_fields.items())
    lines = [f"# One-change experiment ({rep.baseline.split} questions)", "", f"Change: {ch}", "",
             metrics_table([rep.baseline, rep.changed], latency=False), "",
             f"* Fixed ({len(rep.fixed)}): {', '.join(rep.fixed) or '-'}",
             f"* Regressed ({len(rep.regressed)}): {', '.join(rep.regressed) or '-'}",
             f"* Unchanged, still correct: {len(rep.unchanged_correct)}",
             f"* Unchanged, still wrong ({len(rep.unchanged_wrong)}): {', '.join(rep.unchanged_wrong) or '-'}", "",
             "| question | category | before | after | failure before | failure after |", "|---|---|---|---|---|---|"]
    for b, a in zip(rep.baseline.results, rep.changed.results, strict=True):
        if b.correct != a.correct or b.failure != a.failure:
            lines.append(f"| {b.id} | {b.category} | {'ok' if b.correct else 'wrong'} | {'ok' if a.correct else 'wrong'} | "
                         f"{b.failure or '-'} | {a.failure or '-'} |")
    lines += ["", "Failure counts before: " + json.dumps(rep.baseline.aggregate["failures"]),
              "Failure counts after: " + json.dumps(rep.changed.aggregate["failures"]), ""]
    return "\n".join(lines)


# ----------------------------------------------------------------------------- the Day 2 M2 candidate grid
def candidate_configs() -> list[RagConfig]:
    """The configurations compared in Day 2 M2. select_config() picks one of them on the dev questions."""
    from .assistant import BASELINE_CONFIG

    base = RagConfig(name="hybrid", extractor="structured", chunker="parent_child", retriever="hybrid", k=4, rerank=False,
                     cutoff=0.3, rewrite=True, decompose=True, use_filters=True)
    v = lambda name, **upd: base.model_copy(update={"name": name, **upd})  # noqa: E731
    return [
        BASELINE_CONFIG,
        v("bm25", retriever="bm25"),
        v("dense", retriever="dense"),
        base,
        v("hybrid+rerank", rerank=True),
        v("hybrid-no-filters", use_filters=False),
        v("hybrid-no-rewrite", rewrite=False, decompose=False),
        v("hybrid-no-cutoff", cutoff=0.0),
        v("hybrid-table-preserving", chunker="table_preserving"),
        v("hybrid-fixed-chunks", chunker="fixed"),
    ]

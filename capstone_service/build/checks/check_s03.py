"""S3 Retrieve: acceptance check.  python -m capstone_service.build.checks.check_s03"""
import sys
import types

import numpy as np

from capstone_service.given import StageError, docs_dir

from ._common import Fail, call, expected, run_checks, sibling

MODULE = "s03_retrieve"


def _chunk(i, **kw):
    c = {"chunk_id": f"C@1#{i:03d}", "doc_id": "C", "revision": "1", "title": f"T{i}", "doc_type": "service_manual",
         "status": "current", "models": [], "variants": [], "controllers": [], "serial_from": None,
         "serial_to": None, "sections": [], "text": f"text {i}"}
    c.update(kw)
    return c


MACHINE = {"serial": "H55V-41230", "model": "H55", "variant": "V", "controller": "K5"}


def check_filter(m, ctx):
    """machine_filter: model, variant, controller and serial range; empty lists mean 'all'"""
    cases = [({}, True, "a chunk without machine metadata applies to every machine"),
             ({"models": ["H37"]}, False, "another model"), ({"models": ["H55", "H75"]}, True, "its model is listed"),
             ({"variants": ["F"]}, False, "another variant"), ({"controllers": ["K4"]}, False, "another controller"),
             ({"serial_from": 41231}, False, "a serial range that starts after the machine"),
             ({"serial_from": 41230, "serial_to": 41230}, True, "a range of exactly this machine's serial number"),
             ({"serial_to": 41229}, False, "a serial range that ends before the machine")]
    for kw, want, what in cases:
        got = call(m, "machine_filter", _chunk(0, **kw), MACHINE)
        if bool(got) != want:
            raise Fail(f"machine_filter gave {got} for {what} ({kw}); expected {want}. The serial number is the part "
                       "after the dash, as a number.")
    if call(m, "machine_filter", _chunk(0, models=["H37"]), None) is not True:
        raise Fail("Without a machine (None), every chunk passes the filter.")


def check_rrf(m, ctx):
    """rrf: 1 / (k + rank) summed over the lists; highest first, ties by position"""
    got = call(m, "rrf", [[5, 2, 9], [2, 7]], 60)
    want = sorted([(2, 1 / 62 + 1 / 61), (5, 1 / 61), (7, 1 / 62), (9, 1 / 63)], key=lambda x: (-x[1], x[0]))
    if [p for p, _ in got] != [p for p, _ in want]:
        raise Fail(f"rrf gave positions {[p for p, _ in got]}, expected {[p for p, _ in want]}. Ranks start at 1.")
    if not np.allclose([s for _, s in got], [s for _, s in want], atol=1e-8):
        raise Fail("rrf scores must be the sum of 1 / (k + rank) over the lists that contain the position.")
    tie = call(m, "rrf", [[4], [3]], 60)
    if [p for p, _ in tie] != [3, 4]:
        raise Fail("Equal rrf scores are ordered by position (smaller first).")


def _fake_index(n=12):
    return types.SimpleNamespace(chunks=[_chunk(i, models=["H55"] if i % 2 else ["H37"]) for i in range(n)])


def _patch(m, vec, kw, rr=None):
    calls = {"vector": [], "bm25": 0, "rerank": []}

    def vector_search(index, query, limit, positions=None):
        calls["vector"].append({"limit": limit, "positions": None if positions is None else list(positions)})
        allowed = set(range(len(index.chunks))) if positions is None else set(positions)
        return [(p, s) for p, s in vec if p in allowed][:limit]

    def bm25_scores(index, query):
        calls["bm25"] += 1
        return np.array(kw, dtype=float)

    def rerank_scores(query, texts):
        calls["rerank"].append(list(texts))
        return rr(texts) if rr else [0.0] * len(texts)

    old = (getattr(m, "vector_search", None), getattr(m, "bm25_scores", None), getattr(m, "rerank_scores", None))
    m.vector_search, m.bm25_scores, m.rerank_scores = vector_search, bm25_scores, rerank_scores
    return calls, old


def _unpatch(m, old):
    m.vector_search, m.bm25_scores, m.rerank_scores = old


VEC = [(3, 0.9), (1, 0.8), (7, 0.8), (0, 0.5), (5, 0.4), (2, 0.3), (9, 0.2), (4, 0.1)]
KW = [0, 2.5, 0, 4.0, 0, 1.0, 0, 3.0, 0, 0.5, 0, 0]


def check_modes(m, ctx):
    """search: vector, keyword (no zero scores) and hybrid (rank fusion); k; ties; output fields"""
    idx = _fake_index()
    calls, old = _patch(m, VEC, KW)
    try:
        hits = call(m, "search", idx, "q", 3, "vector")
        if [h.get("position") for h in hits] != [3, 1, 7]:
            raise Fail(f"vector: positions {[h.get('position') for h in hits]}, expected [3, 1, 7] (highest score "
                       "first; equal scores by position).")
        h = hits[0]
        if h.get("chunk_id") != "C@1#003" or h.get("rank") != 1 or abs(h.get("score", 0) - 0.9) > 1e-9 \
                or h.get("text") != "text 3":
            raise Fail("Every hit is a copy of the chunk dict plus position, score and rank (1 = best).")
        if idx.chunks[3].get("rank") is not None:
            raise Fail("search changed the chunk dicts of the index. Copy the chunk (dict(chunk)) before adding keys.")
        if calls["vector"][0]["limit"] < min(len(idx.chunks), 90):
            raise Fail("Ask vector_search for min(number of chunks, candidates * 3) results and cut to the "
                       "candidates afterwards (Qdrant does not order equal scores by position).")
        kwh = call(m, "search", idx, "q", 10, "keyword")
        if [x["position"] for x in kwh] != [3, 7, 1, 5, 9]:
            raise Fail(f"keyword: positions {[x['position'] for x in kwh]}, expected [3, 7, 1, 5, 9]: BM25 score "
                       "order, and chunks with score 0 are not candidates.")
        hy = call(m, "search", idx, "q", 4, "hybrid")
        vec_list = [p for p, _ in sorted(VEC, key=lambda x: (-x[1], x[0]))]
        kw_list = [3, 7, 1, 5, 9]
        want = [p for p, _ in m.rrf([vec_list, kw_list])][:4]
        if [x["position"] for x in hy] != want:
            raise Fail(f"hybrid: positions {[x['position'] for x in hy]}, expected {want} (rrf of the vector list "
                       "and the keyword list).")
        try:
            m.search(idx, "q", 3, "fuzzy")
        except StageError:
            pass
        except NotImplementedError:
            raise
        except Exception as e:
            raise Fail(f"An unknown mode must raise StageError, not {type(e).__name__}.")
        else:
            raise Fail("An unknown mode was accepted. Raise StageError: use vector, keyword or hybrid.")
    finally:
        _unpatch(m, old)


def check_filter_and_rerank(m, ctx):
    """search with the machine filter (before ranking) and with rerank (re-orders the candidates)"""
    idx = _fake_index()
    calls, old = _patch(m, VEC, KW, rr=lambda texts: [float(t.endswith("5\ntext 5")) for t in texts])
    try:
        hits = call(m, "search", idx, "q", 3, "keyword", MACHINE, True)
        if [x["position"] for x in hits] != [3, 7, 1]:
            raise Fail(f"keyword + filter: {[x['position'] for x in hits]}, expected [3, 7, 1] (only H55 chunks: odd "
                       "positions).")
        call(m, "search", idx, "q", 3, "vector", MACHINE, True)
        pos = calls["vector"][-1]["positions"]
        if pos is None or sorted(pos) != [1, 3, 5, 7, 9, 11]:
            raise Fail("With the filter on, pass the allowed positions to vector_search (filter BEFORE ranking, "
                       "not after).")
        none = call(m, "search", idx, "q", 3, "vector", {"serial": "H75F-40000", "model": "H99", "variant": "F",
                                                         "controller": "K5"}, True)
        if none != []:
            raise Fail("When no chunk passes the filter, search returns [].")
        rr = call(m, "search", idx, "q", 3, "vector", None, False, True)
        if not calls["rerank"]:
            raise Fail("rerank=True must call rerank_scores(query, texts).")
        texts = calls["rerank"][-1]
        if len(texts) != 8 or not texts[0].startswith("T3\n"):
            raise Fail("rerank_scores must get index_text of every first-stage candidate, in first-stage order.")
        if [x["position"] for x in rr] != [5, 3, 1]:
            raise Fail(f"rerank: positions {[x['position'] for x in rr]}, expected [5, 3, 1]: sort by the rerank "
                       "score, equal scores keep the first-stage order.")
    finally:
        _unpatch(m, old)


def check_real(m, ctx):
    """the world (your S1 + S2): search results are exactly the expected ones in every mode"""
    s1, s2 = sibling(m, "s01_ingest"), sibling(m, "s02_index")
    for method in ("fixed", "structure"):
        d = ctx.new_dir(f"s03_{method}")
        call(s2, "build_index", call(s1, "chunk_documents", call(s1, "load_documents", docs_dir(ctx.world)), method), d)
        idx = call(s2, "load_index", d)
        exp = expected("s03_search")
        try:
            for case in exp[method]:
                got = [h["chunk_id"] for h in call(m, "search", idx, case["query"], case["k"], case["mode"],
                                                    case["machine"], case["filter"], case["rerank"])]
                if got != case["want"]:
                    raise Fail(f"{method}, mode {case['mode']}, filter {case['filter']}, rerank {case['rerank']}, "
                               f"query {case['query']!r}: got {got[:4]}..., expected {case['want'][:4]}... Make the "
                               "S1 and S2 checks pass first; then compare ordering, ties and candidates with the spec.")
        finally:
            idx.close()


CHECKS = [check_filter, check_rrf, check_modes, check_filter_and_rerank, check_real]


def main(argv=None, mod=None):
    return run_checks("S3", "Retrieve", MODULE, CHECKS, argv, mod)[0]


if __name__ == "__main__":
    sys.exit(main())

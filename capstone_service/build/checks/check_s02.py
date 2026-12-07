"""S2 Index: acceptance check.  python -m capstone_service.build.checks.check_s02"""
import json
import math
import sys

import numpy as np

from capstone_service.given import StageError, docs_dir, keyword_terms

from ._common import Fail, call, expected, run_checks, sibling

MODULE = "s02_index"
TOY_TEXTS = [
    ("A@1#000", "Oil cooler", "Clean the oil cooler fins with dry air. The room is hot."),
    ("A@1#001", "Oil cooler", "Alarm E-110: discharge temperature high. Check the oil cooler and the room."),
    ("B@2#000", "Separator", "Replace the separator element 2906-5502 on V machines. Release the pressure first."),
    ("B@2#001", "Separator", "Separator pressure drop above 0.8 bar means a saturated element."),
    ("C@1#000", "Report", "E-110 again, hot room, cooler fins full of dust, blew them out."),
    ("D@3#000", "Belts", "Replace the drive belts as a matched set and check the tension after one hour."),
]


def toy_chunks():
    out = []
    for cid, title, text in TOY_TEXTS:
        doc, rest = cid.split("@")
        out.append({"chunk_id": cid, "doc_id": doc, "revision": rest.split("#")[0], "title": title,
                    "doc_type": "service_manual", "status": "current", "models": [], "variants": [],
                    "controllers": [], "serial_from": None, "serial_to": None, "sections": [], "text": text})
    return out


def _built(m, ctx):
    if "toy_index" not in ctx.cache:
        d = ctx.new_dir("s02_index")
        call(m, "build_index", toy_chunks(), d)
        ctx.cache["toy_dir"] = d
        ctx.cache["toy_index"] = call(m, "load_index", d)
    return ctx.cache["toy_index"]


def check_index_text(m, ctx):
    """index_text: the document title, a new line, the chunk text"""
    got = call(m, "index_text", toy_chunks()[0])
    if got != "Oil cooler\nClean the oil cooler fins with dry air. The room is hot.":
        raise Fail(f"index_text gave {got!r}; expected the title, a new line, then the text.")


def check_build(m, ctx):
    """build_index: writes the five files; vectors are unit length; refuses chunks that are not sorted"""
    d = ctx.new_dir("s02_build")
    meta = call(m, "build_index", toy_chunks(), d)
    for f in ("chunks.jsonl", "embedder.npz", "vectors.npy", "bm25.json", "meta.json"):
        if not (d / f).is_file():
            raise Fail(f"build_index did not write {f} into the index folder.")
    if not isinstance(meta, dict) or meta.get("n_chunks") != 6:
        raise Fail("build_index must return meta with n_chunks (6 for the toy chunks), embedder and dim.")
    v = np.load(d / "vectors.npy")
    if v.shape[0] != 6:
        raise Fail(f"vectors.npy has {v.shape[0]} rows; expected one per chunk (6), in chunk order.")
    if not np.allclose(np.linalg.norm(v, axis=1), 1.0, atol=1e-4):
        raise Fail("The vectors must be unit length (embedder.embed already gives that). Did you change them?")
    bm = json.loads((d / "bm25.json").read_text(encoding="utf-8"))
    if not {"n", "avgdl", "df", "doc_len"} <= set(bm):
        raise Fail("bm25.json must hold n, avgdl, df and doc_len.")
    unsorted = list(reversed(toy_chunks()))
    try:
        m.build_index(unsorted, ctx.new_dir("s02_bad"))
    except StageError:
        pass
    except NotImplementedError:
        raise
    except Exception as e:
        raise Fail(f"Chunks that are not sorted must raise StageError, not {type(e).__name__}.")
    else:
        raise Fail("build_index accepted chunks that are not sorted by chunk_id. Positions would not match the "
                   "chunk order: raise StageError.")


def check_load(m, ctx):
    """load_index: the chunks in order, the fitted embedder, BM25 statistics and term counts per chunk"""
    idx = _built(m, ctx)
    if [c["chunk_id"] for c in idx.chunks] != [c[0] for c in TOY_TEXTS]:
        raise Fail("load_index must give the chunks in the order of chunks.jsonl.")
    tf = idx.bm25.get("tf")
    if not isinstance(tf, list) or len(tf) != 6 or tf[0].get("cooler") != 2:
        raise Fail("index.bm25['tf'] must be a list with one dict {term: count} per chunk (count the terms of "
                   "keyword_terms(index_text(chunk))); the first chunk has 'cooler' twice (title and text).")


def _bm25(chunks, query, k1=1.2, b=0.75):
    terms = [keyword_terms(f"{c['title']}\n{c['text']}") for c in chunks]
    n, avgdl = len(chunks), sum(len(t) for t in terms) / len(chunks)
    out = np.zeros(n)
    for q in set(keyword_terms(query)):
        df = sum(q in t for t in terms)
        if not df:
            continue
        idf = math.log(1 + (n - df + 0.5) / (df + 0.5))
        for i, t in enumerate(terms):
            f = t.count(q)
            if f:
                out[i] += idf * f * (k1 + 1) / (f + k1 * (1 - b + b * len(t) / avgdl))
    return out


def check_bm25(m, ctx):
    """bm25_scores: the BM25 formula of the spec (k1 = 1.2, b = 0.75), one score per chunk"""
    idx = _built(m, ctx)
    for q in ("E-110 oil cooler", "separator 2906-5502 pressure", "the of"):
        got = np.asarray(call(m, "bm25_scores", idx, q), dtype=float)
        want = _bm25(toy_chunks(), q)
        if got.shape != want.shape:
            raise Fail(f"bm25_scores must return one score per chunk ({len(want)}), got shape {got.shape}.")
        if not np.allclose(got, want, atol=1e-6):
            if np.allclose(got, want * (1 + 1.2) / 1.2, atol=1e-6) or q == "the of" and got.any():
                raise Fail("Stop words count: use keyword_terms() for the query AND the chunks.")
            raise Fail(f"For {q!r} the scores are {np.round(got, 3).tolist()}, expected {np.round(want, 3).tolist()}."
                       " Check idf = log(1 + (N - df + 0.5) / (df + 0.5)), each query term once, and the length "
                       "normalisation with avgdl.")


def check_vector(m, ctx):
    """vector_search: cosine scores, highest first, ties by position; only the given positions"""
    idx = _built(m, ctx)
    vecs = np.load(ctx.cache["toy_dir"] / "vectors.npy")
    q = "hot room and dusty cooler fins"
    qv = idx.embedder.embed([q])[0]
    s = vecs @ qv
    want = sorted(range(6), key=lambda i: (-round(float(s[i]), 6), i))[:3]
    got = call(m, "vector_search", idx, q, 3)
    if [int(p) for p, _ in got] != want:
        raise Fail(f"vector_search gave positions {[p for p, _ in got]}, expected {want} (cosine = dot product of "
                   "unit vectors, highest first).")
    if not np.allclose([sc for _, sc in got], [s[i] for i in want], atol=1e-4):
        raise Fail("The scores must be the cosine similarities.")
    sub = call(m, "vector_search", idx, q, 6, [1, 3, 5])
    if sorted(int(p) for p, _ in sub) != [1, 3, 5]:
        raise Fail(f"With positions=[1, 3, 5] only those chunks may come back; got {[p for p, _ in sub]}. Use a "
                   "Qdrant filter on the payload field position.")


def check_real(m, ctx):
    """the world's documents (your S1 structure chunks): BM25 and vector results are exactly the expected ones"""
    s1 = sibling(m, "s01_ingest")
    chunks = call(s1, "chunk_documents", call(s1, "load_documents", docs_dir(ctx.world)), "structure")
    d = ctx.new_dir("s02_real")
    call(m, "build_index", chunks, d)
    idx = call(m, "load_index", d)
    ctx.cache["real_index"] = idx
    exp = expected("s02_index")
    if len(idx.chunks) != exp["n_chunks"]:
        raise Fail(f"{len(idx.chunks)} chunks; expected {exp['n_chunks']}. Make the S1 check pass first.")
    for q, want in exp["bm25"].items():
        s = np.asarray(call(m, "bm25_scores", idx, q), dtype=float)
        top = sorted(range(len(s)), key=lambda i: (-round(float(s[i]), 6), i))[:5]
        got = [[i, round(float(s[i]), 4)] for i in top]
        if got != want:
            raise Fail(f"BM25 for {q!r}: top 5 {got}, expected {want} ([position, score]).")
    for q, want in exp["vector"].items():
        got = [[int(p), round(float(sc), 4)] for p, sc in call(m, "vector_search", idx, q, 5)]
        if [g[0] for g in got] != [w[0] for w in want] or not np.allclose([g[1] for g in got],
                                                                          [w[1] for w in want], atol=2e-4):
            raise Fail(f"vector search for {q!r}: {got}, expected {want} ([position, score]). Fit the embedder on "
                       "index_text of ALL chunks in order.")


CHECKS = [check_index_text, check_build, check_load, check_bm25, check_vector, check_real]


def main(argv=None, mod=None):
    return run_checks("S2", "Index", MODULE, CHECKS, argv, mod)[0]


if __name__ == "__main__":
    sys.exit(main())

"""S1 Ingest and chunk: acceptance check.  python -m capstone_service.build.checks.check_s01"""
import hashlib
import json
import sys

from capstone_service.given import StageError, docs_dir

from ._common import Fail, call, expected, make_toy_docs, run_checks, short

MODULE = "s01_ingest"


def _toy(ctx):
    d = ctx.new_dir("s01_docs")
    return make_toy_docs(d)


def check_parse(m, ctx):
    """parse_document: front-matter fields, lists, numbers, empty values, body and path"""
    d = _toy(ctx)
    doc = call(m, "parse_document", d / "reports" / "SR-0001.md")
    if not isinstance(doc, dict):
        raise Fail("parse_document must return a dict.")
    for k, v in {"doc_id": "SR-0001", "revision": "1", "doc_type": "service_report", "status": "current"}.items():
        if doc.get(k) != v:
            raise Fail(f"{k} is {doc.get(k)!r}, expected {v!r} (the value after 'key:' in the front matter, "
                       "without spaces).")
    if doc.get("models") != ["T1"] or doc.get("variants") != ["V"]:
        raise Fail(f"models/variants must be lists: got {doc.get('models')!r} and {doc.get('variants')!r}, "
                   "expected ['T1'] and ['V'] ('[a, b]' becomes a list of strings).")
    if doc.get("serial_from") != 51234 or not isinstance(doc.get("serial_from"), int):
        raise Fail(f"serial_from is {doc.get('serial_from')!r}; it must be the number 51234 (int), not text.")
    sm = call(m, "parse_document", d / "SM-T1_revB.md")
    if sm.get("serial_from") is not None:
        raise Fail(f"An empty serial_from must become None, got {sm.get('serial_from')!r}.")
    if sm.get("models") != ["T1"] or call(m, "parse_document", d / "CM-T4_revC.md").get("models") != []:
        raise Fail("An empty list '[]' must become [] (no empty string inside).")
    body = doc.get("body", "")
    if "---" in body[:5] or "doc_id:" in body:
        raise Fail("body must start AFTER the front matter (the second --- line).")
    if not body.startswith("# Service report SR-0001"):
        raise Fail(f"body must start with the first line after the front matter (blank lines removed); it starts "
                   f"{short(body, 40)!r}.")
    if doc.get("path") != "SR-0001.md":
        raise Fail(f"path is {doc.get('path')!r}; expected the file name 'SR-0001.md'.")
    bad = d / "bad.md"
    bad.write_text("# no front matter\n", encoding="utf-8")
    try:
        m.parse_document(bad)
    except StageError:
        pass
    except NotImplementedError:
        raise
    except Exception as e:
        raise Fail(f"A file without front matter must raise StageError, not {type(e).__name__}.")
    else:
        raise Fail("A file without front matter was accepted. Raise StageError and name the file.")


def check_load(m, ctx):
    """load_documents: every .md file in the folder and its sub-folders, sorted by (doc_id, revision)"""
    d = _toy(ctx)
    docs = call(m, "load_documents", d)
    ids = [(x["doc_id"], x["revision"]) for x in docs]
    want = [("CM-T4", "C"), ("SM-T1", "A"), ("SM-T1", "B"), ("SR-0001", "1")]
    if ("SR-0001", "1") not in ids:
        raise Fail("The report in the sub-folder reports/ is missing. Use Path(docs_dir).rglob('*.md').")
    if ids != want:
        raise Fail(f"Got {ids}; expected {want} (sorted by doc_id, then revision).")
    try:
        m.load_documents(d / "nowhere")
    except StageError:
        pass
    except NotImplementedError:
        raise
    except Exception as e:
        raise Fail(f"A missing folder must raise StageError, not {type(e).__name__}.")
    else:
        raise Fail("A missing folder was accepted. Raise StageError that names the folder to use.")


def check_fixed(m, ctx):
    """chunk_fixed: word windows with overlap, ids, metadata, sections"""
    doc = {"doc_id": "D", "revision": "A", "title": "T", "doc_type": "service_manual", "status": "current",
           "models": ["T1"], "variants": [], "controllers": [], "serial_from": None, "serial_to": None,
           "body": " ".join(f"w{i}" for i in range(23)).replace("w5", "### 5.2 Title", 1)}
    words = doc["body"].split()  # 25 words: windows start at 0, 7, 14, 21
    chunks = call(m, "chunk_fixed", doc, 10, 3)
    want = [" ".join(words[a:a + 10]) for a in (0, 7, 14, 21)]
    got = [c.get("text") for c in chunks]
    if len(got) == 3:
        raise Fail("The last words are missing: keep making windows until a window reaches the last word.")
    if len(got) == 5:
        raise Fail("One window too many: stop when a window already reaches the last word (start + size >= number "
                   "of words).")
    if got != want:
        raise Fail(f"Windows are {[short(g, 30) for g in got]}; expected {[short(w, 30) for w in want]} "
                   "(size 10, step size - overlap = 7, words joined with one space).")
    ids = [c.get("chunk_id") for c in chunks]
    if ids != ["D@A#000", "D@A#001", "D@A#002", "D@A#003"]:
        raise Fail(f"chunk ids are {ids}; expected D@A#000 to D@A#003 (doc_id@revision#nnn, numbered from 000).")
    c0 = chunks[0]
    for k in ("doc_id", "revision", "title", "doc_type", "status", "models", "variants", "controllers",
              "serial_from", "serial_to"):
        if c0.get(k) != doc[k]:
            raise Fail(f"Every chunk must carry the document's {k} ({doc[k]!r}); got {c0.get(k)!r}.")
    if "5.2" not in (chunks[0].get("sections") or []):
        raise Fail(f"sections of the first chunk is {chunks[0].get('sections')!r}; it holds the heading 5.2.")
    if chunks[1].get("sections", [None])[:1] != ["5.2"]:
        raise Fail(f"sections of the second chunk is {chunks[1].get('sections')!r}; it starts inside section 5.2, "
                   "so its list starts with '5.2'.")


def check_clean(m, ctx):
    """clean_lines: page-break markers and running headers removed; a broken sentence joins again"""
    body = ("Line one.\nOn these machines\n\n<!-- page 3 -->\nHalden Air. SM-T1 rev B. Service manual T1. Page 3.\n\n"
            "use part 2222-0009 instead.\n")
    lines = call(m, "clean_lines", body)
    text = "\n".join(lines)
    if "<!-- page" in text:
        raise Fail("The page-break marker '<!-- page N -->' is still in the text.")
    if "Halden Air. SM-T1" in text:
        raise Fail("The running header line after the page break ('Halden Air. ... Page N.') is still in the text.")
    if "On these machines\n\nuse part" not in text:
        raise Fail(f"The sentence broken by the page must join again with ONE blank line between the parts; got "
                   f"{text!r}.")


def check_structure(m, ctx):
    """chunk_structure: one chunk per section, short sections joined, long tables split by row groups"""
    d = _toy(ctx)
    doc = call(m, "parse_document", d / "SM-T1_revB.md")
    chunks = call(m, "chunk_structure", doc)
    texts = [c.get("text", "") for c in chunks]
    if any("<!-- page" in t for t in texts):
        raise Fail("A structure chunk still holds a page-break marker: use clean_lines first.")
    sec = [c.get("sections") for c in chunks]
    want = [["1"], ["2.1"], ["5.2"]]
    if sec != want:
        raise Fail(f"sections per chunk are {sec}; expected {want}: the title part (2 words) joined to section 1, "
                   "'## 2 Data' (no words below it) joined to 2.1, and '## 5 Oil system' joined to 5.2.")
    if not texts[0].startswith("# Service manual T1") or "## 1 Safety" not in texts[0]:
        raise Fail("A part with fewer than 12 words below its heading is joined to the NEXT section (its heading "
                   f"stays at the top). The first chunk starts {short(texts[0], 40)!r}.")
    if not texts[1].startswith("## 2 Data") or "### 2.1 Oil" not in texts[1]:
        raise Fail("A section with fewer than 12 words below its heading is joined to the NEXT section (the "
                   f"heading stays at the top). Chunk 2 starts {short(texts[1], 40)!r}.")
    if "On these machines\n\nuse valve element 2222-0009" not in texts[2]:
        raise Fail("In section 5.2 the rule broken by the page must be one piece of text again.")
    if [c.get("chunk_id") for c in chunks] != [f"SM-T1@B#{i:03d}" for i in range(3)]:
        raise Fail("chunk ids must be doc_id@revision#nnn, numbered from 000 in order.")
    cm = call(m, "parse_document", d / "CM-T4_revC.md")
    parts = call(m, "chunk_structure", cm, 30)
    tables = [c["text"] for c in parts if "| Code |" in c["text"]]
    if len(tables) < 2:
        raise Fail("With max_words=30 the long table of CM-T4 must be split into several chunks.")
    for t in tables[1:]:
        if not t.startswith("### 3.1"):
            raise Fail("Every further part of a split table starts with the section heading line (### 3.1 ...).")
        if t.count("| Code |") != 1:
            raise Fail("Every part of a split table repeats the table header (the | Code | line and the |---| line).")
    first = tables[0]
    if first.count("| E-100 |") == 1:
        raise Fail("The two rows of E-100 were split apart. Rows that share the first cell stay in one chunk.")


def check_documents(m, ctx):
    """chunk_documents and write_chunks: all chunks sorted by chunk_id; one JSON object per line"""
    d = _toy(ctx)
    docs = call(m, "load_documents", d)
    ch = call(m, "chunk_documents", list(reversed(docs)), "structure")
    ids = [c["chunk_id"] for c in ch]
    if ids != sorted(ids):
        raise Fail("chunk_documents must return the chunks sorted by chunk_id (whatever the order of the documents).")
    try:
        m.chunk_documents(docs, "pages")
    except StageError:
        pass
    except NotImplementedError:
        raise
    except Exception as e:
        raise Fail(f"An unknown method must raise StageError, not {type(e).__name__}.")
    else:
        raise Fail("An unknown method ('pages') was accepted. Raise StageError: use fixed or structure.")
    out = ctx.tmp / "out" / "chunks.jsonl"
    call(m, "write_chunks", ch, out)
    lines = out.read_text(encoding="utf-8").splitlines()
    if len(lines) != len(ch) or json.loads(lines[0])["chunk_id"] != ch[0]["chunk_id"]:
        raise Fail("write_chunks must write one JSON object per chunk, one per line, in order (create the folder).")


def _fingerprint(chunks):
    return [[c["chunk_id"], hashlib.sha1(c["text"].encode("utf-8")).hexdigest()[:12], c.get("sections", [])]
            for c in chunks]


def _real(m, ctx, method):
    docs = call(m, "load_documents", docs_dir(ctx.world))
    got = _fingerprint(call(m, "chunk_documents", docs, method))
    exp = expected("s01_chunks")[method]
    if len(got) != len(exp):
        raise Fail(f"{method}: {len(got)} chunks from the world's documents; expected {len(exp)}. Compare your rules "
                   "with the spec (window step, last window; joining short sections; splitting tables).")
    for g, e in zip(got, exp):
        if g[0] != e[0] or g[1] != e[1]:
            raise Fail(f"{method}: chunk {g[0]} differs from the expected chunk {e[0]} (expected text starting "
                       f"{e[3]!r}). The first difference is here; run your chunker on that document and compare with "
                       "the spec.")
        if g[2] != e[2]:
            raise Fail(f"{method}: chunk {g[0]} has sections {g[2]}, expected {e[2]}.")


def check_real_fixed(m, ctx):
    """the world's documents: your fixed chunks are exactly the expected ones"""
    _real(m, ctx, "fixed")


def check_real_structure(m, ctx):
    """the world's documents: your structure chunks are exactly the expected ones"""
    _real(m, ctx, "structure")


CHECKS = [check_parse, check_load, check_fixed, check_clean, check_structure, check_documents, check_real_fixed,
          check_real_structure]


def main(argv=None, mod=None):
    return run_checks("S1", "Ingest and chunk", MODULE, CHECKS, argv, mod)[0]


if __name__ == "__main__":
    sys.exit(main())

"""Build a PDF next to every Markdown document in the repository (README.md -> README.pdf).

    python scripts/build_pdfs.py                     # build the PDFs whose Markdown changed since the last build
    python scripts/build_pdfs.py --all               # rebuild every PDF
    python scripts/build_pdfs.py docs/runbooks       # only the Markdown files under these paths
    python scripts/build_pdfs.py --list              # print the Markdown files that get a PDF, build nothing
    python scripts/build_pdfs.py --check             # exit code 1 if a PDF is missing or older than its Markdown

How it works:
    Step 1. markdown-it-py turns the Markdown into HTML (GitHub-style tables and heading ids; Pygments colours code).
    Step 2. Google Chrome or Chromium, driven by Playwright, prints the HTML to an A4 PDF. The header shows the
            document title and the file path; the footer shows "Page N of M".
    Step 3. pypdf writes the title and the SHA-256 of the Markdown into the PDF metadata. A later run skips every PDF
            whose Markdown has not changed, so the PDFs in git change only when their Markdown changes.

Links: a link to a heading in the same document stays a link inside the PDF. A link to another file in the repository
becomes a link to that file on GitHub (`--base-url`), because a relative link inside a PDF does not work in most
PDF viewers. Mermaid diagrams are drawn when mermaid.min.js is available (`--mermaid-js`, the environment variable
PG_MERMAID_JS, or `npm install mermaid` in this folder); otherwise the diagram source is printed as code.

Not converted (listed by --list): the documents of the synthetic reference world (`data/world/corpus/`,
`scripts/world_src/`), because they are lab input data and `data/world/corpus/IC-EL-001_revC.pdf` is a lab file
with the same base name, and the generated lab outputs under `labs/day4/*/out/`, which change on every lab run.

Needs (maintainers only, not participants): pip install markdown-it-py pygments playwright pypdf, and Google Chrome
or Chromium (`python -m playwright install chromium` downloads one). Runs on Windows, macOS and Linux.
"""
from __future__ import annotations

import argparse
import hashlib
import html
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path, PurePosixPath
from urllib.parse import quote, unquote, urlsplit

REPO = Path(__file__).resolve().parent.parent
DEFAULT_BASE_URL = "https://github.com/ai-bitmonky/panelguard-azure/blob/main"
STYLE_VERSION = "7"  # change when the CSS or templates change, so --all is not needed to restyle every PDF
EXCLUDE = [
    re.compile(r"^data/world/corpus/"),
    re.compile(r"^scripts/world_src/"),
    re.compile(r"^labs/day4/[^/]+/out/"),
]
META_HASH = "/PGSourceSHA256"

CSS = r"""
@page { size: A4; margin: 20mm 15mm 18mm 15mm; }
html { font-size: 10pt; }
body { font-family: "Inter", "Segoe UI", "Helvetica Neue", Arial, sans-serif; color: #1f2328; line-height: 1.45;
       -webkit-print-color-adjust: exact; print-color-adjust: exact; margin: 0; }
h1, h2, h3, h4 { line-height: 1.25; margin: 1.1em 0 0.45em; break-after: avoid; page-break-after: avoid; }
h1 { font-size: 19pt; border-bottom: 2px solid #0b5cad; padding-bottom: 4px; margin-top: 0; }
h2 { font-size: 14pt; border-bottom: 1px solid #d0d7de; padding-bottom: 2px; }
h3 { font-size: 11.5pt; }
h4 { font-size: 10.5pt; }
p, li { orphans: 3; widows: 3; }
a { color: #0b5cad; text-decoration: none; }
ul, ol { padding-left: 1.4em; }
li { margin: 0.15em 0; }
blockquote { margin: 0.6em 0; padding: 0.3em 0.9em; border-left: 4px solid #0b5cad; background: #f2f7fc; color: #1f2328; }
hr { border: 0; border-top: 1px solid #d0d7de; margin: 1.2em 0; }
code { font-family: "DejaVu Sans Mono", Consolas, "SF Mono", Menlo, monospace; font-size: 0.86em;
       background: #f3f4f6; padding: 0.05em 0.3em; border-radius: 3px; overflow-wrap: anywhere; }
pre { background: #f6f8fa; border: 1px solid #d0d7de; border-radius: 4px; padding: 7px 9px; margin: 0.6em 0;
      white-space: pre-wrap; overflow-wrap: anywhere; word-break: break-word; font-size: 8.3pt; line-height: 1.35;
      break-inside: avoid; }
pre code { background: none; padding: 0; font-size: inherit; overflow-wrap: anywhere; }
table { border-collapse: collapse; width: 100%; margin: 0.6em 0; font-size: 8.4pt; line-height: 1.3; }
thead { display: table-header-group; }
tr { break-inside: avoid; page-break-inside: avoid; }
th, td { border: 1px solid #d0d7de; padding: 3px 5px; vertical-align: top; text-align: left;
         overflow-wrap: break-word; word-break: normal; hyphens: manual; }
th { background: #eaf1f8; font-weight: 600; }
tr:nth-child(even) td { background: #fafbfc; }
td code, th code { font-size: 0.92em; overflow-wrap: break-word; word-break: normal; }
table.wide { font-size: 7.4pt; }
img, svg { max-width: 100%; }
.mermaid { text-align: center; margin: 0.8em 0; break-inside: avoid; }
.mermaid svg { max-height: 230mm; }
.nb { white-space: nowrap; }
.src-note { color: #57606a; font-size: 8pt; margin-top: -0.3em; }
"""

HEADER = """<div style="font-family: Inter, Arial, sans-serif; font-size: 7.5px; color: #57606a; width: 100%;
 margin: 0 15mm; display: flex; justify-content: space-between; border-bottom: 0.5px solid #d0d7de; padding-bottom: 2px;">
 <span>{title}</span><span>{path}</span></div>"""
FOOTER = """<div style="font-family: Inter, Arial, sans-serif; font-size: 7.5px; color: #57606a; width: 100%;
 margin: 0 15mm; text-align: center;">Page <span class="pageNumber"></span> of <span class="totalPages"></span></div>"""


# --------------------------------------------------------------------------------------------------------------------
# Which files
# --------------------------------------------------------------------------------------------------------------------
def is_excluded(rel: str) -> bool:
    return any(p.search(rel) for p in EXCLUDE)


def markdown_files(paths: list[str] | None = None) -> list[str]:
    """Repository-relative POSIX paths of the Markdown files to convert (tracked or new, never git-ignored)."""
    try:
        out = subprocess.run(["git", "ls-files", "-co", "--exclude-standard", "--", "*.md"], cwd=REPO,
                             capture_output=True, text=True, check=True).stdout.split("\n")
        files = [f for f in out if f and (REPO / f).is_file()]
    except (OSError, subprocess.CalledProcessError):
        skip = {".git", ".venv", "venv", "node_modules", "mlruns", "wheelhouse", ".state", ".traces", ".audit"}
        files = [p.relative_to(REPO).as_posix() for p in REPO.rglob("*.md") if not skip & set(p.parts)]
    files = sorted(f for f in files if not is_excluded(f))
    if paths:
        wanted = [Path(p).resolve().relative_to(REPO).as_posix().rstrip("/") for p in paths]
        files = [f for f in files if any(f == w or f.startswith(w + "/") or w in ("", ".") for w in wanted)]
    return files


def excluded_files() -> list[str]:
    out = subprocess.run(["git", "ls-files", "-co", "--exclude-standard", "--", "*.md"], cwd=REPO,
                         capture_output=True, text=True).stdout.split("\n")
    return sorted(f for f in out if f and is_excluded(f))


# --------------------------------------------------------------------------------------------------------------------
# Markdown -> HTML
# --------------------------------------------------------------------------------------------------------------------
def github_slug(text: str) -> str:
    """The id GitHub gives a heading: lower case, punctuation removed, spaces -> '-'."""
    s = text.strip().lower()
    s = re.sub(r"[^\w\- ]", "", s, flags=re.UNICODE)
    return s.replace(" ", "-")


def rewrite_link(href: str, src_rel: str, base_url: str) -> str:
    """Same-document anchors stay; other repository files become GitHub URLs; external URLs stay."""
    if not href or href.startswith("#"):
        return href
    parts = urlsplit(href)
    if parts.scheme or href.startswith("//") or href.startswith("mailto:"):
        return href
    target = PurePosixPath(src_rel).parent / unquote(parts.path)
    norm: list[str] = []
    for piece in target.parts:
        if piece == "..":
            if norm:
                norm.pop()
        elif piece not in (".", ""):
            norm.append(piece)
    rel = "/".join(norm)
    if rel == src_rel and parts.fragment:
        return "#" + parts.fragment
    url = f"{base_url.rstrip('/')}/{quote(rel)}"
    if (REPO / rel).is_dir():
        url = url.replace("/blob/", "/tree/", 1)
    return url + (f"#{parts.fragment}" if parts.fragment else "")


def _highlight(code: str, lang: str) -> str:
    try:
        from pygments import highlight
        from pygments.formatters import HtmlFormatter
        from pygments.lexers import get_lexer_by_name
        from pygments.util import ClassNotFound
    except ImportError:
        return html.escape(code)
    alias = {"ps1": "powershell", "pwsh": "powershell", "sh": "bash", "shell": "bash", "console": "bash",
             "jsonl": "json", "yml": "yaml", "text": "text", "": "text"}.get(lang, lang)
    try:
        lexer = get_lexer_by_name(alias)
    except ClassNotFound:
        return html.escape(code)
    return highlight(code, lexer, HtmlFormatter(nowrap=True))


_BREAK_AFTER = re.compile(r"([/\\_.=,&])")


def _break_points_in_table_code(m: re.Match) -> str:
    """Allow line breaks after / \\ _ . = , and & inside inline code in tables, so long paths wrap at a
    sensible place instead of widening the table past the page edge. Options such as -q never break."""
    def add(c: re.Match) -> str:
        parts = re.split(r"(&[a-z]+;|&#\d+;)", c.group(2))  # never split an HTML entity
        inner = "".join(p if p.startswith("&") and p.endswith(";") else _BREAK_AFTER.sub(r"\1<wbr>", p)
                        for p in parts)
        # keep command-line options such as -q or --out on one line (Chrome would break after the hyphen)
        inner = re.sub(r"(?<![\w<])(--?[A-Za-z][\w-]*)", r'<span class="nb">\1</span>', inner)
        return c.group(1) + inner + "</code>"

    return re.sub(r"(<code>)(.*?)</code>", add, m.group(0), flags=re.S)


def render_html(md_text: str, src_rel: str, base_url: str, mermaid_js: Path | None) -> tuple[str, str]:
    """Return (title, complete HTML page)."""
    from markdown_it import MarkdownIt

    md = MarkdownIt("commonmark", {"html": True, "typographer": False}).enable(["table", "strikethrough"])
    tokens = md.parse(md_text)

    title = None
    used: dict[str, int] = {}
    for i, tok in enumerate(tokens):
        if tok.type == "heading_open":
            inline = tokens[i + 1]
            text = "".join(c.content for c in (inline.children or []) if c.type in ("text", "code_inline"))
            if title is None and tok.tag == "h1":
                title = text.strip()
            slug = github_slug(text)
            n = used.get(slug, 0)
            used[slug] = n + 1
            tok.attrSet("id", slug if n == 0 else f"{slug}-{n}")
        if tok.type == "inline":
            for child in tok.children or []:
                if child.type == "link_open":
                    child.attrSet("href", rewrite_link(child.attrGet("href") or "", src_rel, base_url))
                if child.type == "image":
                    src = child.attrGet("src") or ""
                    if src and not urlsplit(src).scheme:
                        child.attrSet("src", (REPO / PurePosixPath(src_rel).parent / src).resolve().as_uri())

    rules = md.renderer.rules
    default_fence = rules.get("fence")

    def fence(tokens_, idx, options, env):
        tok = tokens_[idx]
        lang = (tok.info or "").strip().split()[0].lower() if tok.info else ""
        if lang == "mermaid":
            if mermaid_js:
                return f'<div class="mermaid">{html.escape(tok.content)}</div>\n'
            return ('<p class="src-note">Diagram (Mermaid source; GitHub shows it as a drawing):</p>'
                    f"<pre><code>{html.escape(tok.content)}</code></pre>\n")
        return f'<pre class="lang-{html.escape(lang or "text")}"><code>{_highlight(tok.content, lang)}</code></pre>\n'

    rules["fence"] = fence
    rules["code_block"] = lambda t, i, o, e: f"<pre><code>{html.escape(t[i].content)}</code></pre>\n"
    body = md.renderer.render(tokens, md.options, {})
    rules["fence"] = default_fence

    # Tables with 5 or more columns get a smaller font so they fit the page width.
    def mark_wide(m: re.Match) -> str:
        head = m.group(0)
        return head.replace("<table>", '<table class="wide">', 1) if head.count("<th") >= 5 else head

    body = re.sub(r"<table>\s*<thead>.*?</thead>", mark_wide, body, flags=re.S)
    body = re.sub(r"<table.*?</table>", _break_points_in_table_code, body, flags=re.S)

    try:
        from pygments.formatters import HtmlFormatter

        pyg_css = HtmlFormatter(style="default").get_style_defs("pre")
    except ImportError:
        pyg_css = ""
    title = title or PurePosixPath(src_rel).stem
    script = ""
    if mermaid_js and "class=\"mermaid\"" in body:
        script = (f'<script src="{mermaid_js.resolve().as_uri()}"></script>'
                  "<script>mermaid.initialize({startOnLoad:false, theme:'neutral', securityLevel:'loose',"
                  "flowchart:{htmlLabels:true}});"
                  "window.__mermaidDone=false;mermaid.run({querySelector:'.mermaid'})"
                  ".then(()=>{window.__mermaidDone=true}).catch(e=>{window.__mermaidError=String(e);"
                  "window.__mermaidDone=true});</script>")
    page = (f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>{html.escape(title)}</title>'
            f"<style>{CSS}\n{pyg_css}</style></head><body>{body}{script}</body></html>")
    return title, page


# --------------------------------------------------------------------------------------------------------------------
# HTML -> PDF
# --------------------------------------------------------------------------------------------------------------------
def find_browser(explicit: str | None) -> str | None:
    if explicit:
        return explicit
    for name in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "chrome", "msedge"):
        p = shutil.which(name)
        if p:
            return p
    for p in (r"C:\Program Files\Google\Chrome\Application\chrome.exe",
              r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
              "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"):
        if Path(p).exists():
            return p
    return None  # Playwright's own Chromium, if installed


def find_mermaid(explicit: str | None) -> Path | None:
    for cand in (explicit, os.environ.get("PG_MERMAID_JS"),
                 REPO / "scripts" / "node_modules" / "mermaid" / "dist" / "mermaid.min.js",
                 REPO / "node_modules" / "mermaid" / "dist" / "mermaid.min.js"):
        if cand and Path(cand).is_file():
            return Path(cand)
    return None


def source_hash(md_bytes: bytes, base_url: str, mermaid: bool) -> str:
    h = hashlib.sha256(md_bytes)
    h.update(f"|style={STYLE_VERSION}|base={base_url}|mermaid={mermaid}".encode())
    return h.hexdigest()


def stored_hash(pdf: Path) -> str | None:
    if not pdf.exists():
        return None
    try:
        from pypdf import PdfReader

        meta = PdfReader(str(pdf)).metadata or {}
        return meta.get(META_HASH)
    except Exception:  # noqa: BLE001 - an unreadable PDF is rebuilt
        return None


def stamp(pdf: Path, title: str, digest: str) -> None:
    """Set the PDF title and the source hash; drop the creation dates so rebuilt files differ only by content."""
    from pypdf import PdfReader, PdfWriter

    writer = PdfWriter(clone_from=PdfReader(str(pdf)))
    writer.metadata = None
    writer.add_metadata({"/Title": title, "/Producer": "scripts/build_pdfs.py (Chromium)", META_HASH: digest})
    writer.compress_identical_objects()
    tmp = pdf.with_suffix(".tmp.pdf")
    with open(tmp, "wb") as fh:
        writer.write(fh)
    tmp.replace(pdf)


def build(files: list[str], force: bool, base_url: str, browser_path: str | None, mermaid_js: Path | None) -> int:
    from playwright.sync_api import sync_playwright

    built = skipped = 0
    with sync_playwright() as pw, tempfile.TemporaryDirectory() as tmp:
        browser = pw.chromium.launch(executable_path=browser_path) if browser_path else pw.chromium.launch()
        page = browser.new_page()
        for rel in files:
            src = REPO / rel
            md_bytes = src.read_bytes()
            digest = source_hash(md_bytes, base_url, mermaid_js is not None)
            pdf = src.with_suffix(".pdf")
            if not force and stored_hash(pdf) == digest:
                skipped += 1
                continue
            title, page_html = render_html(md_bytes.decode("utf-8"), rel, base_url, mermaid_js)
            html_file = Path(tmp) / "page.html"
            html_file.write_text(page_html, encoding="utf-8")
            page.goto(html_file.as_uri())
            if mermaid_js and 'class="mermaid"' in page_html:
                page.wait_for_function("window.__mermaidDone === true", timeout=60000)
                err = page.evaluate("window.__mermaidError || null")
                if err:
                    print(f"  warning: Mermaid error in {rel}: {err}")
            header = HEADER.format(title=html.escape(title), path=html.escape(rel))
            page.pdf(path=str(pdf), format="A4", print_background=True, display_header_footer=True,
                     header_template=header, footer_template=FOOTER, outline=True, tagged=True,
                     margin={"top": "20mm", "bottom": "18mm", "left": "15mm", "right": "15mm"})
            stamp(pdf, title, digest)
            built += 1
            print(f"  built {pdf.relative_to(REPO).as_posix()}")
        browser.close()
    print(f"{built} built, {skipped} unchanged")
    return 0


def check(files: list[str], base_url: str, mermaid_js: Path | None) -> int:
    stale = [f for f in files
             if stored_hash((REPO / f).with_suffix(".pdf"))
             != source_hash((REPO / f).read_bytes(), base_url, mermaid_js is not None)]
    for f in stale:
        print(f"missing or out of date: {Path(f).with_suffix('.pdf').as_posix()}")
    print(f"{len(files) - len(stale)} of {len(files)} PDFs are up to date")
    return 1 if stale else 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="build_pdfs.py", description="Build a PDF next to every Markdown document.")
    ap.add_argument("paths", nargs="*", help="only Markdown files under these files or folders (default: all)")
    ap.add_argument("--all", action="store_true", help="rebuild every PDF, also unchanged ones")
    ap.add_argument("--list", action="store_true", help="print the Markdown files that get a PDF and the excluded ones")
    ap.add_argument("--check", action="store_true", help="exit code 1 if a PDF is missing or out of date")
    ap.add_argument("--base-url", default=DEFAULT_BASE_URL, help=f"GitHub URL for links to other files "
                                                                 f"(default {DEFAULT_BASE_URL})")
    ap.add_argument("--browser", default=None, help="path to Chrome, Chromium or Edge (default: search PATH)")
    ap.add_argument("--mermaid-js", default=None, help="path to mermaid.min.js (default: PG_MERMAID_JS or node_modules)")
    a = ap.parse_args(argv)
    files = markdown_files(a.paths)
    mermaid_js = find_mermaid(a.mermaid_js)
    if a.list:
        for f in files:
            print(f)
        print(f"\n{len(files)} Markdown files get a PDF. Excluded:")
        for f in excluded_files():
            print(f"  {f}")
        return 0
    if a.check:
        return check(files, a.base_url, mermaid_js)
    if mermaid_js is None:
        print("note: mermaid.min.js not found; Mermaid diagrams are printed as source code")
    return build(files, a.all, a.base_url, find_browser(a.browser), mermaid_js)


if __name__ == "__main__":
    sys.exit(main())

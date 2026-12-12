"""The Layout Parser's answer, read two ways: the worker's way and one that keeps its structure (workshop lesson 1.2).

    python commands/layout_reader.py                          # the sample answer, offline: Rs 0
    python commands/layout_reader.py --page 2                 # another page of it
    python commands/layout_reader.py --file evals/corpus/acme/maternity_benefit_act_1961.pdf --project $PROJECT
    python commands/layout_reader.py --file ... --project $PROJECT --save /tmp/act.json     # keep the answer
    python commands/layout_reader.py --json /tmp/act.json     # read a kept answer again, Rs 0

A BENCH, NOT THE WORKER'S PARSER. Nothing under services/ imports this file, and no make target, image or ingest calls
it: the worker still reads a PDF with services/ingest/parser.py and cuts it with _chunk(), and every chunk on a lane is
what those two made. This file exists so the difference can be seen before anyone decides to pay for it.

What it shows. A Layout Parser (RESIDENCY=us) answers with document_layout: blocks that say what they are - a heading
and its level, a paragraph, a table with header rows, body rows and cells, a list with entries, a page header or
footer - each with the page it starts on, the blocks under a heading nested inside it. The worker's _page_texts() keeps
each block's text and its page, and nothing else: a heading is a line like any other, a table is one line per cell.

    flat_pages(document)        the worker's reading, line for line, on the REST answer (the twin of _page_texts();
                                commands/tests/test_layout_reader.py holds the two to the same pages)
    pieces(document)            the same blocks with what the parser said about them kept: kind (heading, text, table,
                                list), the heading's level, the page, and the heading each one sits under
    structured_pages(document)  pieces() written as Markdown, a page at a time: headings as # lines, a table as one
                                Markdown table with its header row, a list as - lines, page headers and footers left out

Why it is not wired in. structured_pages() writes headings as `## ` lines, and _chunk() reads `## ` as the handbook's
rule: one chunk per section, page_start None. Fed to the worker as it is, every Act would lose the page its citations
name. Any text that changes also changes every chunk's hash, so the whole corpus is embedded again, and the counts the
lessons state (65 windows, 67 on the lane) move. An OCR lane (RESIDENCY=india) gets no document_layout at all, so the
two residencies would cut the same file differently. Those are decisions, and this file makes none of them.

LIVE (--file with --project) sends the PDF to your lane's own Layout Parser, read-only on the lane: it lists the
processors in `us`, takes the LAYOUT_PARSER_PROCESSOR, and posts the file in one online request (15 pages at most, the
limit parser.py slices by). It is billed per page at the Layout Parser's rate - USD 10 per 1,000 pages as the course
reads the price list, so an 11-page Act is about Rs 9 at Rs 85 to the dollar; re-verify before quoting. The token is
gcloud's (gcloud auth print-access-token). Standard library only, apart from pypdf for the page count.
"""
from __future__ import annotations

import argparse
import base64
import json
import shutil
import subprocess
import sys
import urllib.error
import urllib.request
from collections import Counter
from pathlib import Path

# Written by hand in the shape of a Layout Parser answer, from the kit's synthetic annual report: not a recording.
SAMPLE = Path(__file__).resolve().parent / "tests" / "layout_parser_sample.json"
LOCATION = "us"                      # the only location a Layout Parser runs in (services/ingest/parser.py)
ONLINE_PAGE_LIMIT = 15               # services/ingest/parser.py
FURNITURE = ("header", "footer")     # a page's running header and footer: on every page, part of no clause


# ------------------------------------------------------------------ the worker's reading
def flat_pages(document: dict) -> list[str]:
    """One string per page, as services/ingest/parser.py _page_texts() makes it from a Layout Parser answer."""
    by_page: dict[int, list[str]] = {}

    def walk(blocks):
        for block in blocks or []:
            page = int((block.get("pageSpan") or {}).get("pageStart") or 1)
            text_block, table, lst = block.get("textBlock") or {}, block.get("tableBlock") or {}, block.get("listBlock") or {}
            if text_block.get("text"):
                by_page.setdefault(page, []).append(text_block["text"])
            walk(text_block.get("blocks"))
            for row in (table.get("headerRows") or []) + (table.get("bodyRows") or []):
                for cell in row.get("cells") or []:
                    walk(cell.get("blocks"))
            for entry in lst.get("listEntries") or []:
                walk(entry.get("blocks"))

    walk((document.get("documentLayout") or {}).get("blocks"))
    if by_page:
        return ["\n".join(by_page.get(p, [])) for p in range(1, max(by_page) + 1)]
    return [document.get("text", "")]


# ------------------------------------------------------------------ the reading that keeps the structure
def _text_of(blocks) -> str:
    """Every word under these blocks, in reading order, on one line: what a table cell or a list entry says."""
    out = []

    def walk(bs):
        for block in bs or []:
            text_block, table, lst = block.get("textBlock") or {}, block.get("tableBlock") or {}, block.get("listBlock") or {}
            if text_block.get("text"):
                out.append(text_block["text"])
            walk(text_block.get("blocks"))
            for row in (table.get("headerRows") or []) + (table.get("bodyRows") or []):
                for cell in row.get("cells") or []:
                    walk(cell.get("blocks"))
            for entry in lst.get("listEntries") or []:
                walk(entry.get("blocks"))

    walk(blocks)
    return " ".join(" ".join(out).split())


def _level(kind: str) -> int | None:
    """A text block's heading level: title 1, heading-1 to heading-5 as numbered, subtitle 2; None for the rest."""
    if kind == "title":
        return 1
    if kind == "subtitle":
        return 2
    if kind.startswith("heading-") and kind[8:].isdigit():
        return int(kind[8:])
    return None


def _rows(table: dict) -> tuple[list[list[str]], list[list[str]]]:
    def cells(rows):
        return [[_text_of(cell.get("blocks")) for cell in row.get("cells") or []] for row in rows or []]
    return cells(table.get("headerRows")), cells(table.get("bodyRows"))


def pieces(document: dict, furniture: bool = False) -> list[dict]:
    """The answer's blocks in reading order, each with what the parser said about it.

    {"kind": "heading" | "text" | "table" | "list", "page": int, "section": the heading it sits under or None,
     "text": str, and for a heading "level", for a table "header" and "rows", for a list "items"}.
    A table or a list is ONE piece, whole, on the page it starts on. Page headers and footers are left out unless
    furniture is True."""
    out: list[dict] = []
    path: list[tuple[int, str]] = []          # the headings above the block being read, outermost first

    def walk(blocks):
        for block in blocks or []:
            page = int((block.get("pageSpan") or {}).get("pageStart") or 1)
            text_block, table, lst = block.get("textBlock") or {}, block.get("tableBlock") or {}, block.get("listBlock") or {}
            section = path[-1][1] if path else None
            if table:
                header, rows = _rows(table)
                out.append({"kind": "table", "page": page, "section": section, "header": header, "rows": rows,
                            "text": _table_markdown(header, rows)})
            elif lst:
                items = [_text_of(entry.get("blocks")) for entry in lst.get("listEntries") or []]
                items = [i for i in items if i]
                out.append({"kind": "list", "page": page, "section": section, "items": items,
                            "text": "\n".join(f"- {i}" for i in items)})
            elif text_block:
                kind, text = text_block.get("type") or "paragraph", " ".join((text_block.get("text") or "").split())
                level = _level(kind)
                if kind in FURNITURE and not furniture:
                    pass
                elif level and text:
                    while path and path[-1][0] >= level:
                        path.pop()
                    out.append({"kind": "heading", "page": page, "section": path[-1][1] if path else None,
                                "level": level, "text": text})
                    path.append((level, text))
                elif text:
                    out.append({"kind": "text", "page": page, "section": section, "text": text})
                walk(text_block.get("blocks"))

    walk((document.get("documentLayout") or {}).get("blocks"))
    return out


def _table_markdown(header: list[list[str]], rows: list[list[str]]) -> str:
    """A Markdown table: the header rows, the rule under them, the body rows. No header row: an empty one."""
    width = max((len(r) for r in header + rows), default=0)
    if not width:
        return ""

    def line(cells):
        cells = [c.replace("|", "\\|") for c in cells] + [""] * (width - len(cells))
        return "| " + " | ".join(cells) + " |"
    head = header or [[""] * width]
    return "\n".join([line(r) for r in head] + ["| " + " | ".join(["---"] * width) + " |"] + [line(r) for r in rows])


def structured_pages(document: dict, furniture: bool = False) -> list[str]:
    """pieces() as Markdown, one string per page: # lines for headings, a table whole, a blank line between pieces."""
    by_page: dict[int, list[str]] = {}
    for piece in pieces(document, furniture):
        text = "#" * piece["level"] + " " + piece["text"] if piece["kind"] == "heading" else piece["text"]
        if text:
            by_page.setdefault(piece["page"], []).append(text)
    if not by_page:
        return [document.get("text", "")]
    return ["\n\n".join(by_page.get(p, [])) for p in range(1, max(by_page) + 1)]


def block_kinds(document: dict) -> Counter:
    """How many blocks of each kind the parser named, furniture included: Counter({'paragraph': 141, 'table': 1, ...})."""
    kinds: Counter = Counter()

    def walk(blocks):
        for block in blocks or []:
            text_block, table, lst = block.get("textBlock") or {}, block.get("tableBlock") or {}, block.get("listBlock") or {}
            if table:
                kinds["table"] += 1
                for row in (table.get("headerRows") or []) + (table.get("bodyRows") or []):
                    for cell in row.get("cells") or []:
                        walk(cell.get("blocks"))
            elif lst:
                kinds["list"] += 1
                for entry in lst.get("listEntries") or []:
                    walk(entry.get("blocks"))
            elif text_block:
                kinds[text_block.get("type") or "paragraph"] += 1
                walk(text_block.get("blocks"))

    walk((document.get("documentLayout") or {}).get("blocks"))
    return kinds


# ------------------------------------------------------------------ the live call: read-only on the lane
def _call(url: str, token: str, body: dict | None = None) -> dict:
    request = urllib.request.Request(url, data=json.dumps(body).encode() if body is not None else None,
                                     headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=300) as response:
            return json.loads(response.read())
    except urllib.error.HTTPError as err:
        raise SystemExit(f"Document AI answered {err.code}: {err.read().decode('utf-8', 'replace')[:400]}")


def layout_parse(project: str, pdf: Path) -> dict:
    """The lane's own Layout Parser on one PDF of 15 pages or fewer: the REST answer's `document`."""
    from pypdf import PdfReader
    pages = len(PdfReader(str(pdf)).pages)
    if pages > ONLINE_PAGE_LIMIT:
        raise SystemExit(f"{pdf.name} has {pages} pages; one online request takes {ONLINE_PAGE_LIMIT}. "
                         f"The worker slices a longer file (parser.py); this bench reads one request's worth.")
    gcloud = shutil.which("gcloud")
    if not gcloud:
        raise SystemExit("gcloud is not on PATH: the token is gcloud auth print-access-token")
    token = subprocess.run([gcloud, "auth", "print-access-token"], capture_output=True, text=True, check=True).stdout.strip()
    base = f"https://{LOCATION}-documentai.googleapis.com/v1/projects/{project}/locations/{LOCATION}/processors"
    found = [p for p in _call(base, token).get("processors", []) if p.get("type") == "LAYOUT_PARSER_PROCESSOR"]
    if not found:
        raise SystemExit(f"{project} has no Layout Parser in `{LOCATION}`: a lane deployed with RESIDENCY=india has the "
                         f"OCR processor in asia-south1, which returns no document_layout. Run without --file for the sample.")
    answer = _call(f"https://{LOCATION}-documentai.googleapis.com/v1/{found[0]['name']}:process", token,
                   {"rawDocument": {"content": base64.b64encode(pdf.read_bytes()).decode(), "mimeType": "application/pdf"}})
    return answer["document"]


# ------------------------------------------------------------------ the report
def report(document: dict, page: int | None = None, out=None) -> None:
    out = out or sys.stdout
    flat, structured, kinds, all_pieces = flat_pages(document), structured_pages(document), block_kinds(document), pieces(document)
    if not kinds:
        raise SystemExit("this answer has no document_layout: it is not a Layout Parser's (an OCR processor fills pages instead)")
    print(f"pages {len(flat)}", file=out)
    print("blocks the parser named: " + ", ".join(f"{k} {n}" for k, n in sorted(kinds.items())), file=out)
    tables = [p for p in all_pieces if p["kind"] == "table"]
    headings = [p for p in all_pieces if p["kind"] == "heading"]
    print(f"kept by this reading: headings {len(headings)}, tables {len(tables)}"
          + (f" (on page {', '.join(str(n) for n in sorted({t['page'] for t in tables}))})" if tables else "")
          + f"; page headers and footers left out {sum(kinds[k] for k in FURNITURE)}", file=out)
    if page is None:
        page = tables[0]["page"] if tables else 1
    if not 1 <= page <= len(flat):
        raise SystemExit(f"--page {page}: the document has pages 1 to {len(flat)}")
    under = Counter(p["section"] for p in all_pieces if p["page"] == page and p["kind"] != "heading")
    print(f"\n===== page {page}, as the worker reads it (services/ingest/parser.py) =====", file=out)
    print(flat[page - 1], file=out)
    print(f"\n===== page {page}, with the structure kept (this bench) =====", file=out)
    print(structured[page - 1], file=out)
    print(f"\n===== page {page}: the heading each piece sits under =====", file=out)
    for section, n in under.items():
        print(f"{n:3}  {section or '(none above it)'}", file=out)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Read a Layout Parser answer the worker's way and with its structure kept.")
    ap.add_argument("--file", type=Path, help="a PDF of 15 pages or fewer, sent to your lane's Layout Parser (billed per page)")
    ap.add_argument("--project", help="the lane's project id, with --file")
    ap.add_argument("--json", type=Path, help="a kept answer (--save), read again at Rs 0")
    ap.add_argument("--save", type=Path, help="with --file: write the answer's document here")
    ap.add_argument("--page", type=int, help="the page to print both ways (default: the first page with a table)")
    a = ap.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")      # the corpus has dashes and rupee figures a Windows console cannot encode
    if a.file:
        if not a.project:
            ap.error("--file needs --project")
        document = layout_parse(a.project, a.file)
        if a.save:
            a.save.write_text(json.dumps(document, ensure_ascii=False), encoding="utf-8")
        print(f"source: {a.file.name}, read by the Layout Parser in `{LOCATION}` just now")
    else:
        path = a.json or SAMPLE
        document = json.loads(path.read_text(encoding="utf-8"))
        document = document.get("document", document)
        print(f"source: {path.name}" + ("" if a.json else " (a sample written by hand in the answer's shape; Rs 0)"))
    report(document, a.page)
    return 0


if __name__ == "__main__":
    sys.exit(main())

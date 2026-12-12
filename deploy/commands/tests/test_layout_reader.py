"""The Layout Parser bench, held to the worker's reading and kept out of the worker (workshop lesson 1.2).

    python -m unittest commands/tests/test_layout_reader.py -v          (from deploy/)

commands/layout_reader.py reads one Layout Parser answer two ways. This file checks, offline and with the standard
library only, that:
  - flat_pages() is the worker's reading. services/ingest/parser.py's _page_texts() is lifted from its source with ast
    (importing the file needs google-cloud-documentai) and given the same sample as objects with the client library's
    attribute names; the two return the same pages, so the bench's "before" is what a lane holds;
  - pieces() keeps what the parser said: a table is one piece with its header row and body rows, a list is one piece,
    every piece names the heading it sits under, and a page's running header and footer are left out;
  - structured_pages() writes the table as one Markdown table on the page it starts on;
  - the reason it is not wired in still holds: its `## ` lines match the worker's _SECTION rule (services/ingest/
    main.py), which would cut an Act by section and drop the page from every citation;
  - nothing in the kit calls it: no file under services/, shared/ or mk/, and not the Makefile, names layout_reader;
  - an OCR answer, which has pages and no document_layout, is refused by the report and read as one page of its text.

The sample, commands/tests/layout_parser_sample.json, is written by hand in the answer's shape, from the kit's
synthetic annual report. It is not a recording of Document AI.
"""
import ast
import contextlib
import importlib.util
import io
import json
import re
import unittest
from pathlib import Path

KIT = Path(__file__).resolve().parents[2]                       # deploy/
LISTS = {"blocks", "header_rows", "body_rows", "cells", "list_entries", "pages"}


def load():
    spec = importlib.util.spec_from_file_location("layout_reader", KIT / "commands/layout_reader.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class Message:
    """A REST answer's dict, read by the client library's attribute names: block.text_block.text, row.cells, ...
    A field the answer does not carry reads as the library's empty value: [] for a repeated field, an empty message,
    "" for text, 0 for a page number."""

    def __init__(self, data):
        self._data = data or {}

    def __getattr__(self, name):
        head, *rest = name.split("_")
        value = self._data.get(head + "".join(part.title() for part in rest))
        if name in LISTS:
            return [Message(item) for item in value or []]
        if name == "text":
            return value or ""
        if name == "page_start":
            return value or 0
        return Message(value)


def lifted(rel: str, name: str):
    """One top-level function of a kit file, from its source, without importing the file."""
    source = (KIT / rel).read_text(encoding="utf-8")
    node = next(n for n in ast.parse(source).body if isinstance(n, ast.FunctionDef) and n.name == name)
    namespace: dict = {}
    exec(compile(ast.Module(body=[node], type_ignores=[]), rel, "exec"), namespace)     # noqa: S102 - the kit's own source
    return namespace[name]


class LayoutReader(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lr = load()
        cls.document = json.loads(cls.lr.SAMPLE.read_text(encoding="utf-8"))["document"]

    def test_flat_pages_is_the_workers_reading(self):
        worker = lifted("services/ingest/parser.py", "_page_texts")
        self.assertEqual(self.lr.flat_pages(self.document), worker(Message(self.document)))
        self.assertEqual(len(self.lr.flat_pages(self.document)), 2)

    def test_the_worker_writes_a_table_one_cell_a_line(self):
        page = self.lr.flat_pages(self.document)[0].split("\n")
        at = page.index("Region")
        self.assertEqual(page[at:at + 8], ["Region", "FY2025 (Rs cr)", "FY2026 (Rs cr)", "Growth", "India", "412", "508", "23.3%"])

    def test_a_table_is_one_piece_with_its_rows(self):
        tables = [p for p in self.lr.pieces(self.document) if p["kind"] == "table"]
        self.assertEqual(len(tables), 1)
        table = tables[0]
        self.assertEqual(table["header"], [["Region", "FY2025 (Rs cr)", "FY2026 (Rs cr)", "Growth"]])
        self.assertEqual(len(table["rows"]), 5)
        self.assertEqual(table["rows"][-1], ["Total", "839", "1,005", "19.8%"])
        self.assertEqual((table["page"], table["section"]), (1, "AR-02 — Revenue by region"))

    def test_every_piece_names_its_heading_and_furniture_is_left_out(self):
        pieces = self.lr.pieces(self.document)
        self.assertEqual([p["text"] for p in pieces if p["kind"] == "heading" and p["level"] == 2],
                         ["AR-02 — Revenue by region", "AR-05 — Headcount", "AR-09 — Capital expenditure"])
        lst = next(p for p in pieces if p["kind"] == "list")
        self.assertEqual((lst["section"], len(lst["items"]), lst["page"]), ("AR-09 — Capital expenditure", 2, 2))
        self.assertFalse([p for p in pieces if p["text"].startswith("Page ")])
        self.assertEqual(sum(p["text"].startswith("Page ") for p in self.lr.pieces(self.document, furniture=True)), 2)
        self.assertTrue(all(p["section"] for p in pieces if p["kind"] != "heading"))

    def test_structured_pages_writes_the_table_as_markdown(self):
        first, second = self.lr.structured_pages(self.document)
        self.assertIn("| Region | FY2025 (Rs cr) | FY2026 (Rs cr) | Growth |\n| --- | --- | --- | --- |\n"
                      "| India | 412 | 508 | 23.3% |", first)
        self.assertIn("- Rs 31 crore was the Hyderabad plant expansion", second)
        self.assertNotIn("|", second)

    def test_a_cell_with_a_bar_or_no_header_row_still_makes_a_table(self):
        self.assertEqual(self.lr._table_markdown([], [["a|b", "c"], ["d"]]),
                         "|  |  |\n| --- | --- |\n| a\\|b | c |\n| d |  |")
        self.assertEqual(self.lr._table_markdown([], []), "")

    def test_why_it_is_not_wired_in(self):
        main = (KIT / "services/ingest/main.py").read_text(encoding="utf-8")
        rule = re.search(r"^_SECTION = (re\.compile\(.+\))$", main, re.M).group(1)
        section = eval(rule, {"re": re})                                                   # noqa: S307 - the kit's own line
        self.assertTrue(section.search(self.lr.structured_pages(self.document)[0]))       # _chunk() would cut by section
        self.assertFalse(section.search(self.lr.flat_pages(self.document)[0]))            # the worker's text: by page

    def test_nothing_in_the_kit_calls_it(self):
        named = [str(p.relative_to(KIT)) for top in ("services", "shared", "mk") for p in (KIT / top).rglob("*")
                 if p.is_file() and p.suffix in (".py", ".mk", ".sh", ".txt", ".toml", ".yaml", ".yml") and "__pycache__" not in p.parts
                 and "layout_reader" in p.read_text(encoding="utf-8", errors="replace")]
        self.assertEqual(named, [])
        self.assertNotIn("layout_reader", (KIT / "Makefile").read_text(encoding="utf-8"))

    def test_an_ocr_answer_has_no_layout(self):
        ocr = {"text": "one page of text", "pages": [{"pageNumber": 1}]}
        self.assertEqual(self.lr.flat_pages(ocr), ["one page of text"])
        self.assertEqual(self.lr.pieces(ocr), [])
        with self.assertRaises(SystemExit):
            self.lr.report(ocr, out=io.StringIO())

    def test_the_offline_run_prints_both_readings(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(self.lr.main([]), 0)
        text = out.getvalue()
        self.assertIn("kept by this reading: headings 4, tables 1 (on page 1); page headers and footers left out 4", text)
        self.assertIn("===== page 1, as the worker reads it (services/ingest/parser.py) =====", text)
        self.assertIn("===== page 1, with the structure kept (this bench) =====", text)


if __name__ == "__main__":
    unittest.main()

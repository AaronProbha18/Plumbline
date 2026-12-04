import re
from io import BytesIO
from pathlib import Path

import pytest
from pypdf import PdfWriter

from plumbline.connectors import ParseError
from plumbline.connectors.builtin.pdf import PdfConnector
from plumbline.connectors.registry import load_connectors
from plumbline.connectors.testing import run_conformance

CORPUS = Path(__file__).parents[2] / "evals" / "connectors" / "pdf" / "corpus"


def test_pdf_conformance():
    run_conformance(PdfConnector(), CORPUS)


def test_page_locators():
    doc = PdfConnector().parse(
        (CORPUS / "trail-ebike-manual.pdf").read_bytes(), "m.pdf"
    )

    assert [s.locator for s in doc.sections] == ["p. 1", "p. 2", "p. 3"]
    assert "Charging" in doc.sections[1].text
    assert doc.title == "Lumen Ridge Trail E-Bike Owner Manual"


# The definition of "table row kept together": each row's cells share one line.
TABLE_ROWS = [
    ("trail-ebike-manual", "p. 1", ("Frame sizes", "S, M, L")),
    ("trail-ebike-manual", "p. 1", ("Motor", "250 W rear hub motor")),
    (
        "trail-ebike-manual",
        "p. 2",
        (
            "E01",
            "Motor overheated",
            "Stop riding and let the motor cool for 15 minutes",
        ),
    ),
    (
        "trail-ebike-manual",
        "p. 2",
        ("E04", "Battery not detected", "Remove and reinsert the battery"),
    ),
    (
        "meeting-notes-2026-q3",
        "p. 2",
        (
            "Head of People Operations",
            "Draft the hiring plan for the new store",
            "31 August 2026",
        ),
    ),
]


@pytest.mark.parametrize(("pdf", "locator", "cells"), TABLE_ROWS)
def test_table_row_cells_on_one_line(pdf, locator, cells):
    doc = PdfConnector().parse((CORPUS / f"{pdf}.pdf").read_bytes(), f"{pdf}.pdf")
    text = next(s.text for s in doc.sections if s.locator == locator)

    assert any(all(c in line for c in cells) for line in text.splitlines())


def test_corpus_text_has_no_pdf_artefacts():
    # pdfplumber emits some bullets as literal "(cid:127)"; control characters must go too.
    artefact = re.compile(r"\(cid:|[\x00-\x08\x0b-\x1f\x7f]")
    hits = [
        (pdf.name, section.locator, m)
        for pdf in sorted(CORPUS.glob("*.pdf"))
        for section in PdfConnector().parse(pdf.read_bytes(), pdf.name).sections
        for m in artefact.findall(section.text)
    ]

    assert not hits, f"{len(hits)} artefacts: {sorted({h[:2] for h in hits})}"


def test_no_text_pdf_is_parse_error():
    writer = PdfWriter()
    writer.add_blank_page(width=200, height=200)
    buf = BytesIO()
    writer.write(buf)

    with pytest.raises(ParseError, match="no extractable text"):
        PdfConnector().parse(buf.getvalue(), "blank.pdf")


def test_pdf_registered_via_entry_point():
    assert isinstance(load_connectors()["pdf"], PdfConnector)

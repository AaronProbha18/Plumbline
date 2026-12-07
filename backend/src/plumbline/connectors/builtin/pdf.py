"""Built-in PDF connector: one section per page, located as "p. N"."""

import re
from io import BytesIO
from pathlib import Path
from typing import ClassVar

import pdfplumber

from plumbline.connectors.contract import (
    CONTRACT_VERSION,
    ParsedDocument,
    ParseError,
    Section,
)

# Control characters except \t and \n (bullets can come out as \x7f), and pdfminer's
# literal "(cid:127)" for unmapped glyphs with the space after it.
_CONTROL = re.compile(r"[\x00-\x08\x0b-\x1f\x7f]|\(cid:\d+\) ?")


class PdfConnector:
    name: ClassVar[str] = "pdf"
    contract_version: ClassVar[int] = CONTRACT_VERSION
    media_types: ClassVar[tuple[str, ...]] = ("application/pdf",)
    extensions: ClassVar[tuple[str, ...]] = (".pdf",)

    def parse(self, data: bytes, filename: str) -> ParsedDocument:
        try:
            with pdfplumber.open(BytesIO(data)) as pdf:
                pages = [
                    _CONTROL.sub("", p.extract_text() or "").strip() for p in pdf.pages
                ]
                title = (pdf.metadata or {}).get("Title")
        except Exception as exc:  # any malformed upload is a ParseError, never a 500
            raise ParseError("unreadable PDF") from exc
        sections = [
            Section(text=text, locator=f"p. {n}")
            for n, text in enumerate(pages, 1)
            if text
        ]
        if not sections:
            raise ParseError("no extractable text (scanned PDFs are not supported)")
        return ParsedDocument(
            title=str(title or Path(filename).stem), sections=sections
        )

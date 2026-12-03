import re
import zipfile
from io import BytesIO
from pathlib import Path

import docx
import pytest

from plumbline.connectors import ParseError
from plumbline.connectors.builtin.docx import DocxConnector
from plumbline.connectors.registry import load_connectors
from plumbline.connectors.testing import run_conformance

CORPUS = Path(__file__).parents[2] / "evals" / "connectors" / "docx" / "corpus"


def _sections(name: str) -> dict[str, str]:
    doc = DocxConnector().parse((CORPUS / name).read_bytes(), name)
    return {s.locator: s.text for s in doc.sections}


def test_docx_conformance():
    run_conformance(DocxConnector(), CORPUS)


def test_heading_path_locators():
    sections = _sections("employee-handbook.docx")

    assert "Working Hours > Store Staff" in sections
    assert "25 days of annual leave" in sections["Leave > Annual Leave"]
    assert not any(loc.startswith("Lumen Ridge") and " > " in loc for loc in sections)


def test_table_text_under_its_heading():
    sections = _sections("trail-ebike-manual.docx")

    assert "500 Wh removable lithium-ion" in sections["Specifications"]
    assert "E04 | Battery not detected" in sections["Display Error Codes"]


def test_bullets_kept():
    assert "- Gift cards" in _sections("returns-policy.docx")["Exceptions"]


def test_empty_docx_is_parse_error():
    buf = BytesIO()
    docx.Document().save(buf)

    with pytest.raises(ParseError, match="no text"):
        DocxConnector().parse(buf.getvalue(), "empty.docx")


def test_docx_registered_via_entry_point():
    assert isinstance(load_connectors()["docx"], DocxConnector)


def _docx_with_styles_edit(edit) -> bytes:
    src = BytesIO()
    doc = docx.Document()
    doc.add_heading("Synthetic Title", level=1)
    doc.add_paragraph("Synthetic body text.")
    doc.save(src)
    out = BytesIO()
    with (
        zipfile.ZipFile(BytesIO(src.getvalue())) as zin,
        zipfile.ZipFile(out, "w") as zout,
    ):
        for item in zin.infolist():
            content = zin.read(item.filename)
            if item.filename == "word/styles.xml":
                content = edit(content.decode()).encode()
            zout.writestr(item, content)
    return out.getvalue()


def _body_text(data: bytes) -> str:
    return "\n".join(s.text for s in DocxConnector().parse(data, "x.docx").sections)


def _drop_default_flag(x: str) -> str:
    out = x.replace(' w:default="1"', "")
    assert 'w:default="1"' not in out  # the edit took effect
    return out


def _drop_normal_name(x: str) -> str:
    # The body paragraph uses "Normal"; drop its w:name.
    out = re.sub(
        r'(<w:style [^>]*w:styleId="Normal"[^>]*>)<w:name [^>]*/>', r"\g<1>", x
    )
    assert out != x  # the edit took effect
    return out


def test_paragraph_without_default_style_is_body_text():
    data = _docx_with_styles_edit(_drop_default_flag)

    assert "Synthetic body text." in _body_text(data)


def test_paragraph_with_unnamed_style_is_body_text():
    data = _docx_with_styles_edit(_drop_normal_name)

    assert "Synthetic body text." in _body_text(data)

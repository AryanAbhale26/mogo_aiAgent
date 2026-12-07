"""Pull text out of PDF, DOCX and TXT files, keeping PDF page numbers for citations."""

import logging
from dataclasses import dataclass
from pathlib import Path

logger = logging.getLogger(__name__)


class ExtractionError(ValueError):
    """The file could not be read; the message is safe to show the admin."""


@dataclass
class PageText:
    page_number: int | None  # 1-based for PDFs, None when the format has no pages
    text: str


def _pdf(path: Path) -> list[PageText]:
    from pypdf import PdfReader
    from pypdf.errors import PdfReadError

    try:
        reader = PdfReader(str(path))
        if reader.is_encrypted:
            raise ExtractionError("The PDF is password-protected. Upload an unlocked copy.")
        return [PageText(i, page.extract_text() or "") for i, page in enumerate(reader.pages, start=1)]
    except PdfReadError as exc:
        raise ExtractionError(f"The PDF could not be read ({exc}).") from exc


def _docx(path: Path) -> list[PageText]:
    from docx import Document

    try:
        document = Document(str(path))
    except Exception as exc:
        raise ExtractionError("The Word file could not be read.") from exc
    parts = [p.text for p in document.paragraphs if p.text.strip()]
    for table in document.tables:
        for row in table.rows:
            cells = [c.text.strip() for c in row.cells if c.text.strip()]
            if cells:
                parts.append(" | ".join(cells))
    return [PageText(None, "\n".join(parts))]


def _txt(path: Path) -> list[PageText]:
    return [PageText(None, path.read_text(encoding="utf-8", errors="replace"))]


READERS = {".pdf": _pdf, ".docx": _docx, ".txt": _txt}


def extract_pages(path: Path) -> list[PageText]:
    reader = READERS.get(path.suffix.lower())
    if reader is None:
        raise ExtractionError(f"Unsupported file type: {path.suffix}")
    pages = [PageText(p.page_number, p.text.strip()) for p in reader(path)]
    pages = [p for p in pages if p.text]
    if not pages:
        raise ExtractionError("No readable text was found. Scanned PDFs (images of text) are not supported yet.")
    return pages

"""PDF text extraction."""
import io
import logging
from pathlib import Path

import pypdf

logger = logging.getLogger(__name__)


class PDFParseError(ValueError):
    pass


def extract_text_from_pdf(source: str | Path | bytes) -> str:
    """Extract text from a PDF path or raw bytes. Raises PDFParseError on failure."""
    try:
        stream = io.BytesIO(source) if isinstance(source, bytes) else open(source, "rb")
        with stream:
            reader = pypdf.PdfReader(stream)
            pages = [(page.extract_text() or "") for page in reader.pages]
    except Exception as exc:
        raise PDFParseError(f"Could not read PDF: {exc}") from exc

    text = "\n".join(p for p in pages if p.strip()).strip()
    if not text:
        raise PDFParseError("PDF contains no extractable text (it may be a scanned image).")
    return text

"""
services/pdf_extractor.py
---------------------------
Extracts plain text from uploaded PDF resumes. Uses pdfplumber as the
primary engine (best layout/text fidelity) and falls back to pypdf if
pdfplumber fails to extract anything (e.g. unusual encodings).
"""

import logging
import re

import pdfplumber
from pypdf import PdfReader

logger = logging.getLogger(__name__)


class PDFExtractionError(Exception):
    """Raised when no text could be extracted from a PDF."""


def extract_text_from_pdf(file_path):
    """
    Extract and return cleaned text content from a PDF file on disk.
    Raises PDFExtractionError if the document yields no usable text
    (e.g. a scanned image PDF with no OCR layer).
    """
    text = _extract_with_pdfplumber(file_path)

    if not text or len(text.strip()) < 30:
        logger.info("pdfplumber yielded little/no text, trying pypdf fallback.")
        text = _extract_with_pypdf(file_path)

    if not text or len(text.strip()) < 30:
        raise PDFExtractionError(
            "Could not extract readable text from this PDF. "
            "It may be a scanned image without selectable text."
        )

    return _clean_text(text)


def _extract_with_pdfplumber(file_path):
    chunks = []
    try:
        with pdfplumber.open(file_path) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text() or ""
                chunks.append(page_text)
    except Exception as exc:  # noqa: BLE001
        logger.warning("pdfplumber extraction failed: %s", exc)
        return ""
    return "\n".join(chunks)


def _extract_with_pypdf(file_path):
    chunks = []
    try:
        reader = PdfReader(file_path)
        for page in reader.pages:
            chunks.append(page.extract_text() or "")
    except Exception as exc:  # noqa: BLE001
        logger.warning("pypdf extraction failed: %s", exc)
        return ""
    return "\n".join(chunks)


def _clean_text(text):
    """Normalize whitespace while preserving line breaks for section detection."""
    text = text.replace("\r", "\n")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()

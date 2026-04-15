"""
PDF and plain-text financial report parser.

Extracts text content from uploaded PDF or text files for downstream
LLM analysis.
"""

import io
from typing import Union


def parse_pdf(file_bytes: bytes, filename: str = "") -> str:
    """
    Extract text from a PDF or plain text file.

    Args:
        file_bytes: Raw file bytes
        filename:   Original filename (used to determine file type)

    Returns:
        Extracted text string
    """
    ext = filename.lower().split(".")[-1] if "." in filename else ""

    if ext == "txt":
        return _parse_text(file_bytes)

    # Try PDF parsing
    try:
        from pypdf import PdfReader
        reader = PdfReader(io.BytesIO(file_bytes))
        pages_text = []
        for page in reader.pages:
            text = page.extract_text()
            if text:
                pages_text.append(text)
        if pages_text:
            return "\n\n".join(pages_text)
        else:
            return "[Warning: PDF appears to be scanned/image-based. Text extraction not available. Please use a text-based PDF or .txt file.]"
    except ImportError:
        # pypdf not installed — fall back to text decoding
        return _parse_text(file_bytes)
    except Exception as e:
        return f"[Error parsing PDF: {e}. Please try a .txt file instead.]"


def _parse_text(file_bytes: bytes) -> str:
    """Decode bytes as UTF-8 text with fallback to latin-1."""
    try:
        return file_bytes.decode("utf-8")
    except UnicodeDecodeError:
        return file_bytes.decode("latin-1", errors="replace")

"""
Detect file format and route to the correct parser.
"""
import os
from enum import Enum
from pathlib import Path


class FileFormat(str, Enum):
    PDF_NATIVE = "pdf_native"     # text-based PDF
    PDF_SCANNED = "pdf_scanned"   # image-based PDF requiring OCR
    IMAGE = "image"               # standalone image
    CSV = "csv"
    EXCEL = "excel"
    UNKNOWN = "unknown"


EXTENSION_MAP = {
    "pdf": None,           # requires deeper inspection
    "png": FileFormat.IMAGE,
    "jpg": FileFormat.IMAGE,
    "jpeg": FileFormat.IMAGE,
    "tiff": FileFormat.IMAGE,
    "tif": FileFormat.IMAGE,
    "csv": FileFormat.CSV,
    "xlsx": FileFormat.EXCEL,
    "xls": FileFormat.EXCEL,
}


def detect_format(file_path: str) -> FileFormat:
    """Detect file format from extension + content inspection for PDFs."""
    ext = Path(file_path).suffix.lstrip(".").lower()

    if ext not in EXTENSION_MAP:
        return FileFormat.UNKNOWN

    if ext != "pdf":
        return EXTENSION_MAP[ext]  # type: ignore

    # PDF: check if it contains extractable text
    try:
        import pdfplumber
        with pdfplumber.open(file_path) as pdf:
            text = ""
            for page in pdf.pages[:3]:  # sample first 3 pages
                text += page.extract_text() or ""
            # Heuristic: if we extracted >50 chars per page, it's text-native
            if len(text.strip()) > 150:
                return FileFormat.PDF_NATIVE
            return FileFormat.PDF_SCANNED
    except Exception:
        return FileFormat.PDF_SCANNED

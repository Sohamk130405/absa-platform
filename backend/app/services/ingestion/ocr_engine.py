"""
OCR engine: preprocess images with OpenCV then extract text with Tesseract.
Handles both standalone images and scanned (image-based) PDFs.
"""
from __future__ import annotations

import os
import tempfile
from pathlib import Path

import cv2
import numpy as np
import pytesseract
from PIL import Image

from app.services.ingestion.pdf_parser import _parse_text_lines
from app.services.standardization.normalizer import RawTransaction

# Tesseract config optimised for bank statement tables
TESS_CONFIG = r"--oem 3 --psm 6 -c preserve_interword_spaces=1"


# ─── Preprocessing ────────────────────────────────────────────────────────────

def preprocess_image(img: np.ndarray) -> np.ndarray:
    """Apply a sequence of OpenCV filters to maximise OCR accuracy."""
    # 1. Convert to grayscale
    if len(img.shape) == 3:
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    else:
        gray = img.copy()

    # 2. Deskew
    gray = _deskew(gray)

    # 3. Denoise
    gray = cv2.fastNlMeansDenoising(gray, h=10, templateWindowSize=7, searchWindowSize=21)

    # 4. Adaptive thresholding (handles uneven illumination)
    binary = cv2.adaptiveThreshold(
        gray, 255,
        cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        cv2.THRESH_BINARY,
        blockSize=31,
        C=10,
    )

    # 5. Morphological opening to remove noise specks
    kernel = np.ones((1, 1), np.uint8)
    cleaned = cv2.morphologyEx(binary, cv2.MORPH_OPEN, kernel)

    # 6. Scale up if image is too small (Tesseract performs better on 300dpi+)
    h, w = cleaned.shape
    if w < 1800:
        scale = 1800 / w
        cleaned = cv2.resize(cleaned, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)

    return cleaned


def _deskew(img: np.ndarray) -> np.ndarray:
    """Rotate image to correct skew using Hough lines."""
    edges = cv2.Canny(img, 50, 150, apertureSize=3)
    lines = cv2.HoughLines(edges, 1, np.pi / 180, threshold=200)
    if lines is None:
        return img

    angles = []
    for line in lines[:20]:
        rho, theta = line[0]
        angle = (theta - np.pi / 2) * 180 / np.pi
        if abs(angle) < 10:  # only small rotations
            angles.append(angle)

    if not angles:
        return img

    median_angle = float(np.median(angles))
    if abs(median_angle) < 0.5:
        return img

    h, w = img.shape
    M = cv2.getRotationMatrix2D((w / 2, h / 2), median_angle, 1.0)
    return cv2.warpAffine(img, M, (w, h), flags=cv2.INTER_CUBIC,
                          borderMode=cv2.BORDER_REPLICATE)


# ─── OCR entry points ─────────────────────────────────────────────────────────

def ocr_image_file(file_path: str) -> list[RawTransaction]:
    """Run OCR on a standalone image file (PNG/JPG/TIFF)."""
    img = cv2.imread(file_path)
    if img is None:
        raise ValueError(f"Cannot read image: {file_path}")
    processed = preprocess_image(img)
    text = pytesseract.image_to_string(
        Image.fromarray(processed), config=TESS_CONFIG
    )
    return _parse_text_lines(text, page_num=0)


def ocr_scanned_pdf(file_path: str) -> list[RawTransaction]:
    """Convert each PDF page to image, OCR, then extract transactions."""
    try:
        from pdf2image import convert_from_path
    except ImportError:
        raise RuntimeError("pdf2image not installed. Run: pip install pdf2image")

    transactions: list[RawTransaction] = []

    with tempfile.TemporaryDirectory() as tmpdir:
        pages = convert_from_path(file_path, dpi=300, output_folder=tmpdir)
        for page_num, pil_page in enumerate(pages):
            img = cv2.cvtColor(np.array(pil_page), cv2.COLOR_RGB2BGR)
            processed = preprocess_image(img)
            text = pytesseract.image_to_string(
                Image.fromarray(processed), config=TESS_CONFIG
            )
            page_txns = _parse_text_lines(text, page_num=page_num)
            transactions.extend(page_txns)

    return transactions


def ocr_file(file_path: str) -> list[RawTransaction]:
    """Auto-detect and OCR any image or scanned-PDF file."""
    ext = Path(file_path).suffix.lower()
    if ext == ".pdf":
        return ocr_scanned_pdf(file_path)
    return ocr_image_file(file_path)


def ocr_file_text(file_path: str, max_pages: int = 3) -> str:
    """
    Extract raw text from OCR for enrichment purposes.
    
    Used to extract bank name, account number, account holder, etc.
    Processes only first N pages for performance.
    
    Args:
        file_path: Path to PDF or image file
        max_pages: Maximum number of pages to process (default 3)
        
    Returns:
        Extracted raw text from OCR
    """
    ext = Path(file_path).suffix.lower()
    
    if ext == ".pdf":
        try:
            from pdf2image import convert_from_path
        except ImportError:
            return ""
        
        text_parts: list[str] = []
        with tempfile.TemporaryDirectory() as tmpdir:
            pages = convert_from_path(file_path, dpi=300, output_folder=tmpdir)
            for pil_page in pages[:max_pages]:
                img = cv2.cvtColor(np.array(pil_page), cv2.COLOR_RGB2BGR)
                processed = preprocess_image(img)
                text = pytesseract.image_to_string(
                    Image.fromarray(processed), config=TESS_CONFIG
                )
                text_parts.append(text)
        
        return "\n".join(text_parts)
    else:
        # Standalone image file
        img = cv2.imread(file_path)
        if img is None:
            return ""
        processed = preprocess_image(img)
        text = pytesseract.image_to_string(
            Image.fromarray(processed), config=TESS_CONFIG
        )
        return text

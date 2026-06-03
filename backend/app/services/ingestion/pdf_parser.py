"""
Extract transaction data from text-native PDFs using pdfplumber.
"""
from __future__ import annotations

import re
from datetime import date
from typing import Optional

import pdfplumber

from app.services.standardization.normalizer import RawTransaction


DATE_PATTERNS = [
    r"\d{2}[/-]\d{2}[/-]\d{4}",
    r"\d{2}[/-]\d{2}[/-]\d{2}",
    r"\d{2}\s+\w{3}\s+\d{4}",
    r"\d{4}[/-]\d{2}[/-]\d{2}",
]

AMOUNT_PATTERN = re.compile(r"[\d,]+\.?\d{0,2}")


def parse_pdf(file_path: str) -> list[RawTransaction]:
    """Extract transactions from a text-native PDF bank statement."""
    transactions: list[RawTransaction] = []

    with pdfplumber.open(file_path) as pdf:
        for page_num, page in enumerate(pdf.pages):
            # Try table extraction first
            tables = page.extract_tables()
            if tables:
                for table in tables:
                    rows = _parse_table(table, page_num)
                    transactions.extend(rows)
            else:
                # Fall back to raw text parsing
                text = page.extract_text() or ""
                rows = _parse_text_lines(text, page_num)
                transactions.extend(rows)

    return transactions


def parse_pdf_text(file_path: str, max_pages: int = 3) -> str:
    """
    Extract raw text from first N pages of a PDF for enrichment.
    
    Used to extract bank name, account number, account holder, etc.
    
    Args:
        file_path: Path to PDF file
        max_pages: Maximum number of pages to extract text from (default 3)
        
    Returns:
        Concatenated raw text from all pages sampled
    """
    text_parts: list[str] = []
    try:
        with pdfplumber.open(file_path) as pdf:
            for page in pdf.pages[:max_pages]:
                page_text = page.extract_text()
                if page_text:
                    text_parts.append(page_text)
    except Exception:
        return ""
    return "\n".join(text_parts)


def _parse_table(table: list[list], page_num: int) -> list[RawTransaction]:
    """Parse a structured table extracted by pdfplumber."""
    transactions = []
    if not table or len(table) < 2:
        return transactions

    # Attempt to identify column roles from header row
    header = [str(c).lower() if c else "" for c in table[0]]
    col_map = _identify_columns(header)

    for row in table[1:]:
        if not row or all(c is None or str(c).strip() == "" for c in row):
            continue
        try:
            txn = _row_to_transaction(row, col_map)
            if txn:
                transactions.append(txn)
        except Exception:
            continue

    return transactions


def _identify_columns(header: list[str]) -> dict[str, int]:
    """Map column roles to their indices."""
    mapping: dict[str, int] = {}
    keywords = {
        "date":         ["date", "txn date", "transaction date", "value date"],
        "description":  ["description", "particulars", "narration", "remarks", "details"],
        "debit":        ["debit", "dr", "withdrawal", "amount dr"],
        "credit":       ["credit", "cr", "deposit", "amount cr"],
        "balance":      ["balance", "closing balance", "running balance"],
        "reference":    ["reference", "ref no", "chq no", "cheque", "utr"],
    }
    for col_name, aliases in keywords.items():
        for i, h in enumerate(header):
            if any(alias in h for alias in aliases):
                mapping[col_name] = i
                break
    return mapping


def _row_to_transaction(row: list, col_map: dict[str, int]) -> Optional[RawTransaction]:
    """Convert a table row to a RawTransaction."""
    def get(key: str) -> str:
        idx = col_map.get(key)
        if idx is not None and idx < len(row) and row[idx] is not None:
            return str(row[idx]).strip()
        return ""

    date_str = get("date")
    description = get("description")
    debit_str = get("debit")
    credit_str = get("credit")
    balance_str = get("balance")

    if not date_str and not description:
        return None

    return RawTransaction(
        raw_date=date_str,
        description=description,
        debit=_parse_amount(debit_str),
        credit=_parse_amount(credit_str),
        balance=_parse_amount(balance_str),
        reference=get("reference"),
        raw_text=" | ".join(str(c) for c in row if c),
    )


def _parse_text_lines(text: str, page_num: int) -> list[RawTransaction]:
    """Fallback: parse raw text lines looking for transaction patterns."""
    transactions = []
    date_re = re.compile("|".join(DATE_PATTERNS))

    for line in text.splitlines():
        line = line.strip()
        if not line or len(line) < 10:
            continue
        if date_re.search(line):
            amounts = AMOUNT_PATTERN.findall(line)
            if amounts:
                transactions.append(RawTransaction(
                    raw_date=date_re.search(line).group(),  # type: ignore
                    description=line,
                    debit=0.0,
                    credit=0.0,
                    balance=None,
                    raw_text=line,
                ))

    return transactions


def _parse_amount(s: str) -> float:
    """Clean and parse a currency string to float."""
    if not s:
        return 0.0
    s = re.sub(r"[^\d.]", "", s)
    try:
        return float(s) if s else 0.0
    except ValueError:
        return 0.0

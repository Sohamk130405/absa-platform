"""
Enrichment service: detect bank from statement text, resolve entities.
"""
from __future__ import annotations

import re
from typing import Optional

# ─── Bank detection ───────────────────────────────────────────────────────────

BANK_SIGNATURES: list[tuple[str, list[str]]] = [
    ("HDFC Bank",           ["HDFC BANK", "HDFC Bank Limited", "HDFCBANK"]),
    ("State Bank of India", ["STATE BANK OF INDIA", "SBI", "SBIN"]),
    ("ICICI Bank",          ["ICICI BANK", "ICICIBANK"]),
    ("Axis Bank",           ["AXIS BANK", "AXISBANK"]),
    ("Kotak Mahindra Bank", ["KOTAK MAHINDRA", "KOTAK BANK"]),
    ("Punjab National Bank",["PUNJAB NATIONAL", "PNB"]),
    ("Bank of Baroda",      ["BANK OF BARODA", "BOB"]),
    ("Canara Bank",         ["CANARA BANK"]),
    ("IndusInd Bank",       ["INDUSIND BANK", "INDUSIND"]),
    ("Yes Bank",            ["YES BANK"]),
    ("Federal Bank",        ["FEDERAL BANK"]),
    ("IDFC First Bank",     ["IDFC FIRST", "IDFC BANK"]),
]


def detect_bank(text: str) -> Optional[str]:
    """Try to detect the bank name from raw statement text."""
    upper_text = text.upper()
    for bank_name, signatures in BANK_SIGNATURES:
        if any(sig in upper_text for sig in signatures):
            return bank_name
    return None


# ─── Account number extraction ────────────────────────────────────────────────

ACCOUNT_NUMBER_RE = re.compile(
    r"(?:account\s*(?:no|number|#)[:.\s]*)"  # prefix label
    r"([Xx*\d]{8,20})",                        # account number (may be masked)
    re.IGNORECASE,
)

IFSC_RE = re.compile(r"\b([A-Z]{4}0[A-Z0-9]{6})\b")


def extract_account_number(text: str) -> Optional[str]:
    match = ACCOUNT_NUMBER_RE.search(text)
    return match.group(1) if match else None


def extract_ifsc(text: str) -> Optional[str]:
    match = IFSC_RE.search(text)
    return match.group(1) if match else None


def extract_account_holder(text: str) -> Optional[str]:
    """Try to extract account holder name from statement header."""
    patterns = [
        r"(?:account\s*holder|name|customer\s*name)[:.\s]+([A-Z][A-Z\s]{3,50})(?:\n|,|$)",
        r"(?:dear\s+)([A-Z][A-Z\s]{3,40})(?:,|\n)",
    ]
    for pat in patterns:
        match = re.search(pat, text, re.IGNORECASE)
        if match:
            return match.group(1).strip().title()
    return None


# ─── Statement period extraction ──────────────────────────────────────────────

PERIOD_RE = re.compile(
    r"(?:statement\s*period|from|period)[:.\s]+"
    r"(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})"
    r"\s*(?:to|-)\s*"
    r"(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})",
    re.IGNORECASE,
)


def extract_statement_period(text: str) -> tuple[Optional[str], Optional[str]]:
    """Extract (from_date, to_date) strings from statement text."""
    match = PERIOD_RE.search(text)
    if match:
        return match.group(1), match.group(2)
    return None, None


# ─── Full enrichment ──────────────────────────────────────────────────────────

def enrich_statement_metadata(raw_text: str) -> dict:
    """Extract all metadata from raw statement text."""
    return {
        "bank_detected":    detect_bank(raw_text),
        "account_number":   extract_account_number(raw_text),
        "account_holder":   extract_account_holder(raw_text),
        "ifsc_code":        extract_ifsc(raw_text),
        "period":           extract_statement_period(raw_text),
    }

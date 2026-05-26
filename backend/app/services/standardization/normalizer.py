"""
Standardize raw extracted transaction data into a canonical schema.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date
from typing import Optional

from dateutil import parser as dateparser


@dataclass
class RawTransaction:
    """Raw, un-normalized transaction as extracted from source."""
    raw_date: str = ""
    description: str = ""
    debit: float = 0.0
    credit: float = 0.0
    balance: Optional[float] = None
    reference: str = ""
    channel: str = ""
    counterparty: str = ""
    raw_text: str = ""


@dataclass
class NormalizedTransaction:
    """Canonical transaction schema."""
    txn_date: Optional[date] = None
    value_date: Optional[date] = None
    description: str = ""
    debit: float = 0.0
    credit: float = 0.0
    balance: Optional[float] = None
    counterparty_name: str = ""
    counterparty_account: str = ""
    channel: str = "OTHER"
    reference: str = ""
    transaction_type: str = ""
    raw_text: str = ""


# Channel detection patterns
CHANNEL_PATTERNS = {
    "NEFT":   [r"\bNEFT\b"],
    "RTGS":   [r"\bRTGS\b"],
    "IMPS":   [r"\bIMPS\b"],
    "UPI":    [r"\bUPI\b", r"@\w+", r"PhonePe|GPay|Paytm|BHIM"],
    "CASH":   [r"\bCASH\b", r"\bCASH (DEP|WD|WITHDRAWAL)\b"],
    "CHEQUE": [r"\bCHQ\b", r"\bCHEQUE\b", r"\bCHQ NO\b"],
    "ATM":    [r"\bATM\b", r"\bATW\b"],
}

ACCOUNT_RE = re.compile(r"\b\d{9,18}\b")
IFSC_RE = re.compile(r"\b[A-Z]{4}0[A-Z0-9]{6}\b")


def normalize(raw: RawTransaction) -> NormalizedTransaction:
    """Convert a raw transaction to the canonical form."""
    return NormalizedTransaction(
        txn_date=_parse_date(raw.raw_date),
        description=raw.description.strip(),
        debit=max(0.0, raw.debit),
        credit=max(0.0, raw.credit),
        balance=raw.balance,
        channel=_detect_channel(raw.description),
        reference=raw.reference.strip(),
        counterparty_name=_extract_counterparty(raw.description),
        counterparty_account=_extract_account(raw.description),
        transaction_type=_detect_type(raw),
        raw_text=raw.raw_text,
    )


def normalize_batch(raws: list[RawTransaction]) -> list[NormalizedTransaction]:
    return [normalize(r) for r in raws]


def _parse_date(raw: str) -> Optional[date]:
    if not raw or not raw.strip():
        return None
    try:
        return dateparser.parse(raw, dayfirst=True).date()
    except Exception:
        return None


def _detect_channel(description: str) -> str:
    upper = description.upper()
    for channel, patterns in CHANNEL_PATTERNS.items():
        for pat in patterns:
            if re.search(pat, upper, re.IGNORECASE):
                return channel
    return "OTHER"


def _extract_counterparty(description: str) -> str:
    """Heuristically extract counterparty name from description."""
    # UPI: "UPI/IMPS-Name/ref"
    upi_match = re.search(r"UPI[/-]([^/\-]+)", description, re.IGNORECASE)
    if upi_match:
        return upi_match.group(1).strip()
    # NEFT: "NEFT-BANK-Name-ref"
    neft_match = re.search(r"NEFT[/-]\w+[/-]([^/\-]+)", description, re.IGNORECASE)
    if neft_match:
        return neft_match.group(1).strip()
    return ""


def _extract_account(description: str) -> str:
    match = ACCOUNT_RE.search(description)
    return match.group() if match else ""


def _detect_type(raw: RawTransaction) -> str:
    if raw.debit > 0 and raw.credit == 0:
        return "DEBIT"
    if raw.credit > 0 and raw.debit == 0:
        return "CREDIT"
    return "MIXED"

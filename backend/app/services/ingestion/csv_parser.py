"""
Parse CSV bank statements into RawTransaction objects.
Handles various column naming conventions across banks.
"""
from __future__ import annotations

import re
from typing import Optional

import pandas as pd

from app.services.standardization.normalizer import RawTransaction

# Canonical column name aliases (lowercase)
COLUMN_ALIASES: dict[str, list[str]] = {
    "date": ["date", "txn date", "transaction date", "value date", "posting date",
             "trans. date", "trans date"],
    "description": ["description", "particulars", "narration", "remarks", "details",
                    "transaction remarks", "transaction details"],
    "debit": ["debit", "dr", "dr amount", "withdrawal", "withdrawal amt",
              "debit amount", "amount dr", "debit(inr)"],
    "credit": ["credit", "cr", "cr amount", "deposit", "deposit amt",
               "credit amount", "amount cr", "credit(inr)"],
    "balance": ["balance", "closing balance", "running balance", "available balance",
                "bal", "bal(inr)"],
    "reference": ["reference", "ref no", "ref no.", "chq no", "cheque no",
                  "utr", "transaction id", "txn id"],
    "channel": ["mode", "channel", "type", "transaction type", "txn type"],
}


def _normalize_col(name: str) -> str:
    return name.strip().lower().replace("\n", " ")


def _detect_columns(df_columns: list[str]) -> dict[str, str]:
    """Map canonical keys to actual DataFrame column names."""
    col_map: dict[str, str] = {}
    normalized = {_normalize_col(c): c for c in df_columns}

    for canonical, aliases in COLUMN_ALIASES.items():
        for alias in aliases:
            if alias in normalized:
                col_map[canonical] = normalized[alias]
                break

    return col_map


def _safe_float(val) -> float:
    if val is None or (isinstance(val, float) and pd.isna(val)):
        return 0.0
    cleaned = re.sub(r"[^\d.]", "", str(val))
    try:
        return float(cleaned) if cleaned else 0.0
    except ValueError:
        return 0.0


def parse_csv(file_path: str) -> list[RawTransaction]:
    """Parse a CSV bank statement file."""
    # Try multiple encodings
    df: Optional[pd.DataFrame] = None
    for encoding in ["utf-8", "latin-1", "cp1252"]:
        try:
            df = pd.read_csv(file_path, encoding=encoding, skipinitialspace=True,
                             skip_blank_lines=True)
            break
        except Exception:
            continue

    if df is None or df.empty:
        return []

    # Drop fully empty rows/columns
    df.dropna(how="all", inplace=True)
    df.columns = [str(c) for c in df.columns]

    col_map = _detect_columns(df.columns.tolist())
    transactions: list[RawTransaction] = []

    for _, row in df.iterrows():
        def get(key: str) -> str:
            col = col_map.get(key)
            if col and col in row.index:
                v = row[col]
                return str(v).strip() if v is not None and not (isinstance(v, float) and pd.isna(v)) else ""
            return ""

        date_str = get("date")
        description = get("description")
        if not date_str and not description:
            continue

        transactions.append(RawTransaction(
            raw_date=date_str,
            description=description,
            debit=_safe_float(row.get(col_map["debit"])) if "debit" in col_map else 0.0,
            credit=_safe_float(row.get(col_map["credit"])) if "credit" in col_map else 0.0,
            balance=_safe_float(row.get(col_map["balance"])) if "balance" in col_map else None,
            reference=get("reference"),
            channel=get("channel"),
            raw_text=" | ".join(str(v) for v in row.values if v and str(v).strip()),
        ))

    return transactions

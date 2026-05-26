"""
Parse Excel (.xlsx / .xls) bank statements.
Delegates to csv_parser after converting to DataFrame.
"""
from __future__ import annotations

import pandas as pd

from app.services.ingestion.csv_parser import _detect_columns, _safe_float, parse_csv
from app.services.standardization.normalizer import RawTransaction


def parse_excel(file_path: str) -> list[RawTransaction]:
    """Parse an Excel bank statement file."""
    try:
        # Read all sheets; use first non-empty sheet
        xl = pd.ExcelFile(file_path)
        df: pd.DataFrame | None = None

        for sheet in xl.sheet_names:
            candidate = xl.parse(sheet, skipinitialspace=True)
            if not candidate.empty and len(candidate.columns) >= 3:
                df = candidate
                break

        if df is None or df.empty:
            return []

        df.dropna(how="all", inplace=True)
        df.columns = [str(c) for c in df.columns]

        col_map = _detect_columns(df.columns.tolist())
        transactions: list[RawTransaction] = []

        for _, row in df.iterrows():
            def get(key: str) -> str:
                col = col_map.get(key)
                if col and col in row.index:
                    v = row[col]
                    return str(v).strip() if v is not None and not (
                        isinstance(v, float) and pd.isna(v)
                    ) else ""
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
                raw_text=" | ".join(
                    str(v) for v in row.values if v and str(v).strip()
                ),
            ))

        return transactions

    except Exception as e:
        raise RuntimeError(f"Excel parse error: {e}") from e

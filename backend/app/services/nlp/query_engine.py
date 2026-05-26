"""
Natural Language Query Engine.
Translates plain-English queries into parameterised SQLAlchemy filters.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Optional


@dataclass
class ParsedQuery:
    """Structured intent extracted from a natural language query."""
    min_amount: Optional[float] = None
    max_amount: Optional[float] = None
    channel: Optional[str] = None
    flag_types: list[str] = field(default_factory=list)
    min_risk: Optional[float] = None
    keywords: list[str] = field(default_factory=list)
    limit: int = 50
    order_by: str = "risk_score"
    order_desc: bool = True


# ─── Amount extraction ────────────────────────────────────────────────────────

_AMOUNT_MULTIPLIER = {
    "cr": 1_00_00_000, "crore": 1_00_00_000,
    "l": 1_00_000, "lakh": 1_00_000, "lac": 1_00_000,
    "k": 1_000, "thousand": 1_000,
}

_AMOUNT_RE = re.compile(
    r"(?:₹|rs\.?|inr)?\s*(\d+(?:\.\d+)?)\s*(cr|crore|l|lakh|lac|k|thousand)?",
    re.IGNORECASE,
)

def _extract_amount(text: str) -> Optional[float]:
    match = _AMOUNT_RE.search(text)
    if not match:
        return None
    value = float(match.group(1))
    unit = (match.group(2) or "").lower()
    multiplier = _AMOUNT_MULTIPLIER.get(unit, 1)
    return value * multiplier


# ─── Pattern rules ────────────────────────────────────────────────────────────

_CHANNEL_KEYWORDS = {
    "UPI":    ["upi", "phonepe", "gpay", "google pay", "paytm", "bhim"],
    "NEFT":   ["neft"],
    "RTGS":   ["rtgs"],
    "IMPS":   ["imps"],
    "CASH":   ["cash"],
    "CHEQUE": ["cheque", "chq", "check"],
    "ATM":    ["atm"],
}

_FLAG_KEYWORDS = {
    "structuring":         ["structuring", "smurfing", "threshold", "below limit"],
    "rapid_fund_movement": ["rapid", "fast", "quick movement", "same day", "48 hour"],
    "round_amount_bias":   ["round", "round number", "round amount"],
    "high_value_transfer": ["high value", "large transfer", "big amount"],
    "dormant_activation":  ["dormant", "inactive", "sudden activity"],
}

_RISK_KEYWORDS = {
    "high risk":    60,
    "critical":     80,
    "suspicious":   40,
    "flagged":      20,
}


def parse_nl_query(query: str) -> ParsedQuery:
    """Parse a natural language query into structured filters."""
    q = query.lower().strip()
    parsed = ParsedQuery()

    # ── Amount thresholds ─────────────────────────────────────────────────────
    above_match = re.search(r"(?:above|over|more than|greater than|exceeding)\s+(.+?)(?:\s|$)", q)
    below_match = re.search(r"(?:below|under|less than|lower than)\s+(.+?)(?:\s|$)", q)

    if above_match:
        amt = _extract_amount(above_match.group(1))
        if amt:
            parsed.min_amount = amt

    if below_match:
        amt = _extract_amount(below_match.group(1))
        if amt:
            parsed.max_amount = amt

    # ── Channel ───────────────────────────────────────────────────────────────
    for channel, keywords in _CHANNEL_KEYWORDS.items():
        if any(kw in q for kw in keywords):
            parsed.channel = channel
            break

    # ── Flag types ────────────────────────────────────────────────────────────
    for flag_type, keywords in _FLAG_KEYWORDS.items():
        if any(kw in q for kw in keywords):
            parsed.flag_types.append(flag_type)

    # ── Risk level ────────────────────────────────────────────────────────────
    for phrase, min_risk in _RISK_KEYWORDS.items():
        if phrase in q:
            parsed.min_risk = min_risk
            break

    # ── Sort order ────────────────────────────────────────────────────────────
    if "date" in q or "recent" in q or "latest" in q:
        parsed.order_by = "txn_date"
    elif "amount" in q:
        parsed.order_by = "amount"

    # ── Extract remaining keywords ────────────────────────────────────────────
    stop_words = {
        "show", "all", "me", "the", "a", "an", "and", "or", "of", "in",
        "on", "for", "with", "from", "to", "is", "are", "was", "were",
        "transactions", "transfer", "amount", "risk",
    }
    words = re.findall(r"\b[a-z]{3,}\b", q)
    parsed.keywords = [w for w in words if w not in stop_words][:5]

    return parsed


def build_filter_description(parsed: ParsedQuery) -> str:
    """Human-readable description of the parsed query for display."""
    parts = []
    if parsed.min_amount:
        parts.append(f"amount > ₹{parsed.min_amount:,.0f}")
    if parsed.max_amount:
        parts.append(f"amount < ₹{parsed.max_amount:,.0f}")
    if parsed.channel:
        parts.append(f"channel = {parsed.channel}")
    if parsed.flag_types:
        parts.append(f"flags: {', '.join(parsed.flag_types)}")
    if parsed.min_risk:
        parts.append(f"risk ≥ {parsed.min_risk}")
    return " | ".join(parts) if parts else "all transactions"

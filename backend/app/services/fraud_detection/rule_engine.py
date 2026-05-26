"""
Deterministic rule-based fraud detection engine.
Each rule returns a list of FlagResult instances.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import timedelta
from typing import Callable

from app.services.standardization.normalizer import NormalizedTransaction


@dataclass
class FlagResult:
    transaction_indices: list[int]   # which transactions triggered this flag
    flag_type: str
    severity: str                     # low | medium | high | critical
    confidence: float                 # 0.0 – 1.0
    rule_id: str
    description: str


# ─── Thresholds ───────────────────────────────────────────────────────────────
STRUCTURING_THRESHOLD = 50_000     # ₹50,000 (common reporting threshold)
STRUCTURING_WINDOW_DAYS = 3
STRUCTURING_MARGIN = 0.15          # within 15% below threshold

RAPID_WINDOW_HOURS = 48
RAPID_MIN_TRANSACTIONS = 3

HIGH_VALUE_THRESHOLD = 1_000_000   # ₹10L

ROUND_AMOUNT_THRESHOLD = 0.70      # 70% round amounts = suspicious


# ─── Rule implementations ─────────────────────────────────────────────────────

def rule_structuring(txns: list[NormalizedTransaction]) -> list[FlagResult]:
    """Detect transactions just below reporting threshold (smurfing)."""
    flags = []
    lower = STRUCTURING_THRESHOLD * (1 - STRUCTURING_MARGIN)
    upper = STRUCTURING_THRESHOLD * 0.99

    candidate_indices = [
        i for i, t in enumerate(txns)
        if lower <= (t.debit or t.credit) <= upper
    ]

    if not candidate_indices:
        return flags

    # Group candidates within rolling window
    groups: list[list[int]] = []
    current_group: list[int] = [candidate_indices[0]]

    for idx in candidate_indices[1:]:
        t_prev = txns[current_group[-1]]
        t_curr = txns[idx]
        if (t_prev.txn_date and t_curr.txn_date and
                (t_curr.txn_date - t_prev.txn_date).days <= STRUCTURING_WINDOW_DAYS):
            current_group.append(idx)
        else:
            groups.append(current_group)
            current_group = [idx]
    groups.append(current_group)

    for group in groups:
        if len(group) >= 2:
            total = sum(txns[i].debit or txns[i].credit for i in group)
            flags.append(FlagResult(
                transaction_indices=group,
                flag_type="structuring",
                severity="critical" if len(group) >= 4 else "high",
                confidence=min(0.95, 0.6 + len(group) * 0.08),
                rule_id="RULE_STRUCTURING_01",
                description=(
                    f"{len(group)} transactions totalling ₹{total:,.0f} "
                    f"found within {STRUCTURING_WINDOW_DAYS} days, "
                    f"each just below the ₹{STRUCTURING_THRESHOLD:,} threshold."
                ),
            ))

    return flags


def rule_rapid_movement(txns: list[NormalizedTransaction]) -> list[FlagResult]:
    """Detect rapid in-out: credit followed by equivalent debit within 48h."""
    flags = []
    credits = [(i, t) for i, t in enumerate(txns) if t.credit > 10_000]

    for ci, ct in credits:
        if not ct.txn_date:
            continue
        matched_debits = [
            i for i, t in enumerate(txns)
            if (t.debit > 0 and t.txn_date and
                0 <= (t.txn_date - ct.txn_date).days <= 2 and
                abs(t.debit - ct.credit) / ct.credit < 0.05)  # within 5%
        ]
        if matched_debits:
            flags.append(FlagResult(
                transaction_indices=[ci] + matched_debits,
                flag_type="rapid_fund_movement",
                severity="high",
                confidence=0.80,
                rule_id="RULE_RAPID_01",
                description=(
                    f"₹{ct.credit:,.0f} credited on {ct.txn_date} and "
                    f"equivalent amount debited within 48 hours."
                ),
            ))

    return flags


def rule_round_amount(txns: list[NormalizedTransaction]) -> list[FlagResult]:
    """Flag if >70% of transactions are suspiciously round numbers."""
    if len(txns) < 10:
        return []

    def is_round(amount: float) -> bool:
        return amount > 0 and amount % 1000 == 0

    amounts = [t.debit or t.credit for t in txns if (t.debit or t.credit) > 0]
    if not amounts:
        return []

    round_ratio = sum(1 for a in amounts if is_round(a)) / len(amounts)
    if round_ratio >= ROUND_AMOUNT_THRESHOLD:
        return [FlagResult(
            transaction_indices=list(range(len(txns))),
            flag_type="round_amount_bias",
            severity="medium",
            confidence=round_ratio,
            rule_id="RULE_ROUND_01",
            description=(
                f"{round_ratio:.0%} of transactions are exact round numbers "
                f"(multiples of ₹1,000) — statistically improbable in normal activity."
            ),
        )]
    return []


def rule_high_value(txns: list[NormalizedTransaction]) -> list[FlagResult]:
    """Flag single high-value transactions."""
    flags = []
    for i, t in enumerate(txns):
        amount = t.debit or t.credit
        if amount >= HIGH_VALUE_THRESHOLD:
            flags.append(FlagResult(
                transaction_indices=[i],
                flag_type="high_value_transfer",
                severity="high" if amount < 5_000_000 else "critical",
                confidence=1.0,
                rule_id="RULE_HIGHVAL_01",
                description=f"Single high-value transaction of ₹{amount:,.0f} detected.",
            ))
    return flags


def rule_dormant_activation(txns: list[NormalizedTransaction]) -> list[FlagResult]:
    """Detect sudden high activity after a dormant period (>60 days gap)."""
    if len(txns) < 3:
        return []

    sorted_txns = sorted(
        [(i, t) for i, t in enumerate(txns) if t.txn_date],
        key=lambda x: x[1].txn_date,  # type: ignore
    )

    for j in range(1, len(sorted_txns)):
        prev_idx, prev = sorted_txns[j - 1]
        curr_idx, curr = sorted_txns[j]
        gap = (curr.txn_date - prev.txn_date).days  # type: ignore
        if gap >= 60:
            # Check if high activity follows
            subsequent = [t for _, t in sorted_txns[j:j+5]]
            total_subsequent = sum(t.credit + t.debit for t in subsequent)
            if total_subsequent > 200_000:
                return [FlagResult(
                    transaction_indices=[curr_idx],
                    flag_type="dormant_activation",
                    severity="high",
                    confidence=0.75,
                    rule_id="RULE_DORMANT_01",
                    description=(
                        f"Account dormant for {gap} days, then ₹{total_subsequent:,.0f} "
                        f"transacted in subsequent activity."
                    ),
                )]
    return []


# ─── Engine entry point ───────────────────────────────────────────────────────

RULES: list[Callable] = [
    rule_structuring,
    rule_rapid_movement,
    rule_round_amount,
    rule_high_value,
    rule_dormant_activation,
]


def run_rules(txns: list[NormalizedTransaction]) -> list[FlagResult]:
    """Run all rules and return combined flag results."""
    results: list[FlagResult] = []
    for rule_fn in RULES:
        try:
            results.extend(rule_fn(txns))
        except Exception:
            continue
    return results

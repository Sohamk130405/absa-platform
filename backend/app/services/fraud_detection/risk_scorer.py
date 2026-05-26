"""
Aggregate rule-based and ML anomaly scores into a final risk score (0-100).
"""
from __future__ import annotations

from app.services.fraud_detection.rule_engine import FlagResult

SEVERITY_WEIGHTS = {
    "critical": 25,
    "high": 15,
    "medium": 8,
    "low": 3,
}

RULE_WEIGHT = 0.60
ML_WEIGHT = 0.40


def compute_transaction_risk(flags: list[FlagResult], ml_score: float = 0.0) -> float:
    """
    Compute per-transaction risk score (0-100).

    Args:
        flags: Rule engine flags for this transaction.
        ml_score: Anomaly score from ML model (0-1), higher = more anomalous.
    """
    if not flags and ml_score == 0:
        return 0.0

    # Rule contribution
    rule_contribution = min(100, sum(
        SEVERITY_WEIGHTS.get(f.severity, 0) * f.confidence for f in flags
    ))

    # ML contribution (0-1 → 0-100)
    ml_contribution = ml_score * 100

    score = (rule_contribution * RULE_WEIGHT) + (ml_contribution * ML_WEIGHT)
    return round(min(100.0, score), 2)


def compute_investigation_risk(transaction_scores: list[float]) -> float:
    """
    Compute overall investigation risk score (0-100) from transaction scores.
    Uses a weighted combination of max, 95th-percentile, and mean.
    """
    if not transaction_scores:
        return 0.0

    sorted_scores = sorted(transaction_scores, reverse=True)
    n = len(sorted_scores)

    max_score = sorted_scores[0]
    p95_score = sorted_scores[max(0, int(n * 0.05))]  # top 5%
    mean_score = sum(sorted_scores) / n
    flagged_ratio = sum(1 for s in sorted_scores if s > 20) / n

    score = (
        max_score * 0.35
        + p95_score * 0.30
        + mean_score * 0.15
        + flagged_ratio * 100 * 0.20
    )
    return round(min(100.0, score), 2)


def score_to_level(score: float) -> str:
    if score >= 80:
        return "critical"
    if score >= 60:
        return "high"
    if score >= 40:
        return "medium"
    if score >= 20:
        return "low"
    return "clean"

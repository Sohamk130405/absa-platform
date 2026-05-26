"""
ML-based anomaly detection using scikit-learn Isolation Forest.
Works unsupervised — no labelled fraud data needed.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler

from app.services.standardization.normalizer import NormalizedTransaction


@dataclass
class MLResult:
    transaction_index: int
    anomaly_score: float    # 0.0 (normal) → 1.0 (highly anomalous)
    is_anomaly: bool


# ─── Feature engineering ──────────────────────────────────────────────────────

def _build_features(txns: list[NormalizedTransaction]) -> pd.DataFrame:
    """Extract numeric features for each transaction."""
    records = []
    for t in txns:
        amount = t.debit or t.credit
        records.append({
            "amount": amount,
            "log_amount": np.log1p(amount),
            "is_debit": 1 if t.debit > 0 else 0,
            "is_credit": 1 if t.credit > 0 else 0,
            "is_round": 1 if amount > 0 and amount % 1000 == 0 else 0,
            "day_of_week": t.txn_date.weekday() if t.txn_date else -1,
            "day_of_month": t.txn_date.day if t.txn_date else -1,
            "month": t.txn_date.month if t.txn_date else -1,
            "is_weekend": 1 if t.txn_date and t.txn_date.weekday() >= 5 else 0,
            "channel_upi": 1 if t.channel == "UPI" else 0,
            "channel_cash": 1 if t.channel == "CASH" else 0,
            "channel_atm": 1 if t.channel == "ATM" else 0,
            "channel_neft": 1 if t.channel == "NEFT" else 0,
            "channel_rtgs": 1 if t.channel == "RTGS" else 0,
            "has_counterparty": 1 if t.counterparty_name or t.counterparty_account else 0,
            "desc_length": len(t.description) if t.description else 0,
        })

    df = pd.DataFrame(records)

    # Rolling features: 7-day transaction velocity
    df["rolling_count_7d"] = 0
    df["rolling_amount_7d"] = 0.0

    if any(t.txn_date for t in txns):
        dates = pd.to_datetime([t.txn_date for t in txns], errors="coerce")
        df["_date"] = dates
        for i in range(len(df)):
            if pd.isna(dates[i]):
                continue
            window = (dates[i] - dates).dt.days
            mask = (window >= 0) & (window <= 7)
            df.at[i, "rolling_count_7d"] = int(mask.sum())
            df.at[i, "rolling_amount_7d"] = float(df.loc[mask, "amount"].sum())
        df.drop(columns=["_date"], inplace=True)

    # Balance anomaly
    balances = [t.balance for t in txns]
    if any(b is not None for b in balances):
        bal_series = pd.Series([b if b is not None else np.nan for b in balances])
        df["balance_delta"] = bal_series.diff().abs().fillna(0)
    else:
        df["balance_delta"] = 0.0

    return df


# ─── Model ────────────────────────────────────────────────────────────────────

def run_isolation_forest(
    txns: list[NormalizedTransaction],
    contamination: float = 0.1,
    random_state: int = 42,
) -> list[MLResult]:
    """
    Run Isolation Forest on transaction features.

    Args:
        txns: List of normalized transactions.
        contamination: Estimated fraction of anomalies (0.05 – 0.3).
        random_state: For reproducibility.

    Returns:
        List of MLResult with per-transaction anomaly scores.
    """
    if len(txns) < 5:
        # Too few samples for meaningful ML
        return [MLResult(transaction_index=i, anomaly_score=0.0, is_anomaly=False)
                for i in range(len(txns))]

    df = _build_features(txns)

    # Drop any remaining NaN
    X = df.fillna(0).values.astype(float)

    # Scale features
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)

    # Fit Isolation Forest
    model = IsolationForest(
        n_estimators=200,
        contamination=contamination,
        max_features=min(X_scaled.shape[1], 8),
        bootstrap=True,
        random_state=random_state,
    )
    model.fit(X_scaled)

    # Raw scores: negative = anomaly, positive = normal
    raw_scores = model.score_samples(X_scaled)       # range: roughly -0.7 to 0.1
    predictions = model.predict(X_scaled)             # -1 = anomaly, 1 = normal

    # Normalise scores to 0.0 (normal) → 1.0 (anomalous)
    min_s, max_s = raw_scores.min(), raw_scores.max()
    if max_s == min_s:
        normalised = np.zeros_like(raw_scores)
    else:
        normalised = 1.0 - (raw_scores - min_s) / (max_s - min_s)

    results = []
    for i, (score, pred) in enumerate(zip(normalised, predictions)):
        results.append(MLResult(
            transaction_index=i,
            anomaly_score=float(round(score, 4)),
            is_anomaly=pred == -1,
        ))

    return results

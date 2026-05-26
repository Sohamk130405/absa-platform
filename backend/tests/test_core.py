"""
Basic tests for core services.
Run: pytest tests/ -v
"""
import pytest
from datetime import date


# ─── Security tests ───────────────────────────────────────────────────────────

def test_password_hash_and_verify():
    from app.core.security import get_password_hash, verify_password
    hashed = get_password_hash("mypassword123")
    assert verify_password("mypassword123", hashed)
    assert not verify_password("wrongpassword", hashed)


def test_access_token_creation_and_decode():
    from app.core.security import create_access_token, decode_token
    token = create_access_token("user-uuid-123")
    payload = decode_token(token)
    assert payload is not None
    assert payload["sub"] == "user-uuid-123"
    assert payload["type"] == "access"


def test_refresh_token_creation_and_decode():
    from app.core.security import create_refresh_token, decode_token
    token = create_refresh_token("user-uuid-456")
    payload = decode_token(token)
    assert payload is not None
    assert payload["sub"] == "user-uuid-456"
    assert payload["type"] == "refresh"


def test_invalid_token_returns_none():
    from app.core.security import decode_token
    assert decode_token("not.a.valid.token") is None
    assert decode_token("") is None


# ─── Normalizer tests ─────────────────────────────────────────────────────────

def test_normalize_basic_transaction():
    from app.services.standardization.normalizer import RawTransaction, normalize
    raw = RawTransaction(
        raw_date="15/03/2024",
        description="UPI/PhonePe-John Doe/9876543210",
        debit=5000.0,
        credit=0.0,
        balance=95000.0,
        raw_text="15/03/2024 | UPI payment | 5000 | 95000",
    )
    norm = normalize(raw)
    assert norm.txn_date == date(2024, 3, 15)
    assert norm.debit == 5000.0
    assert norm.credit == 0.0
    assert norm.channel == "UPI"
    assert norm.transaction_type == "DEBIT"


def test_normalize_amount_zero_protection():
    from app.services.standardization.normalizer import RawTransaction, normalize
    raw = RawTransaction(raw_date="01/01/2024", description="Test", debit=-100.0, credit=-50.0)
    norm = normalize(raw)
    assert norm.debit == 0.0
    assert norm.credit == 0.0


def test_channel_detection():
    from app.services.standardization.normalizer import _detect_channel
    assert _detect_channel("NEFT transfer to XYZ") == "NEFT"
    assert _detect_channel("RTGS payment received") == "RTGS"
    assert _detect_channel("ATM withdrawal") == "ATM"
    assert _detect_channel("CASH deposit") == "CASH"
    assert _detect_channel("UPI/GPay-John/ref123") == "UPI"
    assert _detect_channel("miscellaneous transaction") == "OTHER"


# ─── Rule engine tests ────────────────────────────────────────────────────────

def test_structuring_detection():
    from app.services.standardization.normalizer import NormalizedTransaction
    from app.services.fraud_detection.rule_engine import rule_structuring

    txns = [
        NormalizedTransaction(txn_date=date(2024, 1, 1), debit=48500.0),
        NormalizedTransaction(txn_date=date(2024, 1, 2), debit=49000.0),
        NormalizedTransaction(txn_date=date(2024, 1, 3), debit=49900.0),
    ]
    flags = rule_structuring(txns)
    assert len(flags) > 0
    assert flags[0].flag_type == "structuring"
    assert flags[0].severity in ("high", "critical")


def test_no_structuring_for_normal_transactions():
    from app.services.standardization.normalizer import NormalizedTransaction
    from app.services.fraud_detection.rule_engine import rule_structuring

    txns = [
        NormalizedTransaction(txn_date=date(2024, 1, 1), debit=10000.0),
        NormalizedTransaction(txn_date=date(2024, 1, 2), credit=25000.0),
        NormalizedTransaction(txn_date=date(2024, 1, 3), debit=75000.0),
    ]
    flags = rule_structuring(txns)
    assert len(flags) == 0


def test_high_value_detection():
    from app.services.standardization.normalizer import NormalizedTransaction
    from app.services.fraud_detection.rule_engine import rule_high_value

    txns = [
        NormalizedTransaction(debit=2_000_000.0),
        NormalizedTransaction(credit=500.0),
    ]
    flags = rule_high_value(txns)
    assert len(flags) == 1
    assert flags[0].flag_type == "high_value_transfer"


def test_round_amount_detection():
    from app.services.standardization.normalizer import NormalizedTransaction
    from app.services.fraud_detection.rule_engine import rule_round_amount

    # 80% round amounts — should trigger
    txns = [
        NormalizedTransaction(debit=float(d))
        for d in [10000, 20000, 50000, 100000, 30000, 25000, 15000, 12345, 11111, 99999]
    ]
    flags = rule_round_amount(txns)
    assert len(flags) > 0


# ─── Risk scorer tests ────────────────────────────────────────────────────────

def test_risk_score_zero_for_clean_transaction():
    from app.services.fraud_detection.risk_scorer import compute_transaction_risk
    assert compute_transaction_risk([], 0.0) == 0.0


def test_risk_score_scales_with_ml():
    from app.services.fraud_detection.risk_scorer import compute_transaction_risk
    score_low = compute_transaction_risk([], 0.1)
    score_high = compute_transaction_risk([], 0.9)
    assert score_high > score_low


def test_risk_level_mapping():
    from app.services.fraud_detection.risk_scorer import score_to_level
    assert score_to_level(85) == "critical"
    assert score_to_level(65) == "high"
    assert score_to_level(45) == "medium"
    assert score_to_level(25) == "low"
    assert score_to_level(5) == "clean"


# ─── NLP query engine tests ───────────────────────────────────────────────────

def test_nl_query_amount_above():
    from app.services.nlp.query_engine import parse_nl_query
    parsed = parse_nl_query("show all transactions above ₹1L")
    assert parsed.min_amount == 100_000.0


def test_nl_query_channel():
    from app.services.nlp.query_engine import parse_nl_query
    parsed = parse_nl_query("show all UPI transactions")
    assert parsed.channel == "UPI"


def test_nl_query_flag_type():
    from app.services.nlp.query_engine import parse_nl_query
    parsed = parse_nl_query("find structuring transactions")
    assert "structuring" in parsed.flag_types


def test_nl_query_risk():
    from app.services.nlp.query_engine import parse_nl_query
    parsed = parse_nl_query("high risk transactions above 50K")
    assert parsed.min_risk == 60
    assert parsed.min_amount == 50_000.0


# ─── Format detector tests ────────────────────────────────────────────────────

def test_csv_detected_from_extension():
    from app.services.ingestion.format_detector import detect_format, FileFormat
    import tempfile, os
    with tempfile.NamedTemporaryFile(suffix=".csv", delete=False) as f:
        f.write(b"date,description,debit,credit\n")
        f.flush()
        result = detect_format(f.name)
    os.unlink(f.name)
    assert result == FileFormat.CSV


def test_image_detected_from_extension():
    from app.services.ingestion.format_detector import detect_format, FileFormat
    import tempfile, os
    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as f:
        f.write(b"\x89PNG\r\n")
        f.flush()
        result = detect_format(f.name)
    os.unlink(f.name)
    assert result == FileFormat.IMAGE

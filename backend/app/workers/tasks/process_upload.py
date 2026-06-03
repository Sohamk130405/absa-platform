"""
Celery task: full pipeline from uploaded file → stored analysis results.
Pipeline:
  1. Detect file format
  2. Parse/OCR → RawTransaction list
  3. Normalise → NormalizedTransaction list
  4. Persist transactions to DB
  5. Run rule engine → TransactionFlag records
  6. Run ML anomaly detector → update risk scores
  7. Compute investigation risk score
  8. Create Alert records for high-severity flags
  9. Mark investigation as complete
"""
from __future__ import annotations
import logging
from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import settings
from app.workers.celery_app import celery_app

logger = logging.getLogger(__name__)
sync_engine = create_engine(settings.DATABASE_URL_SYNC, pool_pre_ping=True)
SyncSession = sessionmaker(bind=sync_engine)


@celery_app.task(bind=True, name="process_upload", max_retries=2)
def process_upload(self, statement_id: str):
    logger.info(f"[process_upload] Starting for statement {statement_id}")
    with SyncSession() as db:
        try:
            _run_pipeline(db, statement_id, self)
        except Exception as exc:
            logger.exception(f"Pipeline failed for {statement_id}: {exc}")
            _mark_failed(db, statement_id, str(exc))
            raise self.retry(exc=exc, countdown=30)
    return {"status": "complete", "statement_id": statement_id}


def _run_pipeline(db: Session, statement_id: str, task):
    from app.models.statement import Statement
    from app.models.investigation import Investigation, InvestigationStatus
    from app.models.account import Account
    from app.models.transaction import Transaction, TransactionFlag
    from app.models.alert import Alert

    stmt = db.query(Statement).filter(Statement.id == UUID(statement_id)).first()
    if not stmt:
        raise ValueError(f"Statement {statement_id} not found")

    _update_state(task, "detecting_format")
    from app.services.ingestion.format_detector import detect_format, FileFormat
    fmt = detect_format(stmt.file_path)

    raw_txns = []
    if fmt == FileFormat.PDF_NATIVE:
        from app.services.ingestion.pdf_parser import parse_pdf
        raw_txns = parse_pdf(stmt.file_path)
    elif fmt in (FileFormat.PDF_SCANNED, FileFormat.IMAGE):
        from app.services.ingestion.ocr_engine import ocr_file
        raw_txns = ocr_file(stmt.file_path)
    elif fmt == FileFormat.CSV:
        from app.services.ingestion.csv_parser import parse_csv
        raw_txns = parse_csv(stmt.file_path)
    elif fmt == FileFormat.EXCEL:
        from app.services.ingestion.excel_parser import parse_excel
        raw_txns = parse_excel(stmt.file_path)

    logger.info(f"Extracted {len(raw_txns)} raw transactions")
    _update_state(task, "normalising")

    from app.services.standardization.normalizer import normalize_batch
    norm_txns = normalize_batch(raw_txns)

    # Validate balance continuity
    from app.services.ingestion.validator import validate_balance_continuity
    validation = validate_balance_continuity(norm_txns)
    if not validation.is_valid and validation.confidence < 0.7:
        logger.warning(f"Balance validation failed with low confidence: {validation.details}")
    else:
        logger.info(f"Balance validation passed. Confidence: {validation.confidence:.2f}")

    # Enrichment: extract bank, account info from first page
    _update_state(task, "enriching")
    raw_text = ""
    if fmt == FileFormat.PDF_NATIVE:
        from app.services.ingestion.pdf_parser import parse_pdf_text
        raw_text = parse_pdf_text(stmt.file_path)
    elif fmt == FileFormat.PDF_SCANNED or fmt == FileFormat.IMAGE:
        from app.services.ingestion.ocr_engine import ocr_file_text
        raw_text = ocr_file_text(stmt.file_path)
    
    from app.services.standardization.enrichment import (
        detect_bank,
        extract_account_number,
        extract_ifsc,
        extract_account_holder,
    )
    
    bank_name = detect_bank(raw_text) if raw_text else None
    account_number = extract_account_number(raw_text) if raw_text else None
    account_holder = extract_account_holder(raw_text) if raw_text else None
    ifsc_code = extract_ifsc(raw_text) if raw_text else None
    
    stmt.bank_detected = bank_name

    inv_id = stmt.investigation_id
    account = db.query(Account).filter(Account.investigation_id == inv_id).first()
    if not account:
        account = Account(investigation_id=inv_id)
        db.add(account)
        db.flush()

    # Update account with enrichment data
    if account_number:
        account.account_number = account_number
    if account_holder:
        account.account_holder = account_holder
    if ifsc_code:
        account.ifsc_code = ifsc_code
    if bank_name:
        account.bank_name = bank_name

    _update_state(task, "persisting_transactions")
    db_txns: list[Transaction] = []
    for nt in norm_txns:
        txn = Transaction(
            statement_id=stmt.id, account_id=account.id,
            txn_date=nt.txn_date, value_date=nt.value_date,
            description=nt.description, debit=nt.debit, credit=nt.credit,
            balance=nt.balance, counterparty_name=nt.counterparty_name,
            counterparty_account=nt.counterparty_account,
            channel=nt.channel, reference=nt.reference,
            transaction_type=nt.transaction_type, raw_text=nt.raw_text,
        )
        db.add(txn)
        db_txns.append(txn)
    db.flush()

    stmt.parsed_at = datetime.now(timezone.utc)
    stmt.transaction_count = len(db_txns)
    db.flush()

    _update_state(task, "fraud_detection")
    from app.services.fraud_detection.rule_engine import run_rules
    flag_results = run_rules(norm_txns)
    txn_flags: dict[int, list] = {}
    for flag in flag_results:
        for idx in flag.transaction_indices:
            txn_flags.setdefault(idx, []).append(flag)

    _update_state(task, "ml_analysis")
    from app.services.fraud_detection.ml_detector import run_isolation_forest
    ml_results = run_isolation_forest(norm_txns)
    ml_score_map = {r.transaction_index: r.anomaly_score for r in ml_results}

    from app.services.fraud_detection.risk_scorer import compute_transaction_risk, compute_investigation_risk
    txn_scores: list[float] = []
    for i, txn in enumerate(db_txns):
        flags_for_txn = txn_flags.get(i, [])
        risk = compute_transaction_risk(flags_for_txn, ml_score_map.get(i, 0.0))
        txn.risk_score = risk
        txn_scores.append(risk)
        for flag in flags_for_txn:
            db.add(TransactionFlag(
                transaction_id=txn.id, flag_type=flag.flag_type,
                severity=flag.severity, confidence=flag.confidence,
                rule_id=flag.rule_id, description=flag.description,
            ))
    db.flush()

    account.total_credit = sum(t.credit for t in norm_txns)
    account.total_debit = sum(t.debit for t in norm_txns)
    account.risk_score = compute_investigation_risk(txn_scores)

    inv = db.query(Investigation).filter(Investigation.id == inv_id).first()
    if inv:
        inv.risk_score = compute_investigation_risk(txn_scores)
        inv.status = InvestigationStatus.COMPLETE
        inv.summary = (
            f"Analysed {len(db_txns)} transactions. "
            f"{sum(1 for s in txn_scores if s >= 60)} high-risk flagged. "
            f"Overall risk score: {inv.risk_score:.0f}/100."
        )

    for flag in flag_results:
        if flag.severity in ("critical", "high"):
            db.add(Alert(
                investigation_id=inv_id, alert_type=flag.flag_type,
                severity=flag.severity,
                title=f"{flag.flag_type.replace('_', ' ').title()} Detected",
                description=flag.description,
            ))
    db.commit()
    logger.info(f"[process_upload] Complete for statement {statement_id}")
    
    # Store file in MinIO after successful processing
    try:
        _update_state(task, "storing_file")
        from app.services.storage import get_storage
        storage = get_storage()
        object_name = f"statements/{stmt.id}/{stmt.filename}"
        storage.upload_file(stmt.file_path, object_name)
        logger.info(f"Stored processed file in MinIO: {object_name}")
    except Exception as exc:
        logger.warning(f"Failed to store file in MinIO: {exc}. Continuing with local storage.")


def _update_state(task, step: str):
    try:
        task.update_state(state="PROGRESS", meta={"step": step})
    except Exception:
        pass


def _mark_failed(db: Session, statement_id: str, error: str):
    try:
        from app.models.statement import Statement
        from app.models.investigation import Investigation, InvestigationStatus
        stmt = db.query(Statement).filter(Statement.id == UUID(statement_id)).first()
        if stmt:
            inv = db.query(Investigation).filter(Investigation.id == stmt.investigation_id).first()
            if inv:
                inv.status = InvestigationStatus.FAILED
                inv.summary = f"Processing failed: {error}"
                db.commit()
    except Exception:
        pass

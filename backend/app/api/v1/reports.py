"""Reports API — generate and download PDF evidence reports."""
import os
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.core.database import get_db
from app.core.dependencies import get_current_active_user
from app.core.config import settings
from app.models.user import User
from app.models.investigation import Investigation
from app.models.account import Account
from app.models.transaction import Transaction, TransactionFlag
from app.models.statement import Statement
from app.models.alert import Alert

router = APIRouter()


@router.post("/investigations/{investigation_id}/report")
async def generate_report(
    investigation_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    inv_result = await db.execute(
        select(Investigation).where(
            Investigation.id == investigation_id,
            Investigation.user_id == current_user.id,
        )
    )
    investigation = inv_result.scalar_one_or_none()
    if not investigation:
        raise HTTPException(status_code=404, detail="Investigation not found")

    acc_result = await db.execute(
        select(Account).where(Account.investigation_id == investigation_id)
    )
    accounts = acc_result.scalars().all()

    txn_result = await db.execute(
        select(Transaction)
        .join(Statement, Transaction.statement_id == Statement.id)
        .where(Statement.investigation_id == investigation_id)
        .options(selectinload(Transaction.flags))
        .order_by(Transaction.txn_date.asc().nullslast())
    )
    transactions = txn_result.scalars().all()

    alert_result = await db.execute(
        select(Alert).where(Alert.investigation_id == investigation_id)
    )
    alerts = alert_result.scalars().all()

    # Prepare dicts for report generator
    inv_dict = {
        "id": str(investigation.id),
        "name": investigation.name,
        "status": investigation.status,
        "risk_score": investigation.risk_score,
        "summary": investigation.summary,
        "created_at": str(investigation.created_at),
    }
    acc_dicts = [
        {"account_number": a.account_number, "account_holder": a.account_holder,
         "bank_name": a.bank_name, "total_credit": a.total_credit,
         "total_debit": a.total_debit, "risk_score": a.risk_score}
        for a in accounts
    ]
    txn_dicts = [
        {"txn_date": str(t.txn_date), "description": t.description,
         "debit": t.debit, "credit": t.credit, "balance": t.balance,
         "channel": t.channel, "risk_score": t.risk_score}
        for t in transactions
    ]
    flag_dicts = [
        {"flag_type": a.alert_type, "severity": a.severity, "description": a.description}
        for a in alerts
    ]

    from app.services.report.generator import generate_report as gen_pdf

    report_id = str(uuid4())
    output_dir = os.path.join(settings.UPLOAD_DIR, "reports")
    os.makedirs(output_dir, exist_ok=True)
    output_path = os.path.join(output_dir, f"{report_id}.pdf")

    gen_pdf(
        investigation=inv_dict,
        accounts=acc_dicts,
        transactions=txn_dicts,
        flags=flag_dicts,
        output_path=output_path,
    )

    return {"report_id": report_id, "message": "Report generated successfully"}


@router.get("/reports/{report_id}/download")
async def download_report(
    report_id: str,
    current_user: User = Depends(get_current_active_user),
):
    # Sanitise
    if "/" in report_id or ".." in report_id:
        raise HTTPException(status_code=400, detail="Invalid report ID")

    file_path = os.path.join(settings.UPLOAD_DIR, "reports", f"{report_id}.pdf")
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="Report not found")

    return FileResponse(
        path=file_path,
        media_type="application/pdf",
        filename=f"absa-report-{report_id[:8]}.pdf",
    )

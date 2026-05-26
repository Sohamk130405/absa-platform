"""Graph API — returns Cytoscape.js JSON for fund flow visualization."""
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.database import get_db
from app.core.dependencies import get_current_active_user
from app.models.user import User
from app.models.investigation import Investigation
from app.models.account import Account
from app.models.transaction import Transaction
from app.models.statement import Statement

router = APIRouter()


@router.get("/investigations/{investigation_id}/graph")
async def get_fund_flow_graph(
    investigation_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    inv = await db.execute(
        select(Investigation).where(
            Investigation.id == investigation_id,
            Investigation.user_id == current_user.id,
        )
    )
    if not inv.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Investigation not found")

    # Fetch accounts
    acc_result = await db.execute(
        select(Account).where(Account.investigation_id == investigation_id)
    )
    accounts = acc_result.scalars().all()

    # Fetch transactions
    txn_result = await db.execute(
        select(Transaction)
        .join(Statement, Transaction.statement_id == Statement.id)
        .where(Statement.investigation_id == investigation_id)
    )
    transactions = txn_result.scalars().all()

    # Build graph
    from app.services.graph.builder import build_graph, analyze_graph, to_cytoscape

    acc_dicts = [
        {
            "id": str(a.id),
            "account_holder": a.account_holder,
            "account_number": a.account_number,
            "bank_name": a.bank_name,
            "risk_score": a.risk_score,
            "total_credit": a.total_credit,
            "total_debit": a.total_debit,
        }
        for a in accounts
    ]

    txn_dicts = [
        {
            "account_id": str(t.account_id) if t.account_id else None,
            "counterparty_account": t.counterparty_account,
            "debit": t.debit,
            "credit": t.credit,
            "channel": t.channel,
            "txn_date": t.txn_date,
        }
        for t in transactions
        if t.counterparty_account
    ]

    G = build_graph(acc_dicts, txn_dicts)
    analysis = analyze_graph(G)
    cytoscape_data = to_cytoscape(G, analysis)

    return {
        "elements": cytoscape_data,
        "node_count": G.number_of_nodes(),
        "edge_count": G.number_of_edges(),
        "circular_groups": analysis.get("circular_groups", []),
    }

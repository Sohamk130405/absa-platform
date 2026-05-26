#!/usr/bin/env python3
"""
Seed script: creates a demo user, investigations, and synthetic transactions.
Run: python seed.py

Requires DATABASE_URL_SYNC to be set in environment or .env file.
"""
import os
import random
import sys
import uuid
from datetime import date, timedelta
from pathlib import Path

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent / "backend"))

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

load_dotenv()

DATABASE_URL = os.getenv(
    "DATABASE_URL_SYNC",
    "postgresql://absa_user:absa_password@localhost:5432/absa_db",
)

engine = create_engine(DATABASE_URL)
Session = sessionmaker(bind=engine)

DEMO_EMAIL = "demo@absa-platform.com"
LEGACY_DEMO_EMAIL = "demo@absa.local"

CHANNELS = ["NEFT", "RTGS", "IMPS", "UPI", "CASH", "CHEQUE", "ATM"]
COUNTERPARTIES = [
    "Raj Enterprises",
    "M/s Sharma Trading",
    "ABC Exports Pvt Ltd",
    "XYZ Solutions",
    "Global Imports",
    "Mehta & Sons",
    "National Foods Ltd",
    "Prime Logistics",
    "Quick Transfers",
    "Srinivas & Co",
]


def random_date(start: date, end: date) -> date:
    delta = (end - start).days
    return start + timedelta(days=random.randint(0, delta))


def make_transactions(statement_id: str, account_id: str, count: int = 80):
    from app.models.transaction import Transaction

    start = date(2024, 1, 1)
    end = date(2024, 6, 30)
    txns = []

    for _ in range(count):
        is_credit = random.random() < 0.45
        r = random.random()
        if r < 0.05:
            amount = random.choice([49000, 49500, 48000, 49900])
        elif r < 0.10:
            amount = random.choice([100000, 500000, 1000000])
        else:
            amount = round(random.uniform(500, 200000), 2)

        txns.append(
            Transaction(
                id=uuid.uuid4(),
                statement_id=uuid.UUID(statement_id),
                account_id=uuid.UUID(account_id),
                txn_date=random_date(start, end),
                description=f"Transfer to/from {random.choice(COUNTERPARTIES)}",
                debit=0.0 if is_credit else amount,
                credit=amount if is_credit else 0.0,
                balance=round(random.uniform(10000, 500000), 2),
                counterparty_name=random.choice(COUNTERPARTIES),
                counterparty_account=f"{random.randint(10**11, 10**12 - 1)}",
                channel=random.choice(CHANNELS),
                reference=f"TXN{random.randint(100000, 999999)}",
                risk_score=0.0,
            )
        )

    return txns


def seed():
    from app.core.security import get_password_hash
    from app.models.account import Account
    from app.models.investigation import Investigation, InvestigationStatus
    from app.models.statement import FileType, Statement
    from app.models.user import User

    with Session() as db:
        existing = db.query(User).filter(User.email == DEMO_EMAIL).first()
        if existing:
            print("Demo user already exists. Skipping seed.")
            print(f"  Login: {DEMO_EMAIL} / demo1234")
            return

        legacy = db.query(User).filter(User.email == LEGACY_DEMO_EMAIL).first()
        if legacy:
            legacy.email = DEMO_EMAIL
            db.commit()
            print("Updated legacy demo user email.")
            print(f"  Login: {DEMO_EMAIL} / demo1234")
            return

        print("Creating demo user...")
        user = User(
            id=uuid.uuid4(),
            email=DEMO_EMAIL,
            full_name="Demo Investigator",
            password_hash=get_password_hash("demo1234"),
            role="investigator",
        )
        db.add(user)
        db.flush()

        print("Creating demo investigations...")
        investigations_data = [
            (
                "Case #2024-001 - Suspected Structuring",
                "HDFC bank account with suspicious sub-threshold transactions.",
                78.5,
            ),
            (
                "Case #2024-002 - Mule Account Analysis",
                "Multiple accounts receiving and forwarding funds rapidly.",
                85.2,
            ),
            (
                "Case #2024-003 - Corporate Layering",
                "Complex fund routing through shell entities.",
                62.1,
            ),
        ]

        for name, desc, risk in investigations_data:
            inv_id = uuid.uuid4()
            inv = Investigation(
                id=inv_id,
                user_id=user.id,
                name=name,
                description=desc,
                status=InvestigationStatus.COMPLETE,
                risk_score=risk,
                summary=(
                    f"Analysis complete. Risk score {risk:.0f}/100. "
                    f"Multiple fraud indicators detected."
                ),
            )
            db.add(inv)
            db.flush()

            stmt = Statement(
                id=uuid.uuid4(),
                investigation_id=inv_id,
                filename=f"demo_{str(inv_id)[:8]}.csv",
                original_filename="bank_statement_Q1_2024.csv",
                file_type=FileType.CSV,
                file_path="/demo/placeholder.csv",
                transaction_count=80,
            )
            db.add(stmt)
            db.flush()

            account = Account(
                id=uuid.uuid4(),
                investigation_id=inv_id,
                account_number=f"{random.randint(10**11, 10**12 - 1)}",
                account_holder=f"Demo Entity {random.randint(1, 99)}",
                bank_name="HDFC Bank",
                ifsc_code="HDFC0001234",
                account_type="current",
                total_credit=random.uniform(500000, 5000000),
                total_debit=random.uniform(400000, 4800000),
                risk_score=risk,
            )
            db.add(account)
            db.flush()

            txns = make_transactions(str(stmt.id), str(account.id), count=80)
            for txn in txns:
                db.add(txn)

            print(f"  OK {name} ({len(txns)} transactions)")

        db.commit()
        print("\nSeed complete!")
        print(f"  Login: {DEMO_EMAIL} / demo1234")
        print("  URL:   http://localhost")


if __name__ == "__main__":
    seed()

from datetime import datetime, timedelta, timezone
from decimal import Decimal

from sqlalchemy import select

from app.modules.accounts.models import WalletAccount
from app.modules.customers.models import Customer
from app.modules.fraud.service import evaluate_transaction
from app.modules.transactions.models import Transaction, TransactionType


def test_fraud_rules_raise_score_and_alert(reset_database, db_session_factory):
    with db_session_factory() as session:
        customer = session.scalar(select(Customer).where(Customer.external_customer_ref == "CUST-1001"))
        beneficiary = session.scalar(select(Customer).where(Customer.external_customer_ref == "CUST-1002"))
        source_account = session.scalar(select(WalletAccount).where(WalletAccount.customer_id == customer.id))
        destination_account = session.scalar(select(WalletAccount).where(WalletAccount.customer_id == beneficiary.id))

        now = datetime.now(timezone.utc)
        for index in range(3):
            session.add(
                Transaction(
                    external_transaction_id=f"TX-RULE-{index}",
                    transaction_type=TransactionType.P2P_TRANSFER.value,
                    amount=Decimal("1200000.00"),
                    fee_amount=Decimal("500.00"),
                    source_account_id=source_account.id,
                    destination_account_id=destination_account.id,
                    initiated_by_customer_id=customer.id,
                    beneficiary_customer_id=beneficiary.id,
                    device_id=f"device-risk-{index}",
                    location_country="KE",
                    location_city="Nairobi",
                    occurred_at=now + timedelta(minutes=index),
                    sim_swap_flag=True,
                )
            )
        session.commit()

        transaction = session.scalar(
            select(Transaction).where(Transaction.external_transaction_id == "TX-RULE-2")
        )
        assessment = evaluate_transaction(session, transaction.id)
        session.commit()

        assert assessment.total_score >= 70
        assert assessment.risk_level in {"high", "critical"}

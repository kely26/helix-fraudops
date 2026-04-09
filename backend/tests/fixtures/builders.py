from __future__ import annotations

from datetime import datetime, timedelta, timezone
from decimal import Decimal
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.accounts.models import WalletAccount
from app.modules.customers.models import Customer
from app.modules.transactions.models import Transaction, TransactionStatus, TransactionType
from app.modules.users.models import User


def get_user_by_email(session: Session, email: str) -> User:
    user = session.scalar(select(User).where(User.email == email))
    if user is None:
        raise AssertionError(f"Expected seeded user '{email}' to exist.")
    return user


def get_customer_by_ref(session: Session, external_customer_ref: str) -> Customer:
    customer = session.scalar(
        select(Customer).where(Customer.external_customer_ref == external_customer_ref)
    )
    if customer is None:
        raise AssertionError(f"Expected seeded customer '{external_customer_ref}' to exist.")
    return customer


def get_wallet_by_customer_ref(session: Session, external_customer_ref: str) -> WalletAccount:
    customer = get_customer_by_ref(session, external_customer_ref)
    wallet = session.scalar(select(WalletAccount).where(WalletAccount.customer_id == customer.id))
    if wallet is None:
        raise AssertionError(
            f"Expected seeded wallet for customer '{external_customer_ref}' to exist."
        )
    return wallet


def get_transaction_by_external_id(session: Session, external_transaction_id: str) -> Transaction | None:
    return session.scalar(
        select(Transaction).where(Transaction.external_transaction_id == external_transaction_id)
    )


def build_transaction_ingest_payload(
    *,
    source_account_id: str,
    destination_account_id: str,
    external_transaction_id: str | None = None,
    amount: Decimal = Decimal("320000.00"),
    currency: str = "UGX",
    channel: str = "mobile_app",
    telecom_provider: str = "Airtel Money",
    timestamp: datetime | None = None,
    location_country: str = "UG",
    location_city: str = "Kampala",
    sim_swap_flag: bool = False,
) -> dict[str, object]:
    effective_timestamp = timestamp or datetime.now(timezone.utc)
    return {
        "external_transaction_id": external_transaction_id or f"TX-FIXTURE-{uuid4().hex[:10].upper()}",
        "transaction_type": TransactionType.P2P_TRANSFER.value,
        "status": TransactionStatus.COMPLETED.value,
        "currency": currency,
        "amount": str(amount),
        "fee_amount": "500.00",
        "sender": {"account_id": source_account_id},
        "receiver": {"account_id": destination_account_id},
        "device_id": f"fixture-device-{uuid4().hex[:8]}",
        "timestamp": effective_timestamp.isoformat(),
        "telecom_provider": telecom_provider,
        "channel": channel,
        "geolocation": {
            "country_code": location_country,
            "city": location_city,
            "source_type": "ip_geo",
        },
        "sim_swap_flag": sim_swap_flag,
        "ingestion_metadata": {"source": "pytest-fixture"},
    }


def build_legacy_transaction_ingest_payload(
    *,
    source_account_id: str,
    destination_account_id: str,
    external_transaction_id: str | None = None,
    amount: Decimal = Decimal("320000.00"),
    provider: str = "Airtel Money",
    occurred_at: datetime | None = None,
) -> dict[str, object]:
    effective_occurred_at = occurred_at or datetime.now(timezone.utc)
    return {
        "external_transaction_id": external_transaction_id or f"TX-LEGACY-{uuid4().hex[:10].upper()}",
        "transaction_type": TransactionType.P2P_TRANSFER.value,
        "status": TransactionStatus.COMPLETED.value,
        "currency": "UGX",
        "amount": str(amount),
        "fee_amount": "500.00",
        "provider": provider,
        "source_account_id": source_account_id,
        "destination_account_id": destination_account_id,
        "device_id": f"legacy-device-{uuid4().hex[:8]}",
        "occurred_at": effective_occurred_at.isoformat(),
        "location_country": "KE",
        "location_city": "Nairobi",
        "location_source": "ip_geo",
        "raw_provider_payload": {},
        "sim_swap_flag": True,
        "ingestion_metadata": {"source": "pytest-legacy"},
    }


def create_transaction(
    session: Session,
    *,
    source_customer_ref: str = "CUST-1001",
    destination_customer_ref: str = "CUST-1002",
    external_transaction_id: str | None = None,
    amount: Decimal = Decimal("1200000.00"),
    occurred_at: datetime | None = None,
    location_country: str = "UG",
    location_city: str = "Kampala",
    device_id: str | None = None,
    sim_swap_flag: bool = False,
    transaction_type: str = TransactionType.P2P_TRANSFER.value,
) -> Transaction:
    source_customer = get_customer_by_ref(session, source_customer_ref)
    destination_customer = get_customer_by_ref(session, destination_customer_ref)
    source_account = get_wallet_by_customer_ref(session, source_customer_ref)
    destination_account = get_wallet_by_customer_ref(session, destination_customer_ref)
    transaction = Transaction(
        external_transaction_id=external_transaction_id or f"TX-BUILDER-{uuid4().hex[:10].upper()}",
        transaction_type=transaction_type,
        status=TransactionStatus.COMPLETED.value,
        amount=amount,
        fee_amount=Decimal("500.00"),
        source_account_id=source_account.id,
        destination_account_id=destination_account.id,
        initiated_by_customer_id=source_customer.id,
        beneficiary_customer_id=destination_customer.id,
        device_id=device_id or f"builder-device-{uuid4().hex[:8]}",
        location_country=location_country,
        location_city=location_city,
        occurred_at=occurred_at or datetime.now(timezone.utc),
        sim_swap_flag=sim_swap_flag,
    )
    session.add(transaction)
    session.flush()
    return transaction


def create_repeated_transfer_sequence(
    session: Session,
    *,
    source_customer_ref: str = "CUST-1001",
    destination_customer_ref: str = "CUST-1002",
    repeat_count: int = 3,
    amount: Decimal = Decimal("1200000.00"),
    start_at: datetime | None = None,
    location_countries: list[str] | None = None,
    sim_swap_flag: bool = False,
    device_prefix: str = "fixture-sequence",
) -> Transaction:
    effective_start_at = start_at or (datetime.now(timezone.utc) - timedelta(minutes=repeat_count))
    countries = location_countries or ["UG"] * repeat_count
    last_transaction: Transaction | None = None
    for index in range(repeat_count):
        last_transaction = create_transaction(
            session,
            source_customer_ref=source_customer_ref,
            destination_customer_ref=destination_customer_ref,
            external_transaction_id=f"TX-SEQUENCE-{uuid4().hex[:8].upper()}-{index}",
            amount=amount,
            occurred_at=effective_start_at + timedelta(minutes=index),
            location_country=countries[min(index, len(countries) - 1)],
            location_city="Kampala" if countries[min(index, len(countries) - 1)] == "UG" else "Nairobi",
            device_id=f"{device_prefix}-{index}",
            sim_swap_flag=sim_swap_flag,
        )
    if last_transaction is None:
        raise AssertionError("Repeated transfer sequence must create at least one transaction.")
    session.commit()
    return last_transaction

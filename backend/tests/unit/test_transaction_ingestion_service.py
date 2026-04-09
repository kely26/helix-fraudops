from datetime import datetime, timezone
from decimal import Decimal

import pytest
from sqlalchemy import select

from app.core.exceptions import APIError
from app.modules.accounts.models import WalletAccount
from app.modules.transactions.schemas import TransactionIngestRequest
from app.modules.transactions.service import ingest_transaction
from app.modules.users.models import User


def _build_payload(source_account_id: str, destination_account_id: str) -> TransactionIngestRequest:
    return TransactionIngestRequest.model_validate(
        {
            "external_transaction_id": "TX-SVC-001",
            "transaction_type": "p2p_transfer",
            "status": "completed",
            "currency": "ugx",
            "amount": Decimal("320000.00"),
            "fee_amount": Decimal("500.00"),
            "sender": {"account_id": source_account_id},
            "receiver": {"account_id": destination_account_id},
            "device_id": "svc-device-001",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "telecom_provider": "Airtel Money",
            "geolocation": {"country_code": "UG", "city": "Kampala"},
            "ingestion_metadata": {"source": "unit-test"},
        }
    )


def test_ingest_transaction_is_idempotent_for_matching_payload(reset_database, db_session_factory):
    with db_session_factory() as session:
        actor = session.scalar(select(User).where(User.email == "analyst@helix.example.com"))
        accounts = session.scalars(select(WalletAccount).order_by(WalletAccount.created_at.asc())).all()
        payload = _build_payload(accounts[0].id, accounts[1].id)

        first_result = ingest_transaction(
            session,
            payload=payload,
            actor_user_id=actor.id,
            request=None,
            idempotency_key="svc-demo-001",
        )
        second_result = ingest_transaction(
            session,
            payload=payload,
            actor_user_id=actor.id,
            request=None,
            idempotency_key="svc-demo-002",
        )

        assert first_result.ingest_status == "created"
        assert second_result.ingest_status == "duplicate"
        assert first_result.transaction.id == second_result.transaction.id


def test_ingest_transaction_rejects_duplicate_external_id_with_different_payload(
    reset_database,
    db_session_factory,
):
    with db_session_factory() as session:
        actor = session.scalar(select(User).where(User.email == "analyst@helix.example.com"))
        accounts = session.scalars(select(WalletAccount).order_by(WalletAccount.created_at.asc())).all()
        payload = _build_payload(accounts[0].id, accounts[1].id)

        ingest_transaction(
            session,
            payload=payload,
            actor_user_id=actor.id,
            request=None,
        )

        conflicting_payload = payload.model_copy(update={"amount": Decimal("999999.00")})

        with pytest.raises(APIError) as exc_info:
            ingest_transaction(
                session,
                payload=conflicting_payload,
                actor_user_id=actor.id,
                request=None,
            )

        assert exc_info.value.code == "transaction_duplicate_conflict"

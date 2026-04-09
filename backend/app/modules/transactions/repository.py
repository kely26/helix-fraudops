from dataclasses import dataclass
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.exceptions import APIError
from app.modules.accounts.models import WalletAccount
from app.modules.transactions.models import Transaction, TransactionLocation
from app.modules.transactions.schemas import (
    TransactionGeolocationRequest,
    TransactionIngestRequest,
    TransactionPartyReference,
)


@dataclass(frozen=True)
class ResolvedTransactionParty:
    account: WalletAccount
    customer_id: str


def _as_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def build_transaction_detail_query():
    return select(Transaction).options(
        selectinload(Transaction.source_account),
        selectinload(Transaction.destination_account),
        selectinload(Transaction.initiated_by_customer),
        selectinload(Transaction.beneficiary_customer),
        selectinload(Transaction.location),
    )


def get_transaction_by_id(db: Session, transaction_id: str) -> Transaction | None:
    return db.scalar(build_transaction_detail_query().where(Transaction.id == transaction_id))


def get_transaction_by_external_id(db: Session, external_transaction_id: str) -> Transaction | None:
    return db.scalar(
        build_transaction_detail_query().where(
            Transaction.external_transaction_id == external_transaction_id
        )
    )


def resolve_transaction_party(
    db: Session,
    party: TransactionPartyReference,
    *,
    party_label: str,
) -> ResolvedTransactionParty:
    account: WalletAccount | None = None
    if party.account_id:
        account = db.scalar(select(WalletAccount).where(WalletAccount.id == party.account_id))
    elif party.msisdn:
        account = db.scalar(select(WalletAccount).where(WalletAccount.msisdn == party.msisdn))

    if account is None:
        raise APIError(
            status_code=404,
            code=f"{party_label}_account_not_found",
            message=f"Unable to resolve the {party_label} account from the provided reference.",
        )

    if party.customer_id and party.customer_id != account.customer_id:
        raise APIError(
            status_code=409,
            code=f"{party_label}_customer_mismatch",
            message=f"The {party_label} party references an account owned by a different customer.",
        )

    return ResolvedTransactionParty(account=account, customer_id=account.customer_id)


def _geolocation_signature(geolocation: TransactionGeolocationRequest | None) -> dict[str, str | None]:
    if geolocation is None:
        return {
            "country_code": None,
            "region": None,
            "city": None,
            "latitude": None,
            "longitude": None,
            "source_type": None,
        }
    return {
        "country_code": geolocation.country_code,
        "region": geolocation.region,
        "city": geolocation.city,
        "latitude": str(geolocation.latitude) if geolocation.latitude is not None else None,
        "longitude": str(geolocation.longitude) if geolocation.longitude is not None else None,
        "source_type": geolocation.source_type,
    }


def transaction_matches_payload(
    existing: Transaction,
    *,
    payload: TransactionIngestRequest,
    sender: ResolvedTransactionParty,
    receiver: ResolvedTransactionParty,
) -> bool:
    existing_location = existing.location
    existing_signature = {
        "channel": existing.channel,
        "transaction_type": existing.transaction_type,
        "status": existing.status,
        "currency": existing.currency,
        "amount": str(existing.amount),
        "fee_amount": str(existing.fee_amount),
        "source_account_id": existing.source_account_id,
        "destination_account_id": existing.destination_account_id,
        "initiated_by_customer_id": existing.initiated_by_customer_id,
        "beneficiary_customer_id": existing.beneficiary_customer_id,
        "device_id": existing.device_id,
        "ip_address": existing.ip_address,
        "sim_swap_flag": existing.sim_swap_flag,
        "occurred_at": _as_utc(existing.occurred_at).isoformat(),
        "telecom_provider": existing.ingestion_metadata.get("telecom_provider"),
        "geolocation": {
            "country_code": existing.location_country,
            "region": existing_location.region if existing_location else None,
            "city": existing.location_city,
            "latitude": str(existing.latitude) if existing.latitude is not None else None,
            "longitude": str(existing.longitude) if existing.longitude is not None else None,
            "source_type": existing_location.source_type if existing_location else None,
        },
    }
    expected_signature = {
        "channel": payload.channel,
        "transaction_type": payload.transaction_type,
        "status": payload.status,
        "currency": payload.currency,
        "amount": str(payload.amount),
        "fee_amount": str(payload.fee_amount),
        "source_account_id": sender.account.id,
        "destination_account_id": receiver.account.id,
        "initiated_by_customer_id": sender.customer_id,
        "beneficiary_customer_id": receiver.customer_id,
        "device_id": payload.device_id,
        "ip_address": payload.ip_address,
        "sim_swap_flag": payload.sim_swap_flag,
        "occurred_at": payload.timestamp.astimezone(timezone.utc).isoformat(),
        "telecom_provider": payload.telecom_provider,
        "geolocation": _geolocation_signature(payload.geolocation),
    }
    return existing_signature == expected_signature


def create_transaction_record(
    db: Session,
    *,
    payload: TransactionIngestRequest,
    sender: ResolvedTransactionParty,
    receiver: ResolvedTransactionParty,
    idempotency_key: str | None,
) -> Transaction:
    metadata = dict(payload.ingestion_metadata)
    if payload.telecom_provider:
        metadata["telecom_provider"] = payload.telecom_provider
    if idempotency_key:
        metadata["idempotency_key"] = idempotency_key

    geolocation = payload.geolocation
    transaction = Transaction(
        external_transaction_id=payload.external_transaction_id,
        channel=payload.channel,
        transaction_type=payload.transaction_type,
        status=payload.status,
        currency=payload.currency,
        amount=payload.amount,
        fee_amount=payload.fee_amount,
        source_account_id=sender.account.id,
        destination_account_id=receiver.account.id,
        initiated_by_customer_id=sender.customer_id,
        beneficiary_customer_id=receiver.customer_id,
        device_id=payload.device_id,
        ip_address=payload.ip_address,
        location_country=geolocation.country_code if geolocation else None,
        location_city=geolocation.city if geolocation else None,
        latitude=geolocation.latitude if geolocation else None,
        longitude=geolocation.longitude if geolocation else None,
        sim_swap_flag=payload.sim_swap_flag,
        occurred_at=payload.timestamp,
        ingestion_metadata=metadata,
    )
    if geolocation:
        transaction.location = TransactionLocation(
            source_type=geolocation.source_type,
            country_code=geolocation.country_code,
            region=geolocation.region,
            city=geolocation.city,
            latitude=geolocation.latitude,
            longitude=geolocation.longitude,
            accuracy_meters=geolocation.accuracy_meters,
            asn=geolocation.asn,
            mcc=geolocation.mcc,
            mnc=geolocation.mnc,
            raw_provider_payload=geolocation.raw_provider_payload,
        )

    db.add(transaction)
    db.flush()
    return transaction

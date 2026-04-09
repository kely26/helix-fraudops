from datetime import datetime
from decimal import Decimal

from sqlalchemy import asc, desc, func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.core.exceptions import APIError
from app.core.pagination import Page, PageParams, build_page
from app.modules.accounts.models import WalletAccount
from app.modules.audit.service import record_audit_event
from app.modules.customers.models import Customer
from app.modules.transactions.models import Transaction
from app.modules.transactions.repository import (
    get_transaction_by_external_id,
    get_transaction_by_id,
    resolve_transaction_party,
    transaction_matches_payload,
    create_transaction_record,
)
from app.modules.transactions.schemas import (
    BulkTransactionIngestItemResponse,
    BulkTransactionIngestRequest,
    BulkTransactionIngestResponse,
    IngestErrorResponse,
    TransactionIngestRequest,
    TransactionIngestResponse,
    TransactionIngestStatus,
    TransactionResponse,
)
from app.worker.jobs.transactions import enqueue_bulk_transaction_scoring, enqueue_transaction_scoring

SORTABLE_FIELDS = {
    "occurred_at": Transaction.occurred_at,
    "amount": Transaction.amount,
    "risk_score": Transaction.risk_score,
    "created_at": Transaction.created_at,
}


def _serialize_transaction(record: Transaction) -> TransactionResponse:
    location = record.location
    return TransactionResponse(
        id=record.id,
        external_transaction_id=record.external_transaction_id,
        channel=record.channel,
        transaction_type=record.transaction_type,
        status=record.status,
        currency=record.currency,
        amount=record.amount,
        fee_amount=record.fee_amount,
        source_account_id=record.source_account_id,
        destination_account_id=record.destination_account_id,
        initiated_by_customer_id=record.initiated_by_customer_id,
        beneficiary_customer_id=record.beneficiary_customer_id,
        device_id=record.device_id,
        location_country=record.location_country,
        location_city=record.location_city,
        sim_swap_flag=record.sim_swap_flag,
        occurred_at=record.occurred_at,
        processed_at=record.processed_at,
        risk_score=record.risk_score,
        anomaly_score=record.anomaly_score,
        risk_level=record.risk_level,
        telecom_provider=record.ingestion_metadata.get("telecom_provider"),
        location_region=location.region if location else None,
        location_source=location.source_type if location else None,
        source_account_masked=record.source_account.account_number_masked if record.source_account else None,
        destination_account_masked=record.destination_account.account_number_masked if record.destination_account else None,
        initiated_by_customer_name=record.initiated_by_customer.full_name if record.initiated_by_customer else None,
        beneficiary_customer_name=record.beneficiary_customer.full_name if record.beneficiary_customer else None,
    )


def _build_ingest_error(exc: Exception) -> IngestErrorResponse:
    if isinstance(exc, APIError):
        return IngestErrorResponse(code=exc.code, message=exc.message)
    return IngestErrorResponse(
        code="ingestion_failed",
        message="Unexpected transaction ingestion failure.",
    )


def _trigger_scoring(transaction_id: str) -> bool:
    enqueue_transaction_scoring(transaction_id)
    return True


def _ingest_transaction_internal(
    db: Session,
    *,
    payload: TransactionIngestRequest,
    actor_user_id: str,
    request,
    idempotency_key: str | None,
) -> tuple[TransactionIngestStatus, Transaction, bool]:
    sender = resolve_transaction_party(db, payload.sender, party_label="sender")
    receiver = resolve_transaction_party(db, payload.receiver, party_label="receiver")

    existing = get_transaction_by_external_id(db, payload.external_transaction_id)
    if existing is not None:
        if transaction_matches_payload(existing, payload=payload, sender=sender, receiver=receiver):
            record_audit_event(
                db,
                action="transaction.ingest_duplicate",
                entity_type="transaction",
                entity_id=existing.id,
                actor_user_id=actor_user_id,
                request=request,
                metadata={"external_transaction_id": existing.external_transaction_id},
            )
            return (TransactionIngestStatus.DUPLICATE, existing, False)

        raise APIError(
            status_code=409,
            code="transaction_duplicate_conflict",
            message="A transaction with the same external transaction ID already exists with different attributes.",
        )

    transaction = create_transaction_record(
        db,
        payload=payload,
        sender=sender,
        receiver=receiver,
        idempotency_key=idempotency_key,
    )
    record_audit_event(
        db,
        action="transaction.ingested",
        entity_type="transaction",
        entity_id=transaction.id,
        actor_user_id=actor_user_id,
        request=request,
        metadata={
            "external_transaction_id": transaction.external_transaction_id,
            "channel": transaction.channel,
            "telecom_provider": transaction.ingestion_metadata.get("telecom_provider"),
        },
    )
    return (TransactionIngestStatus.CREATED, transaction, True)


def ingest_transaction(
    db: Session,
    *,
    payload: TransactionIngestRequest,
    actor_user_id: str,
    request,
    idempotency_key: str | None = None,
) -> TransactionIngestResponse:
    ingest_status, transaction, should_trigger_scoring = _ingest_transaction_internal(
        db,
        payload=payload,
        actor_user_id=actor_user_id,
        request=request,
        idempotency_key=idempotency_key,
    )
    db.commit()

    fraud_evaluation_enqueued = False
    if should_trigger_scoring:
        fraud_evaluation_enqueued = _trigger_scoring(transaction.id)

    hydrated_transaction = get_transaction_by_id(db, transaction.id)
    if hydrated_transaction is None:
        raise APIError(
            status_code=500,
            code="transaction_post_commit_missing",
            message="Transaction record could not be reloaded after ingestion.",
        )

    return TransactionIngestResponse(
        ingest_status=ingest_status.value,
        fraud_evaluation_enqueued=fraud_evaluation_enqueued,
        idempotency_key=idempotency_key,
        transaction=_serialize_transaction(hydrated_transaction),
    )


def bulk_ingest_transactions(
    db: Session,
    *,
    payload: BulkTransactionIngestRequest,
    actor_user_id: str,
    request,
    request_idempotency_key: str | None = None,
) -> BulkTransactionIngestResponse:
    results: list[BulkTransactionIngestItemResponse] = []
    created_transaction_ids: list[str] = []
    created_count = 0
    duplicate_count = 0
    failed_count = 0

    for index, transaction_payload in enumerate(payload.transactions):
        item_idempotency_key = (
            f"{request_idempotency_key}:{transaction_payload.external_transaction_id}"
            if request_idempotency_key
            else None
        )
        try:
            with db.begin_nested():
                ingest_status, transaction, should_trigger_scoring = _ingest_transaction_internal(
                    db,
                    payload=transaction_payload,
                    actor_user_id=actor_user_id,
                    request=request,
                    idempotency_key=item_idempotency_key,
                )
                hydrated_transaction = get_transaction_by_id(db, transaction.id) or transaction

            if ingest_status == TransactionIngestStatus.CREATED:
                created_count += 1
                if should_trigger_scoring:
                    created_transaction_ids.append(transaction.id)
            else:
                duplicate_count += 1

            results.append(
                BulkTransactionIngestItemResponse(
                    item_index=index,
                    external_transaction_id=transaction_payload.external_transaction_id,
                    ingest_status=ingest_status.value,
                    fraud_evaluation_enqueued=False,
                    transaction=_serialize_transaction(hydrated_transaction),
                )
            )
        except Exception as exc:
            failed_count += 1
            results.append(
                BulkTransactionIngestItemResponse(
                    item_index=index,
                    external_transaction_id=transaction_payload.external_transaction_id,
                    ingest_status=TransactionIngestStatus.FAILED.value,
                    error=_build_ingest_error(exc),
                )
            )
            if not payload.continue_on_error:
                break

    record_audit_event(
        db,
        action="transaction.bulk_ingest_completed",
        entity_type="transaction_batch",
        entity_id=None,
        actor_user_id=actor_user_id,
        request=request,
        metadata={
            "total_received": len(payload.transactions),
            "created_count": created_count,
            "duplicate_count": duplicate_count,
            "failed_count": failed_count,
            "queued_for_scoring_count": len(created_transaction_ids),
        },
    )
    db.commit()

    if created_transaction_ids:
        enqueue_bulk_transaction_scoring(created_transaction_ids)
        for item in results:
            if item.ingest_status == TransactionIngestStatus.CREATED.value:
                item.fraud_evaluation_enqueued = True

    return BulkTransactionIngestResponse(
        request_idempotency_key=request_idempotency_key,
        total_received=len(payload.transactions),
        created_count=created_count,
        duplicate_count=duplicate_count,
        failed_count=failed_count,
        results=results,
    )


def list_transactions(
    db: Session,
    *,
    params: PageParams,
    search: str | None = None,
    transaction_type: str | None = None,
    status: str | None = None,
    risk_level: str | None = None,
    provider: str | None = None,
    channel: str | None = None,
    location_country: str | None = None,
    min_amount: Decimal | None = None,
    max_amount: Decimal | None = None,
    min_risk_score: float | None = None,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
) -> Page[TransactionResponse]:
    filters = []
    if search:
        pattern = f"%{search.strip()}%"
        filters.append(
            or_(
                Transaction.external_transaction_id.ilike(pattern),
                Transaction.source_account.has(
                    or_(
                        WalletAccount.account_number_masked.ilike(pattern),
                        WalletAccount.msisdn.ilike(pattern),
                    )
                ),
                Transaction.destination_account.has(
                    or_(
                        WalletAccount.account_number_masked.ilike(pattern),
                        WalletAccount.msisdn.ilike(pattern),
                    )
                ),
                Transaction.initiated_by_customer.has(Customer.full_name.ilike(pattern)),
                Transaction.beneficiary_customer.has(Customer.full_name.ilike(pattern)),
            )
        )
    if transaction_type:
        filters.append(Transaction.transaction_type == transaction_type)
    if status:
        filters.append(Transaction.status == status)
    if risk_level:
        filters.append(Transaction.risk_level == risk_level)
    if provider:
        filters.append(Transaction.source_account.has(WalletAccount.provider == provider))
    if channel:
        filters.append(Transaction.channel == channel)
    if location_country:
        filters.append(Transaction.location_country == location_country)
    if min_amount is not None:
        filters.append(Transaction.amount >= min_amount)
    if max_amount is not None:
        filters.append(Transaction.amount <= max_amount)
    if min_risk_score is not None:
        filters.append(Transaction.risk_score >= min_risk_score)
    if date_from is not None:
        filters.append(Transaction.occurred_at >= date_from)
    if date_to is not None:
        filters.append(Transaction.occurred_at <= date_to)

    sort_column = SORTABLE_FIELDS.get(params.sort_by, Transaction.created_at)
    sort_expression = desc(sort_column) if params.sort_order == "desc" else asc(sort_column)

    query = (
        select(Transaction)
        .where(*filters)
        .options(
            selectinload(Transaction.source_account),
            selectinload(Transaction.destination_account),
            selectinload(Transaction.initiated_by_customer),
            selectinload(Transaction.beneficiary_customer),
            selectinload(Transaction.location),
        )
        .order_by(sort_expression)
    )
    records = db.scalars(query.offset(params.offset).limit(params.page_size)).all()
    total_items = db.scalar(select(func.count()).select_from(Transaction).where(*filters)) or 0
    return build_page(
        items=[_serialize_transaction(record) for record in records],
        total_items=total_items,
        params=params,
    )

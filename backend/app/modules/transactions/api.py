from datetime import datetime
from decimal import Decimal

from fastapi import APIRouter, Depends, Header, Request, Response

from app.core.dependencies import CurrentUser, DatabaseSession, require_permissions, require_roles
from app.core.pagination import Page, PageParams
from app.modules.fraud.schemas import FraudAssessment
from app.modules.fraud.service import evaluate_transaction
from app.modules.transactions.schemas import (
    BulkTransactionAssessAcceptedResponse,
    BulkTransactionAssessRequest,
    BulkTransactionIngestRequest,
    BulkTransactionIngestResponse,
    TransactionIngestRequest,
    TransactionIngestResponse,
    TransactionIngestStatus,
    TransactionResponse,
)
from app.modules.transactions.service import bulk_ingest_transactions, ingest_transaction, list_transactions
from app.worker.jobs.transactions import enqueue_bulk_transaction_scoring
from app.modules.users.models import UserRole
from app.modules.users.rbac import PermissionCode

router = APIRouter(prefix="/transactions", tags=["Transactions"])


@router.get("", response_model=Page[TransactionResponse])
def get_transactions(
    db: DatabaseSession,
    params: PageParams = Depends(),
    _: object = Depends(
        require_roles(
            UserRole.ADMIN,
            UserRole.FRAUD_ANALYST,
            UserRole.INVESTIGATOR,
            UserRole.VIEWER,
        )
    ),
    __: object = Depends(require_permissions(PermissionCode.TRANSACTIONS_READ)),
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
):
    return list_transactions(
        db,
        params=params,
        search=search,
        transaction_type=transaction_type,
        status=status,
        risk_level=risk_level,
        provider=provider,
        channel=channel,
        location_country=location_country,
        min_amount=min_amount,
        max_amount=max_amount,
        min_risk_score=min_risk_score,
        date_from=date_from,
        date_to=date_to,
    )


@router.post("/ingest", response_model=TransactionIngestResponse, status_code=201)
def create_transaction(
    payload: TransactionIngestRequest,
    response: Response,
    request: Request,
    db: DatabaseSession,
    user: CurrentUser,
    _: object = Depends(require_roles(UserRole.ADMIN, UserRole.FRAUD_ANALYST)),
    __: object = Depends(require_permissions(PermissionCode.TRANSACTIONS_INGEST)),
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
):
    result = ingest_transaction(
        db,
        payload=payload,
        actor_user_id=user.id,
        request=request,
        idempotency_key=idempotency_key,
    )
    if result.ingest_status == TransactionIngestStatus.DUPLICATE.value:
        response.status_code = 200
    return result


@router.post("/ingest/bulk", response_model=BulkTransactionIngestResponse)
def create_transactions_bulk(
    payload: BulkTransactionIngestRequest,
    request: Request,
    db: DatabaseSession,
    user: CurrentUser,
    _: object = Depends(require_roles(UserRole.ADMIN, UserRole.FRAUD_ANALYST)),
    __: object = Depends(require_permissions(PermissionCode.TRANSACTIONS_INGEST)),
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
):
    return bulk_ingest_transactions(
        db,
        payload=payload,
        actor_user_id=user.id,
        request=request,
        request_idempotency_key=idempotency_key,
    )


@router.post("/assess/bulk", response_model=BulkTransactionAssessAcceptedResponse, status_code=202)
def assess_transactions_bulk(
    payload: BulkTransactionAssessRequest,
    _: object = Depends(require_roles(UserRole.ADMIN, UserRole.FRAUD_ANALYST)),
    __: object = Depends(require_permissions(PermissionCode.TRANSACTIONS_ASSESS)),
):
    job = enqueue_bulk_transaction_scoring(payload.transaction_ids)
    return BulkTransactionAssessAcceptedResponse(job=job, transaction_count=len(payload.transaction_ids))


@router.post("/{transaction_id}/assess", response_model=FraudAssessment)
def assess_transaction(
    transaction_id: str,
    db: DatabaseSession,
    _: object = Depends(require_roles(UserRole.ADMIN, UserRole.FRAUD_ANALYST)),
    __: object = Depends(require_permissions(PermissionCode.TRANSACTIONS_ASSESS)),
):
    assessment = evaluate_transaction(db, transaction_id)
    db.commit()
    return assessment

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from sqlalchemy import select

from app.core.config import get_settings
from app.modules.fraud.service import evaluate_transaction
from app.modules.transactions.models import Transaction
from app.worker.celery_app import celery_app
from app.worker.runtime import RETRYABLE_EXCEPTIONS, submit_task, task_session
from app.worker.schemas import JobEnqueueResponse

QUEUE_NAME = get_settings().celery_risk_queue


@celery_app.task(
    name="risk.recompute_recent",
    bind=True,
    autoretry_for=RETRYABLE_EXCEPTIONS,
    retry_backoff=True,
    retry_jitter=True,
    retry_kwargs={"max_retries": 5},
)
def recompute_recent_risk_scores_task(
    self,
    lookback_hours: int | None = None,
    batch_size: int | None = None,
) -> dict[str, int]:
    settings = get_settings()
    effective_lookback_hours = lookback_hours or settings.risk_recompute_lookback_hours
    effective_batch_size = batch_size or settings.risk_recompute_batch_size
    cutoff = datetime.now(timezone.utc) - timedelta(hours=effective_lookback_hours)

    with task_session(self.name) as session:
        transaction_ids = session.scalars(
            select(Transaction.id)
            .where(Transaction.occurred_at >= cutoff)
            .order_by(Transaction.occurred_at.desc())
            .limit(effective_batch_size)
        ).all()
        for transaction_id in transaction_ids:
            evaluate_transaction(session, transaction_id)
        return {"recomputed_count": len(transaction_ids)}


def enqueue_risk_recomputation() -> JobEnqueueResponse:
    return submit_task(
        recompute_recent_risk_scores_task,
        queue=QUEUE_NAME,
        related_entity_type="risk_recomputation",
    )

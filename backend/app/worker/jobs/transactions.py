from __future__ import annotations

from app.core.config import get_settings
from app.modules.fraud.service import evaluate_transaction
from app.worker.celery_app import celery_app
from app.worker.runtime import RETRYABLE_EXCEPTIONS, submit_task, task_session
from app.worker.schemas import JobEnqueueResponse

QUEUE_NAME = get_settings().celery_transactions_queue


@celery_app.task(
    name="transactions.evaluate",
    bind=True,
    autoretry_for=RETRYABLE_EXCEPTIONS,
    retry_backoff=True,
    retry_jitter=True,
    retry_kwargs={"max_retries": 5},
)
def evaluate_transaction_task(self, transaction_id: str) -> dict[str, object]:
    with task_session(self.name) as session:
        assessment = evaluate_transaction(session, transaction_id)
        return {
            "transaction_id": transaction_id,
            "risk_score_id": assessment.risk_score_id,
            "alert_id": assessment.alert_id,
            "risk_level": assessment.risk_level,
        }


@celery_app.task(
    name="transactions.evaluate_bulk",
    bind=True,
    autoretry_for=RETRYABLE_EXCEPTIONS,
    retry_backoff=True,
    retry_jitter=True,
    retry_kwargs={"max_retries": 5},
)
def evaluate_transaction_batch_task(self, transaction_ids: list[str]) -> dict[str, object]:
    results: list[dict[str, object]] = []
    with task_session(self.name) as session:
        for transaction_id in transaction_ids:
            assessment = evaluate_transaction(session, transaction_id)
            results.append(
                {
                    "transaction_id": transaction_id,
                    "risk_score_id": assessment.risk_score_id,
                    "alert_id": assessment.alert_id,
                    "risk_level": assessment.risk_level,
                }
            )
        return {"evaluated_count": len(results), "results": results}


def enqueue_transaction_scoring(transaction_id: str) -> JobEnqueueResponse:
    return submit_task(
        evaluate_transaction_task,
        queue=QUEUE_NAME,
        args=(transaction_id,),
        related_entity_type="transaction",
        related_entity_id=transaction_id,
    )


def enqueue_bulk_transaction_scoring(transaction_ids: list[str]) -> JobEnqueueResponse:
    return submit_task(
        evaluate_transaction_batch_task,
        queue=QUEUE_NAME,
        args=(transaction_ids,),
        related_entity_type="transaction_batch",
        related_entity_id=str(len(transaction_ids)),
    )

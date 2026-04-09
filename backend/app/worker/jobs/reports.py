from __future__ import annotations

from datetime import datetime, timedelta, timezone

from app.core.config import get_settings
from app.modules.reports.schemas import DailyReportGenerationRequest
from app.modules.reports.service import create_daily_report_job, generate_daily_report_artifact
from app.worker.celery_app import celery_app
from app.worker.runtime import RETRYABLE_EXCEPTIONS, submit_task, task_session
from app.worker.schemas import JobEnqueueResponse

QUEUE_NAME = get_settings().celery_reports_queue


@celery_app.task(
    name="reports.generate_daily",
    bind=True,
    autoretry_for=RETRYABLE_EXCEPTIONS,
    retry_backoff=True,
    retry_jitter=True,
    retry_kwargs={"max_retries": 5},
)
def generate_daily_report_task(self, report_id: str | None = None) -> dict[str, object]:
    with task_session(self.name) as session:
        if report_id is None:
            payload = DailyReportGenerationRequest(
                generated_for_date=datetime.now(timezone.utc).date() - timedelta(days=1)
            )
            report = create_daily_report_job(session, payload=payload, requested_by_user_id=None)
            report_id = report.id
        result = generate_daily_report_artifact(session, report_id=report_id)
        return {
            "report_id": result.id,
            "status": result.status,
            "generated_for_date": str(result.generated_for_date) if result.generated_for_date else None,
        }


def enqueue_daily_report_generation(report_id: str) -> JobEnqueueResponse:
    return submit_task(
        generate_daily_report_task,
        queue=QUEUE_NAME,
        args=(report_id,),
        related_entity_type="generated_report",
        related_entity_id=report_id,
    )

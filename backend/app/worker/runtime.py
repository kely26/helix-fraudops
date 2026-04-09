from __future__ import annotations

from contextlib import contextmanager
from datetime import datetime, timezone
from typing import Any

from celery import Task
from sqlalchemy.exc import OperationalError

from app.core.config import get_settings
from app.core.exceptions import APIError
from app.core.logging import get_logger
from app.db.session import SessionLocal
from app.worker.schemas import JobEnqueueResponse

logger = get_logger("app.worker")


@contextmanager
def task_session(task_name: str):
    session = SessionLocal()
    logger.info("worker task session opened task_name=%s", task_name)
    try:
        yield session
        session.commit()
        logger.info("worker task session committed task_name=%s", task_name)
    except APIError:
        session.rollback()
        logger.exception("worker task failed with api error task_name=%s", task_name)
        raise
    except Exception:
        session.rollback()
        logger.exception("worker task failed task_name=%s", task_name)
        raise
    finally:
        session.close()
        logger.info("worker task session closed task_name=%s", task_name)


def submit_task(
    task: Task,
    *,
    queue: str,
    args: tuple[Any, ...] = (),
    kwargs: dict[str, Any] | None = None,
    related_entity_type: str | None = None,
    related_entity_id: str | None = None,
) -> JobEnqueueResponse:
    settings = get_settings()
    task_kwargs = kwargs or {}
    if settings.async_tasks_eager:
        result = task.apply(args=args, kwargs=task_kwargs)
        status = "executed_eagerly"
    else:
        result = task.apply_async(args=args, kwargs=task_kwargs, queue=queue)
        status = "queued"
    return JobEnqueueResponse(
        job_id=result.id,
        task_name=task.name,
        queue=queue,
        status=status,
        submitted_at=datetime.now(timezone.utc),
        related_entity_type=related_entity_type,
        related_entity_id=related_entity_id,
    )


RETRYABLE_EXCEPTIONS = (OperationalError, TimeoutError, ConnectionError)

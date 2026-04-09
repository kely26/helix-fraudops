from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel


class JobEnqueueResponse(BaseModel):
    job_id: str
    task_name: str
    queue: str
    status: str
    submitted_at: datetime
    related_entity_type: str | None = None
    related_entity_id: str | None = None

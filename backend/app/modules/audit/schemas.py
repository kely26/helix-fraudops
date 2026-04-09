from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict


class AuditLogResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    actor_user_id: str | None
    actor_email: str | None
    action: str
    entity_type: str
    entity_id: str | None
    outcome: str
    is_sensitive: bool
    event_metadata: dict[str, Any]
    before_snapshot: dict[str, Any] | None
    after_snapshot: dict[str, Any] | None
    ip_address: str | None
    user_agent: str | None
    correlation_id: str | None
    previous_integrity_hash: str | None
    integrity_hash: str | None
    occurred_at: datetime

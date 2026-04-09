from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class RenderedNotificationContent(BaseModel):
    subject: str | None = None
    body: str
    metadata: dict[str, Any] = Field(default_factory=dict)


class ProviderSendRequest(BaseModel):
    notification_event_id: str
    destination: str
    channel: str
    subject: str | None = None
    body: str
    metadata: dict[str, Any] = Field(default_factory=dict)


class ProviderDeliveryReceipt(BaseModel):
    provider_key: str
    provider_message_id: str
    final_status: str
    accepted_at: datetime
    delivered_at: datetime | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class NotificationDispatchResult(BaseModel):
    notification_event_id: str
    status: str
    channel: str
    destination: str
    provider_key: str | None = None
    provider_message_id: str | None = None
    attempt_count: int
    last_error: str | None = None
    scheduled_at: datetime | None = None
    delivered_at: datetime | None = None


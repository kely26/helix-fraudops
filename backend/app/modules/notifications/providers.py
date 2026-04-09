from __future__ import annotations

import re
from datetime import datetime, timezone
from uuid import uuid4

from app.core.config import get_settings
from app.modules.notifications.interfaces import NotificationProvider
from app.modules.notifications.models import NotificationChannel, NotificationStatus
from app.modules.notifications.schemas import ProviderDeliveryReceipt, ProviderSendRequest

EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
E164_REGEX = re.compile(r"^\+[1-9]\d{7,14}$")


class NotificationProviderError(RuntimeError):
    def __init__(self, message: str, *, retryable: bool = False) -> None:
        super().__init__(message)
        self.retryable = retryable


class MockEmailProvider(NotificationProvider):
    provider_key = "mock_email"
    channel = NotificationChannel.EMAIL.value

    def send(self, request: ProviderSendRequest) -> ProviderDeliveryReceipt:
        if not EMAIL_REGEX.match(request.destination):
            raise NotificationProviderError("Email destination is invalid.", retryable=False)
        if request.metadata.get("force_retryable_failure"):
            raise NotificationProviderError("Mock email provider temporary failure.", retryable=True)

        now = datetime.now(timezone.utc)
        return ProviderDeliveryReceipt(
            provider_key=self.provider_key,
            provider_message_id=f"mock-email-{uuid4().hex}",
            final_status=NotificationStatus.DELIVERED.value,
            accepted_at=now,
            delivered_at=now,
            metadata={
                "transport": "mock",
                "from_address": get_settings().notification_email_from_address,
                "subject": request.subject,
            },
        )


class MockSmsProvider(NotificationProvider):
    provider_key = "mock_sms"
    channel = NotificationChannel.SMS.value

    def send(self, request: ProviderSendRequest) -> ProviderDeliveryReceipt:
        if not E164_REGEX.match(request.destination):
            raise NotificationProviderError("SMS destination must be in E.164 format.", retryable=False)
        if request.metadata.get("force_retryable_failure"):
            raise NotificationProviderError("Mock SMS provider temporary failure.", retryable=True)

        now = datetime.now(timezone.utc)
        return ProviderDeliveryReceipt(
            provider_key=self.provider_key,
            provider_message_id=f"mock-sms-{uuid4().hex}",
            final_status=NotificationStatus.DELIVERED.value,
            accepted_at=now,
            delivered_at=now,
            metadata={
                "transport": "mock",
                "sender_id": get_settings().notification_sms_sender_id,
                "body_preview": request.body[:40],
            },
        )


def get_notification_provider(channel: str) -> NotificationProvider:
    settings = get_settings()
    provider_registry: dict[str, NotificationProvider] = {
        settings.notification_email_provider: MockEmailProvider(),
        settings.notification_sms_provider: MockSmsProvider(),
    }

    if channel == NotificationChannel.EMAIL.value:
        return provider_registry[settings.notification_email_provider]
    if channel == NotificationChannel.SMS.value:
        return provider_registry[settings.notification_sms_provider]
    raise NotificationProviderError(f"No notification provider is configured for channel '{channel}'.")

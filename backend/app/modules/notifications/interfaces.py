from __future__ import annotations

from abc import ABC, abstractmethod

from app.modules.notifications.schemas import ProviderDeliveryReceipt, ProviderSendRequest


class NotificationProvider(ABC):
    """Port for notification delivery adapters."""

    provider_key: str
    channel: str

    @abstractmethod
    def send(self, request: ProviderSendRequest) -> ProviderDeliveryReceipt:
        """Deliver a rendered notification and return a provider receipt."""


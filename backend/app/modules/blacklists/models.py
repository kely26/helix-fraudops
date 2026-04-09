from datetime import datetime
from enum import StrEnum
from typing import TYPE_CHECKING, Any

from sqlalchemy import JSON, DateTime, ForeignKey, Index, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.modules.accounts.models import WalletAccount
    from app.modules.customers.models import Customer
    from app.modules.devices.models import Device
    from app.modules.users.models import User


class BlacklistEntityType(StrEnum):
    CUSTOMER = "customer"
    WALLET_ACCOUNT = "wallet_account"
    DEVICE = "device"
    MSISDN = "msisdn"
    IP_ADDRESS = "ip_address"
    BENEFICIARY = "beneficiary"


class BlacklistStatus(StrEnum):
    ACTIVE = "active"
    PENDING_REVIEW = "pending_review"
    EXPIRED = "expired"
    REMOVED = "removed"


class BlacklistSeverity(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class BlacklistEntry(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "blacklist_entries"
    __table_args__ = (
        Index("ix_blacklist_type_value_status", "entity_type", "normalized_value", "status"),
        Index("ix_blacklist_customer_status", "customer_id", "status"),
        Index("ix_blacklist_account_status", "wallet_account_id", "status"),
        Index("ix_blacklist_device_status", "device_id", "status"),
    )

    entity_type: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    normalized_value: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    customer_id: Mapped[str | None] = mapped_column(ForeignKey("customers.id"), nullable=True, index=True)
    wallet_account_id: Mapped[str | None] = mapped_column(
        ForeignKey("wallet_accounts.id"),
        nullable=True,
        index=True,
    )
    device_id: Mapped[str | None] = mapped_column(ForeignKey("devices.id"), nullable=True, index=True)
    severity: Mapped[str] = mapped_column(
        String(16),
        default=BlacklistSeverity.MEDIUM.value,
        nullable=False,
        index=True,
    )
    status: Mapped[str] = mapped_column(
        String(32),
        default=BlacklistStatus.ACTIVE.value,
        nullable=False,
        index=True,
    )
    source_system: Mapped[str] = mapped_column(String(128), nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    evidence_payload: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    effective_from: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_by_user_id: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    reviewed_by_user_id: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True)

    customer: Mapped["Customer | None"] = relationship(back_populates="blacklist_entries")
    wallet_account: Mapped["WalletAccount | None"] = relationship(back_populates="blacklist_entries")
    device: Mapped["Device | None"] = relationship(back_populates="blacklist_entries")
    created_by_user: Mapped["User | None"] = relationship(
        back_populates="created_blacklist_entries",
        foreign_keys=[created_by_user_id],
    )
    reviewed_by_user: Mapped["User | None"] = relationship(
        back_populates="reviewed_blacklist_entries",
        foreign_keys=[reviewed_by_user_id],
    )

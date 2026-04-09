from datetime import datetime
from enum import StrEnum
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, Float, ForeignKey, Index, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.modules.accounts.models import WalletAccount
    from app.modules.blacklists.models import BlacklistEntry
    from app.modules.customers.models import Customer
    from app.modules.fraud.models import RiskScore
    from app.modules.transactions.models import Transaction


class DeviceStatus(StrEnum):
    ACTIVE = "active"
    BLOCKED = "blocked"
    RETIRED = "retired"


class DeviceTrustLevel(StrEnum):
    TRUSTED = "trusted"
    UNKNOWN = "unknown"
    SUSPICIOUS = "suspicious"
    COMPROMISED = "compromised"


class Device(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "devices"
    __table_args__ = (
        Index("ix_devices_customer_status", "owner_customer_id", "status"),
        Index("ix_devices_trust_last_seen", "trust_level", "last_seen_at"),
    )

    owner_customer_id: Mapped[str | None] = mapped_column(ForeignKey("customers.id"), nullable=True, index=True)
    last_used_account_id: Mapped[str | None] = mapped_column(
        ForeignKey("wallet_accounts.id"),
        nullable=True,
        index=True,
    )
    device_fingerprint: Mapped[str] = mapped_column(String(128), unique=True, nullable=False, index=True)
    device_type: Mapped[str | None] = mapped_column(String(64), nullable=True)
    manufacturer: Mapped[str | None] = mapped_column(String(128), nullable=True)
    model: Mapped[str | None] = mapped_column(String(128), nullable=True)
    os_family: Mapped[str | None] = mapped_column(String(64), nullable=True)
    os_version: Mapped[str | None] = mapped_column(String(64), nullable=True)
    app_version: Mapped[str | None] = mapped_column(String(64), nullable=True)
    status: Mapped[str] = mapped_column(String(32), default=DeviceStatus.ACTIVE.value, nullable=False)
    trust_level: Mapped[str] = mapped_column(
        String(32),
        default=DeviceTrustLevel.UNKNOWN.value,
        nullable=False,
    )
    trust_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    first_seen_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_seen_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    first_seen_ip: Mapped[str | None] = mapped_column(String(64), nullable=True)
    last_seen_ip: Mapped[str | None] = mapped_column(String(64), nullable=True)

    owner_customer: Mapped["Customer | None"] = relationship(back_populates="devices")
    last_used_account: Mapped["WalletAccount | None"] = relationship(back_populates="devices")
    transactions: Mapped[list["Transaction"]] = relationship(
        "Transaction",
        primaryjoin="foreign(Transaction.device_id) == Device.device_fingerprint",
        viewonly=True,
        back_populates="device",
    )
    risk_scores: Mapped[list["RiskScore"]] = relationship(back_populates="device")
    blacklist_entries: Mapped[list["BlacklistEntry"]] = relationship(back_populates="device")

from datetime import datetime
from enum import StrEnum
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, Float, ForeignKey, Index, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.modules.alerts.models import Alert
    from app.modules.blacklists.models import BlacklistEntry
    from app.modules.customers.models import Customer
    from app.modules.devices.models import Device
    from app.modules.fraud.models import RiskScore
    from app.modules.transactions.models import Transaction


class AccountStatus(StrEnum):
    ACTIVE = "active"
    SUSPENDED = "suspended"
    DORMANT = "dormant"


class AccountType(StrEnum):
    WALLET = "wallet"
    AGENT = "agent"
    MERCHANT = "merchant"


class WalletAccount(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "wallet_accounts"
    __table_args__ = (
        Index("ix_wallet_accounts_customer_provider", "customer_id", "provider"),
        Index("ix_wallet_accounts_status_risk", "status", "risk_score"),
    )

    customer_id: Mapped[str] = mapped_column(ForeignKey("customers.id", ondelete="CASCADE"), nullable=False)
    provider: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    account_number_masked: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    msisdn: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    account_type: Mapped[str] = mapped_column(String(32), default=AccountType.WALLET.value, nullable=False)
    status: Mapped[str] = mapped_column(String(32), default=AccountStatus.ACTIVE.value, nullable=False)
    risk_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    last_known_country: Mapped[str | None] = mapped_column(String(3), nullable=True)
    last_device_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    sim_swap_detected_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_activity_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    customer: Mapped["Customer"] = relationship(back_populates="accounts")
    outgoing_transactions: Mapped[list["Transaction"]] = relationship(
        back_populates="source_account",
        foreign_keys="Transaction.source_account_id",
    )
    incoming_transactions: Mapped[list["Transaction"]] = relationship(
        back_populates="destination_account",
        foreign_keys="Transaction.destination_account_id",
    )
    alerts: Mapped[list["Alert"]] = relationship(back_populates="account")
    risk_scores: Mapped[list["RiskScore"]] = relationship(back_populates="wallet_account")
    blacklist_entries: Mapped[list["BlacklistEntry"]] = relationship(back_populates="wallet_account")
    devices: Mapped[list["Device"]] = relationship(back_populates="last_used_account")

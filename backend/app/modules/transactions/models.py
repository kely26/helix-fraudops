from datetime import datetime
from decimal import Decimal
from enum import StrEnum
from typing import TYPE_CHECKING, Any

from sqlalchemy import JSON, Boolean, DateTime, ForeignKey, Index, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.modules.accounts.models import WalletAccount
    from app.modules.alerts.models import Alert
    from app.modules.cases.models import CaseTransactionLink
    from app.modules.customers.models import Customer
    from app.modules.devices.models import Device
    from app.modules.fraud.models import RiskScore


class TransactionType(StrEnum):
    P2P_TRANSFER = "p2p_transfer"
    CASH_IN = "cash_in"
    CASH_OUT = "cash_out"
    BILL_PAYMENT = "bill_payment"
    MERCHANT_PAYMENT = "merchant_payment"


class TransactionStatus(StrEnum):
    PENDING = "pending"
    COMPLETED = "completed"
    FAILED = "failed"
    REVERSED = "reversed"


class LocationSource(StrEnum):
    GPS = "gps"
    IP_GEO = "ip_geo"
    NETWORK = "network"
    OPERATOR = "operator"
    MANUAL = "manual"


class Transaction(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "transactions"
    __table_args__ = (
        Index("ix_transactions_status_occurred", "status", "occurred_at"),
        Index("ix_transactions_source_occurred", "source_account_id", "occurred_at"),
        Index("ix_transactions_destination_occurred", "destination_account_id", "occurred_at"),
        Index("ix_transactions_risk_occurred", "risk_level", "occurred_at"),
    )

    external_transaction_id: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    channel: Mapped[str] = mapped_column(String(32), default="mobile_app", nullable=False)
    transaction_type: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(32), default=TransactionStatus.COMPLETED.value, nullable=False)
    currency: Mapped[str] = mapped_column(String(8), default="UGX", nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(18, 2), nullable=False)
    fee_amount: Mapped[Decimal] = mapped_column(Numeric(18, 2), default=Decimal("0.00"), nullable=False)
    source_account_id: Mapped[str] = mapped_column(ForeignKey("wallet_accounts.id"), nullable=False, index=True)
    destination_account_id: Mapped[str] = mapped_column(ForeignKey("wallet_accounts.id"), nullable=False, index=True)
    initiated_by_customer_id: Mapped[str] = mapped_column(ForeignKey("customers.id"), nullable=False, index=True)
    beneficiary_customer_id: Mapped[str] = mapped_column(ForeignKey("customers.id"), nullable=False, index=True)
    device_id: Mapped[str | None] = mapped_column(String(128), nullable=True, index=True)
    ip_address: Mapped[str | None] = mapped_column(String(64), nullable=True)
    location_country: Mapped[str | None] = mapped_column(String(3), nullable=True, index=True)
    location_city: Mapped[str | None] = mapped_column(String(128), nullable=True)
    latitude: Mapped[Decimal | None] = mapped_column(Numeric(10, 6), nullable=True)
    longitude: Mapped[Decimal | None] = mapped_column(Numeric(10, 6), nullable=True)
    sim_swap_flag: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    processed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    risk_score: Mapped[Decimal] = mapped_column(Numeric(5, 2), default=Decimal("0.00"), nullable=False)
    anomaly_score: Mapped[Decimal] = mapped_column(Numeric(5, 2), default=Decimal("0.00"), nullable=False)
    risk_level: Mapped[str] = mapped_column(String(16), default="low", nullable=False)
    scoring_summary: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    ingestion_metadata: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)

    source_account: Mapped["WalletAccount"] = relationship(
        back_populates="outgoing_transactions",
        foreign_keys=[source_account_id],
    )
    destination_account: Mapped["WalletAccount"] = relationship(
        back_populates="incoming_transactions",
        foreign_keys=[destination_account_id],
    )
    initiated_by_customer: Mapped["Customer"] = relationship(
        back_populates="initiated_transactions",
        foreign_keys=[initiated_by_customer_id],
    )
    beneficiary_customer: Mapped["Customer"] = relationship(
        back_populates="beneficiary_transactions",
        foreign_keys=[beneficiary_customer_id],
    )
    alerts: Mapped[list["Alert"]] = relationship(back_populates="transaction")
    location: Mapped["TransactionLocation | None"] = relationship(
        back_populates="transaction",
        cascade="all, delete-orphan",
        uselist=False,
    )
    risk_scores: Mapped[list["RiskScore"]] = relationship(back_populates="transaction")
    case_links: Mapped[list["CaseTransactionLink"]] = relationship(back_populates="transaction")
    device: Mapped["Device | None"] = relationship(
        "Device",
        primaryjoin="foreign(Transaction.device_id) == Device.device_fingerprint",
        viewonly=True,
        back_populates="transactions",
    )


class TransactionLocation(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "transaction_locations"
    __table_args__ = (
        Index("ix_transaction_locations_country_city", "country_code", "city"),
        Index("ix_transaction_locations_source_type", "source_type"),
    )

    transaction_id: Mapped[str] = mapped_column(
        ForeignKey("transactions.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
    )
    source_type: Mapped[str] = mapped_column(String(32), default=LocationSource.IP_GEO.value, nullable=False)
    country_code: Mapped[str | None] = mapped_column(String(3), nullable=True, index=True)
    region: Mapped[str | None] = mapped_column(String(128), nullable=True)
    city: Mapped[str | None] = mapped_column(String(128), nullable=True)
    latitude: Mapped[Decimal | None] = mapped_column(Numeric(10, 6), nullable=True)
    longitude: Mapped[Decimal | None] = mapped_column(Numeric(10, 6), nullable=True)
    accuracy_meters: Mapped[int | None] = mapped_column(nullable=True)
    asn: Mapped[str | None] = mapped_column(String(64), nullable=True)
    mcc: Mapped[str | None] = mapped_column(String(8), nullable=True)
    mnc: Mapped[str | None] = mapped_column(String(8), nullable=True)
    raw_provider_payload: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)

    transaction: Mapped["Transaction"] = relationship(back_populates="location")

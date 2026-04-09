from enum import StrEnum
from typing import TYPE_CHECKING

from sqlalchemy import Float, Index, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.modules.accounts.models import WalletAccount
    from app.modules.alerts.models import Alert
    from app.modules.blacklists.models import BlacklistEntry
    from app.modules.devices.models import Device
    from app.modules.fraud.models import RiskScore
    from app.modules.transactions.models import Transaction


class KycStatus(StrEnum):
    PENDING = "pending"
    VERIFIED = "verified"
    RESTRICTED = "restricted"


class Customer(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "customers"
    __table_args__ = (
        Index("ix_customers_country_kyc", "country_code", "kyc_status"),
        Index("ix_customers_segment_risk", "segment", "risk_score"),
    )

    external_customer_ref: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    full_name: Mapped[str] = mapped_column(String(255), nullable=False)
    phone_number: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    email: Mapped[str | None] = mapped_column(String(255), nullable=True)
    segment: Mapped[str] = mapped_column(String(64), default="retail", nullable=False)
    country_code: Mapped[str] = mapped_column(String(3), default="UG", nullable=False)
    kyc_status: Mapped[str] = mapped_column(String(32), default=KycStatus.VERIFIED.value, nullable=False)
    risk_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)

    accounts: Mapped[list["WalletAccount"]] = relationship(back_populates="customer")
    initiated_transactions: Mapped[list["Transaction"]] = relationship(
        back_populates="initiated_by_customer",
        foreign_keys="Transaction.initiated_by_customer_id",
    )
    beneficiary_transactions: Mapped[list["Transaction"]] = relationship(
        back_populates="beneficiary_customer",
        foreign_keys="Transaction.beneficiary_customer_id",
    )
    alerts: Mapped[list["Alert"]] = relationship(back_populates="customer")
    risk_scores: Mapped[list["RiskScore"]] = relationship(back_populates="customer")
    blacklist_entries: Mapped[list["BlacklistEntry"]] = relationship(back_populates="customer")
    devices: Mapped[list["Device"]] = relationship(back_populates="owner_customer")

from datetime import datetime
from decimal import Decimal
from enum import StrEnum
from typing import TYPE_CHECKING, Any

from sqlalchemy import JSON, DateTime, ForeignKey, Index, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.modules.accounts.models import WalletAccount
    from app.modules.alerts.models import Alert
    from app.modules.customers.models import Customer
    from app.modules.devices.models import Device
    from app.modules.transactions.models import Transaction


class FraudRuleStatus(StrEnum):
    DRAFT = "draft"
    ACTIVE = "active"
    DISABLED = "disabled"
    RETIRED = "retired"


class FraudRuleSeverity(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class FraudRuleCategory(StrEnum):
    VELOCITY = "velocity"
    GEOLOCATION = "geolocation"
    DEVICE = "device"
    BENEFICIARY = "beneficiary"
    AML = "aml"
    BEHAVIORAL = "behavioral"
    CUSTOM = "custom"


class RiskScoreScope(StrEnum):
    TRANSACTION = "transaction"
    CUSTOMER = "customer"
    WALLET_ACCOUNT = "wallet_account"
    DEVICE = "device"


class RiskScoreSource(StrEnum):
    RULES_ENGINE = "rules_engine"
    ANOMALY_MODEL = "anomaly_model"
    HYBRID = "hybrid"
    MANUAL_OVERRIDE = "manual_override"


class RiskSeverityBand(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class FraudRule(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "fraud_rules"
    __table_args__ = (
        Index("ix_fraud_rules_status_category", "status", "category"),
    )

    code: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    category: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(32), default=FraudRuleStatus.DRAFT.value, nullable=False)
    default_severity: Mapped[str] = mapped_column(
        String(16),
        default=FraudRuleSeverity.MEDIUM.value,
        nullable=False,
    )
    threshold_value: Mapped[Decimal | None] = mapped_column(Numeric(18, 2), nullable=True)
    weight: Mapped[Decimal] = mapped_column(Numeric(5, 2), default=Decimal("1.00"), nullable=False)
    version: Mapped[int] = mapped_column(default=1, nullable=False)
    config_payload: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)

    alerts: Mapped[list["Alert"]] = relationship(back_populates="fraud_rule")
    risk_scores: Mapped[list["RiskScore"]] = relationship(back_populates="fraud_rule")


class RiskScore(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "risk_scores"
    __table_args__ = (
        Index("ix_risk_scores_scope_evaluated", "score_scope", "evaluated_at"),
        Index("ix_risk_scores_transaction_evaluated", "transaction_id", "evaluated_at"),
        Index("ix_risk_scores_customer_evaluated", "customer_id", "evaluated_at"),
        Index("ix_risk_scores_account_evaluated", "wallet_account_id", "evaluated_at"),
        Index("ix_risk_scores_device_evaluated", "device_id", "evaluated_at"),
    )

    transaction_id: Mapped[str | None] = mapped_column(ForeignKey("transactions.id"), nullable=True, index=True)
    customer_id: Mapped[str | None] = mapped_column(ForeignKey("customers.id"), nullable=True, index=True)
    wallet_account_id: Mapped[str | None] = mapped_column(ForeignKey("wallet_accounts.id"), nullable=True, index=True)
    device_id: Mapped[str | None] = mapped_column(ForeignKey("devices.id"), nullable=True, index=True)
    fraud_rule_id: Mapped[str | None] = mapped_column(ForeignKey("fraud_rules.id"), nullable=True, index=True)
    score_scope: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    score_source: Mapped[str] = mapped_column(
        String(32),
        default=RiskScoreSource.HYBRID.value,
        nullable=False,
    )
    total_score: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    anomaly_score: Mapped[Decimal | None] = mapped_column(Numeric(5, 2), nullable=True)
    confidence_score: Mapped[Decimal | None] = mapped_column(Numeric(5, 2), nullable=True)
    severity_band: Mapped[str] = mapped_column(
        String(16),
        default=RiskSeverityBand.LOW.value,
        nullable=False,
        index=True,
    )
    model_version: Mapped[str | None] = mapped_column(String(64), nullable=True)
    rules_version: Mapped[str | None] = mapped_column(String(64), nullable=True)
    factor_summary: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    evaluated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    transaction: Mapped["Transaction | None"] = relationship(back_populates="risk_scores")
    customer: Mapped["Customer | None"] = relationship(back_populates="risk_scores")
    wallet_account: Mapped["WalletAccount | None"] = relationship(back_populates="risk_scores")
    device: Mapped["Device | None"] = relationship(back_populates="risk_scores")
    fraud_rule: Mapped["FraudRule | None"] = relationship(back_populates="risk_scores")
    alerts: Mapped[list["Alert"]] = relationship(back_populates="risk_score")

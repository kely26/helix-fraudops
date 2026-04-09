from datetime import datetime
from enum import StrEnum
from typing import TYPE_CHECKING, Any

from sqlalchemy import JSON, DateTime, ForeignKey, Index, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.modules.accounts.models import WalletAccount
    from app.modules.cases.models import Case
    from app.modules.customers.models import Customer
    from app.modules.fraud.models import FraudRule, RiskScore
    from app.modules.notifications.models import NotificationEvent
    from app.modules.transactions.models import Transaction
    from app.modules.users.models import User


class AlertSeverity(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class AlertStatus(StrEnum):
    OPEN = "open"
    UNDER_REVIEW = "under_review"
    ESCALATED = "escalated"
    FALSE_POSITIVE = "false_positive"
    CONFIRMED_FRAUD = "confirmed_fraud"
    RESOLVED = "resolved"


class AlertActionType(StrEnum):
    SYSTEM_CREATED = "system_created"
    SYSTEM_UPDATED = "system_updated"
    ASSIGNED = "assigned"
    STATUS_CHANGED = "status_changed"
    ESCALATED = "escalated"
    CLOSED = "closed"


class Alert(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "alerts"
    __table_args__ = (
        Index("ix_alerts_status_severity_detected", "status", "severity", "detected_at"),
        Index("ix_alerts_assignee_status", "assigned_to_user_id", "status"),
    )

    transaction_id: Mapped[str] = mapped_column(ForeignKey("transactions.id", ondelete="CASCADE"), nullable=False)
    customer_id: Mapped[str] = mapped_column(ForeignKey("customers.id"), nullable=False, index=True)
    account_id: Mapped[str] = mapped_column(ForeignKey("wallet_accounts.id"), nullable=False, index=True)
    assigned_to_user_id: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    case_id: Mapped[str | None] = mapped_column(ForeignKey("cases.id"), nullable=True, index=True)
    fraud_rule_id: Mapped[str | None] = mapped_column(ForeignKey("fraud_rules.id"), nullable=True, index=True)
    risk_score_id: Mapped[str | None] = mapped_column(ForeignKey("risk_scores.id"), nullable=True, index=True)
    rule_code: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    severity: Mapped[str] = mapped_column(String(16), nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(32), default=AlertStatus.OPEN.value, nullable=False, index=True)
    score: Mapped[float] = mapped_column(Numeric(5, 2), nullable=False)
    rule_hits: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    detected_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    resolution_reason: Mapped[str | None] = mapped_column(Text, nullable=True)

    transaction: Mapped["Transaction"] = relationship(back_populates="alerts")
    customer: Mapped["Customer"] = relationship(back_populates="alerts")
    account: Mapped["WalletAccount"] = relationship(back_populates="alerts")
    assigned_to_user: Mapped["User | None"] = relationship(back_populates="assigned_alerts")
    case: Mapped["Case | None"] = relationship(back_populates="alerts")
    fraud_rule: Mapped["FraudRule | None"] = relationship(back_populates="alerts")
    risk_score: Mapped["RiskScore | None"] = relationship(back_populates="alerts")
    notification_events: Mapped[list["NotificationEvent"]] = relationship(back_populates="alert")
    timeline_events: Mapped[list["AlertEvent"]] = relationship(
        back_populates="alert",
        cascade="all, delete-orphan",
        order_by="AlertEvent.occurred_at.asc()",
    )


class AlertEvent(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "alert_events"
    __table_args__ = (
        Index("ix_alert_events_alert_occurred", "alert_id", "occurred_at"),
        Index("ix_alert_events_action_occurred", "action", "occurred_at"),
    )

    alert_id: Mapped[str] = mapped_column(ForeignKey("alerts.id", ondelete="CASCADE"), nullable=False, index=True)
    actor_user_id: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True, index=True)
    action: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    previous_status: Mapped[str | None] = mapped_column(String(32), nullable=True)
    new_status: Mapped[str | None] = mapped_column(String(32), nullable=True)
    note: Mapped[str | None] = mapped_column(Text, nullable=True)
    event_metadata: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)

    alert: Mapped["Alert"] = relationship(back_populates="timeline_events")
    actor_user: Mapped["User | None"] = relationship()


FraudAlert = Alert

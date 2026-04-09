from datetime import datetime
from enum import StrEnum
from typing import TYPE_CHECKING, Any

from sqlalchemy import JSON, Boolean, DateTime, ForeignKey, Index, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.modules.alerts.models import Alert
    from app.modules.notifications.models import NotificationEvent
    from app.modules.transactions.models import Transaction
    from app.modules.users.models import User


class CaseStatus(StrEnum):
    NEW = "new"
    ACTIVE = "active"
    PENDING_EXTERNAL_INFO = "pending_external_info"
    CONFIRMED_FRAUD = "confirmed_fraud"
    CLOSED = "closed"


class CasePriority(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class CaseEventActionType(StrEnum):
    CREATED = "created"
    CREATED_FROM_ALERT = "created_from_alert"
    ASSIGNED = "assigned"
    STATUS_CHANGED = "status_changed"
    NOTE_ADDED = "note_added"
    TRANSACTIONS_ATTACHED = "transactions_attached"
    ALERTS_LINKED = "alerts_linked"
    UPDATED = "updated"


class Case(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "cases"
    __table_args__ = (
        Index("ix_cases_status_priority_created", "status", "priority", "created_at"),
        Index("ix_cases_assignee_status", "assigned_to_user_id", "status"),
    )

    case_number: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(32), default=CaseStatus.NEW.value, nullable=False, index=True)
    priority: Mapped[str] = mapped_column(String(16), default=CasePriority.MEDIUM.value, nullable=False, index=True)
    assigned_to_user_id: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True, index=True)
    opened_by_user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    resolution_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    alerts: Mapped[list["Alert"]] = relationship(back_populates="case")
    notes: Mapped[list["CaseNote"]] = relationship(back_populates="case", cascade="all, delete-orphan")
    notification_events: Mapped[list["NotificationEvent"]] = relationship(back_populates="case")
    assigned_to_user: Mapped["User | None"] = relationship(
        back_populates="assigned_cases",
        foreign_keys=[assigned_to_user_id],
    )
    opened_by_user: Mapped["User"] = relationship(
        back_populates="opened_cases",
        foreign_keys=[opened_by_user_id],
    )
    related_transactions: Mapped[list["CaseTransactionLink"]] = relationship(
        back_populates="case",
        cascade="all, delete-orphan",
        order_by="CaseTransactionLink.created_at.asc()",
    )
    timeline_events: Mapped[list["CaseEvent"]] = relationship(
        back_populates="case",
        cascade="all, delete-orphan",
        order_by="CaseEvent.occurred_at.asc()",
    )


class CaseNote(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "case_notes"
    __table_args__ = (
        Index("ix_case_notes_case_created", "case_id", "created_at"),
    )

    case_id: Mapped[str] = mapped_column(ForeignKey("cases.id", ondelete="CASCADE"), nullable=False, index=True)
    author_user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), nullable=False)
    note_text: Mapped[str] = mapped_column(Text, nullable=False)
    is_internal: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    case: Mapped["Case"] = relationship(back_populates="notes")
    author: Mapped["User"] = relationship(back_populates="case_notes")


class CaseTransactionLink(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "case_transaction_links"
    __table_args__ = (
        UniqueConstraint("case_id", "transaction_id", name="uq_case_transaction_link"),
        Index("ix_case_transaction_links_case_created", "case_id", "created_at"),
        Index("ix_case_transaction_links_transaction", "transaction_id"),
    )

    case_id: Mapped[str] = mapped_column(ForeignKey("cases.id", ondelete="CASCADE"), nullable=False, index=True)
    transaction_id: Mapped[str] = mapped_column(
        ForeignKey("transactions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    linked_by_user_id: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True, index=True)
    note: Mapped[str | None] = mapped_column(Text, nullable=True)

    case: Mapped["Case"] = relationship(back_populates="related_transactions")
    transaction: Mapped["Transaction"] = relationship(back_populates="case_links")
    linked_by_user: Mapped["User | None"] = relationship(
        foreign_keys=[linked_by_user_id],
    )


class CaseEvent(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "case_events"
    __table_args__ = (
        Index("ix_case_events_case_occurred", "case_id", "occurred_at"),
        Index("ix_case_events_action_occurred", "action", "occurred_at"),
    )

    case_id: Mapped[str] = mapped_column(ForeignKey("cases.id", ondelete="CASCADE"), nullable=False, index=True)
    actor_user_id: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True, index=True)
    action: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    previous_status: Mapped[str | None] = mapped_column(String(32), nullable=True)
    new_status: Mapped[str | None] = mapped_column(String(32), nullable=True)
    note: Mapped[str | None] = mapped_column(Text, nullable=True)
    event_metadata: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)

    case: Mapped["Case"] = relationship(back_populates="timeline_events")
    actor_user: Mapped["User | None"] = relationship(
        foreign_keys=[actor_user_id],
    )


InvestigationCase = Case

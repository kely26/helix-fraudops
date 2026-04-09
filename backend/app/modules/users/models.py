from datetime import datetime
from enum import StrEnum
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Table,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin
from app.modules.blacklists.models import BlacklistEntry
from app.modules.cases.models import Case

if TYPE_CHECKING:
    from app.modules.alerts.models import Alert
    from app.modules.audit.models import AuditLog
    from app.modules.auth.models import RefreshTokenSession
    from app.modules.cases.models import CaseNote
    from app.modules.notifications.models import NotificationEvent


user_roles = Table(
    "user_roles",
    Base.metadata,
    Column("user_id", ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
    Column("role_id", ForeignKey("roles.id", ondelete="CASCADE"), primary_key=True),
)


role_permissions = Table(
    "role_permissions",
    Base.metadata,
    Column("role_id", ForeignKey("roles.id", ondelete="CASCADE"), primary_key=True),
    Column("permission_id", ForeignKey("permissions.id", ondelete="CASCADE"), primary_key=True),
)


class UserRole(StrEnum):
    ADMIN = "admin"
    FRAUD_ANALYST = "fraud_analyst"
    INVESTIGATOR = "investigator"
    VIEWER = "viewer"


class UserStatus(StrEnum):
    ACTIVE = "active"
    DISABLED = "disabled"


class RoleStatus(StrEnum):
    ACTIVE = "active"
    INACTIVE = "inactive"


class PermissionDomain(StrEnum):
    AUTH = "auth"
    CUSTOMERS = "customers"
    ACCOUNTS = "accounts"
    TRANSACTIONS = "transactions"
    ALERTS = "alerts"
    CASES = "cases"
    REPORTS = "reports"
    ADMIN = "admin"
    AUDIT = "audit"


class Role(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "roles"
    __table_args__ = (
        Index("ix_roles_status_code", "status", "code"),
    )

    code: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(128), unique=True, nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(32), default=RoleStatus.ACTIVE.value, nullable=False)
    is_system: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    users: Mapped[list["User"]] = relationship(secondary=user_roles, back_populates="roles")
    permissions: Mapped[list["Permission"]] = relationship(
        secondary=role_permissions,
        back_populates="roles",
    )


class Permission(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "permissions"
    __table_args__ = (
        Index("ix_permissions_domain_action", "domain", "action"),
    )

    code: Mapped[str] = mapped_column(String(128), unique=True, nullable=False, index=True)
    domain: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    action: Mapped[str] = mapped_column(String(64), nullable=False)
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_sensitive: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    roles: Mapped[list["Role"]] = relationship(
        secondary=role_permissions,
        back_populates="permissions",
    )


class User(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "users"
    __table_args__ = (
        Index("ix_users_role_status", "role", "status"),
    )

    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    full_name: Mapped[str] = mapped_column(String(255), nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(50), default=UserStatus.ACTIVE.value, nullable=False)
    failed_login_attempts: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    locked_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    refresh_sessions: Mapped[list["RefreshTokenSession"]] = relationship(back_populates="user")
    opened_cases: Mapped[list["Case"]] = relationship(
        back_populates="opened_by_user",
        foreign_keys=[Case.opened_by_user_id],
    )
    assigned_cases: Mapped[list["Case"]] = relationship(
        back_populates="assigned_to_user",
        foreign_keys=[Case.assigned_to_user_id],
    )
    assigned_alerts: Mapped[list["Alert"]] = relationship(back_populates="assigned_to_user")
    case_notes: Mapped[list["CaseNote"]] = relationship(back_populates="author")
    audit_logs: Mapped[list["AuditLog"]] = relationship(back_populates="actor")
    roles: Mapped[list["Role"]] = relationship(secondary=user_roles, back_populates="users")
    created_blacklist_entries: Mapped[list["BlacklistEntry"]] = relationship(
        back_populates="created_by_user",
        foreign_keys=[BlacklistEntry.created_by_user_id],
    )
    reviewed_blacklist_entries: Mapped[list["BlacklistEntry"]] = relationship(
        back_populates="reviewed_by_user",
        foreign_keys=[BlacklistEntry.reviewed_by_user_id],
    )
    notification_events: Mapped[list["NotificationEvent"]] = relationship(back_populates="recipient_user")

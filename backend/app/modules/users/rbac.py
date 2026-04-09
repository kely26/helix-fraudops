from dataclasses import dataclass
from enum import StrEnum

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.modules.users.models import Permission, PermissionDomain, Role, RoleStatus, User, UserRole


class PermissionCode(StrEnum):
    AUTH_PROFILE_READ = "auth.profile.read"
    AUTH_ACCESS_CONTEXT_READ = "auth.access_context.read"
    CUSTOMERS_READ = "customers.read"
    ACCOUNTS_READ = "accounts.read"
    TRANSACTIONS_READ = "transactions.read"
    TRANSACTIONS_INGEST = "transactions.ingest"
    TRANSACTIONS_ASSESS = "transactions.assess"
    ALERTS_READ = "alerts.read"
    ALERTS_WRITE = "alerts.write"
    CASES_READ = "cases.read"
    CASES_WRITE = "cases.write"
    REPORTS_READ = "reports.read"
    ADMIN_USERS_READ = "admin.users.read"
    ADMIN_SETTINGS_READ = "admin.settings.read"
    ADMIN_SETTINGS_WRITE = "admin.settings.write"
    AUDIT_LOGS_READ = "audit.logs.read"


@dataclass(frozen=True)
class PermissionDefinition:
    domain: PermissionDomain
    action: str
    name: str
    description: str
    is_sensitive: bool = False


@dataclass(frozen=True)
class RoleDefinition:
    name: str
    description: str
    permissions: tuple[PermissionCode, ...]


PERMISSION_DEFINITIONS: dict[PermissionCode, PermissionDefinition] = {
    PermissionCode.AUTH_PROFILE_READ: PermissionDefinition(
        domain=PermissionDomain.AUTH,
        action="read_profile",
        name="Read Authentication Profile",
        description="View the authenticated operator profile and access context.",
    ),
    PermissionCode.AUTH_ACCESS_CONTEXT_READ: PermissionDefinition(
        domain=PermissionDomain.AUTH,
        action="read_access_context",
        name="Read Access Context",
        description="Inspect the authenticated operator role and permission set.",
    ),
    PermissionCode.CUSTOMERS_READ: PermissionDefinition(
        domain=PermissionDomain.CUSTOMERS,
        action="read",
        name="Read Customers",
        description="View customer profiles and KYC status.",
    ),
    PermissionCode.ACCOUNTS_READ: PermissionDefinition(
        domain=PermissionDomain.ACCOUNTS,
        action="read",
        name="Read Accounts",
        description="View wallet account details and account risk posture.",
    ),
    PermissionCode.TRANSACTIONS_READ: PermissionDefinition(
        domain=PermissionDomain.TRANSACTIONS,
        action="read",
        name="Read Transactions",
        description="View ingested transactions and scoring outcomes.",
    ),
    PermissionCode.TRANSACTIONS_INGEST: PermissionDefinition(
        domain=PermissionDomain.TRANSACTIONS,
        action="ingest",
        name="Ingest Transactions",
        description="Submit transactions into the monitoring pipeline.",
        is_sensitive=True,
    ),
    PermissionCode.TRANSACTIONS_ASSESS: PermissionDefinition(
        domain=PermissionDomain.TRANSACTIONS,
        action="assess",
        name="Assess Transactions",
        description="Trigger manual fraud assessment for a transaction.",
        is_sensitive=True,
    ),
    PermissionCode.ALERTS_READ: PermissionDefinition(
        domain=PermissionDomain.ALERTS,
        action="read",
        name="Read Alerts",
        description="View fraud alerts and their triage status.",
    ),
    PermissionCode.ALERTS_WRITE: PermissionDefinition(
        domain=PermissionDomain.ALERTS,
        action="write",
        name="Manage Alerts",
        description="Update fraud alerts, assignments, and dispositions.",
        is_sensitive=True,
    ),
    PermissionCode.CASES_READ: PermissionDefinition(
        domain=PermissionDomain.CASES,
        action="read",
        name="Read Cases",
        description="View investigation cases and their notes.",
    ),
    PermissionCode.CASES_WRITE: PermissionDefinition(
        domain=PermissionDomain.CASES,
        action="write",
        name="Manage Cases",
        description="Create and update investigation cases and notes.",
        is_sensitive=True,
    ),
    PermissionCode.REPORTS_READ: PermissionDefinition(
        domain=PermissionDomain.REPORTS,
        action="read",
        name="Read Reports",
        description="View dashboards and operational reporting.",
    ),
    PermissionCode.ADMIN_USERS_READ: PermissionDefinition(
        domain=PermissionDomain.ADMIN,
        action="read_users",
        name="Read Admin Users",
        description="View internal operator accounts and administration data.",
        is_sensitive=True,
    ),
    PermissionCode.ADMIN_SETTINGS_READ: PermissionDefinition(
        domain=PermissionDomain.ADMIN,
        action="read_settings",
        name="Read System Settings",
        description="View sensitive fraud system settings and thresholds.",
        is_sensitive=True,
    ),
    PermissionCode.ADMIN_SETTINGS_WRITE: PermissionDefinition(
        domain=PermissionDomain.ADMIN,
        action="write_settings",
        name="Manage System Settings",
        description="Update fraud thresholds and administrative platform settings.",
        is_sensitive=True,
    ),
    PermissionCode.AUDIT_LOGS_READ: PermissionDefinition(
        domain=PermissionDomain.AUDIT,
        action="read",
        name="Read Audit Logs",
        description="View sensitive system audit trail entries.",
        is_sensitive=True,
    ),
}


ROLE_DEFINITIONS: dict[UserRole, RoleDefinition] = {
    UserRole.ADMIN: RoleDefinition(
        name="Administrator",
        description="Full administrative access across the fraud monitoring platform.",
        permissions=tuple(PermissionCode),
    ),
    UserRole.FRAUD_ANALYST: RoleDefinition(
        name="Fraud Analyst",
        description="Operational analyst responsible for triage, scoring, and case initiation.",
        permissions=(
            PermissionCode.AUTH_PROFILE_READ,
            PermissionCode.AUTH_ACCESS_CONTEXT_READ,
            PermissionCode.CUSTOMERS_READ,
            PermissionCode.ACCOUNTS_READ,
            PermissionCode.TRANSACTIONS_READ,
            PermissionCode.TRANSACTIONS_INGEST,
            PermissionCode.TRANSACTIONS_ASSESS,
            PermissionCode.ALERTS_READ,
            PermissionCode.ALERTS_WRITE,
            PermissionCode.CASES_READ,
            PermissionCode.CASES_WRITE,
            PermissionCode.REPORTS_READ,
        ),
    ),
    UserRole.INVESTIGATOR: RoleDefinition(
        name="Investigator",
        description="Investigator responsible for alert follow-up and case resolution.",
        permissions=(
            PermissionCode.AUTH_PROFILE_READ,
            PermissionCode.AUTH_ACCESS_CONTEXT_READ,
            PermissionCode.CUSTOMERS_READ,
            PermissionCode.ACCOUNTS_READ,
            PermissionCode.TRANSACTIONS_READ,
            PermissionCode.ALERTS_READ,
            PermissionCode.ALERTS_WRITE,
            PermissionCode.CASES_READ,
            PermissionCode.CASES_WRITE,
            PermissionCode.REPORTS_READ,
        ),
    ),
    UserRole.VIEWER: RoleDefinition(
        name="Viewer",
        description="Read-only access for supervisors and non-operational observers.",
        permissions=(
            PermissionCode.AUTH_PROFILE_READ,
            PermissionCode.AUTH_ACCESS_CONTEXT_READ,
            PermissionCode.CUSTOMERS_READ,
            PermissionCode.ACCOUNTS_READ,
            PermissionCode.TRANSACTIONS_READ,
            PermissionCode.ALERTS_READ,
            PermissionCode.CASES_READ,
            PermissionCode.REPORTS_READ,
        ),
    ),
}


def seed_rbac_catalog(db: Session) -> dict[UserRole, Role]:
    permission_index = {
        permission.code: permission
        for permission in db.scalars(select(Permission)).all()
    }
    for permission_code, definition in PERMISSION_DEFINITIONS.items():
        permission = permission_index.get(permission_code.value)
        if permission is None:
            permission = Permission(
                code=permission_code.value,
                domain=definition.domain.value,
                action=definition.action,
                name=definition.name,
                description=definition.description,
                is_sensitive=definition.is_sensitive,
            )
            db.add(permission)
            permission_index[permission_code.value] = permission
        else:
            permission.domain = definition.domain.value
            permission.action = definition.action
            permission.name = definition.name
            permission.description = definition.description
            permission.is_sensitive = definition.is_sensitive

    db.flush()

    existing_roles = {
        role.code: role
        for role in db.scalars(select(Role).options(selectinload(Role.permissions))).all()
    }
    role_index: dict[UserRole, Role] = {}
    for role_code, definition in ROLE_DEFINITIONS.items():
        role = existing_roles.get(role_code.value)
        if role is None:
            role = Role(
                code=role_code.value,
                name=definition.name,
                description=definition.description,
                status=RoleStatus.ACTIVE.value,
                is_system=True,
            )
            db.add(role)
        else:
            role.name = definition.name
            role.description = definition.description
            role.status = RoleStatus.ACTIVE.value
            role.is_system = True

        role.permissions = [permission_index[permission_code.value] for permission_code in definition.permissions]
        role_index[role_code] = role

    db.flush()

    users = db.scalars(select(User).options(selectinload(User.roles))).all()
    for user in users:
        try:
            primary_role = role_index[UserRole(user.role)]
        except ValueError:
            continue
        if all(assigned_role.code != primary_role.code for assigned_role in user.roles):
            user.roles.append(primary_role)

    db.flush()
    return role_index


def get_user_role_codes(user: User) -> list[str]:
    role_codes = sorted({role.code for role in user.roles if role.status == RoleStatus.ACTIVE.value})
    if role_codes:
        return role_codes
    if user.role:
        return [user.role]
    return []


def get_user_permission_codes(user: User) -> set[str]:
    permission_codes = {
        permission.code
        for role in user.roles
        if role.status == RoleStatus.ACTIVE.value
        for permission in role.permissions
    }
    if permission_codes:
        return permission_codes

    try:
        fallback_role = UserRole(user.role)
    except ValueError:
        return set()
    return {permission_code.value for permission_code in ROLE_DEFINITIONS[fallback_role].permissions}

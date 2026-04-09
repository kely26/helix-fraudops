"""Shared API dependency aliases."""

from app.core.dependencies import (
    CurrentPermissions,
    CurrentUser,
    DatabaseSession,
    get_current_user,
    require_any_permission,
    require_permissions,
    require_roles,
)
from app.modules.users.rbac import PermissionCode

__all__ = [
    "CurrentPermissions",
    "CurrentUser",
    "DatabaseSession",
    "PermissionCode",
    "get_current_user",
    "require_any_permission",
    "require_permissions",
    "require_roles",
]

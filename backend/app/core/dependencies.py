from datetime import datetime, timezone
from collections.abc import Callable
from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.security import TokenError, decode_token
from app.db.session import get_db_session
from app.modules.users.models import Role, User, UserRole, UserStatus
from app.modules.users.rbac import PermissionCode, get_user_permission_codes

DatabaseSession = Annotated[Session, Depends(get_db_session)]
bearer_scheme = HTTPBearer(auto_error=False)
UNAUTHORIZED_DETAIL = "Authentication required"
FORBIDDEN_DETAIL = "Access denied"


def get_current_user(
    db: DatabaseSession,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)] = None,
) -> User:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=UNAUTHORIZED_DETAIL)
    token = credentials.credentials
    try:
        payload = decode_token(token, "access")
    except TokenError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=UNAUTHORIZED_DETAIL) from exc

    user = db.scalar(
        select(User)
        .options(selectinload(User.roles).selectinload(Role.permissions))
        .where(User.id == payload["sub"])
    )
    locked_until = user.locked_until if user else None
    if locked_until and locked_until.tzinfo is None:
        locked_until = locked_until.replace(tzinfo=timezone.utc)
    user_locked = bool(locked_until and locked_until.astimezone(timezone.utc) > datetime.now(timezone.utc))
    if not user or user.status != UserStatus.ACTIVE.value or user_locked:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=UNAUTHORIZED_DETAIL)
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


def get_current_permissions(user: CurrentUser) -> set[str]:
    return get_user_permission_codes(user)


CurrentPermissions = Annotated[set[str], Depends(get_current_permissions)]


def require_roles(*roles: UserRole) -> Callable[[User], User]:
    allowed_roles = {role.value for role in roles}

    def role_dependency(user: CurrentUser) -> User:
        if user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=FORBIDDEN_DETAIL,
            )
        return user

    return role_dependency


def require_permissions(*permissions: PermissionCode | str) -> Callable[[User], User]:
    required_permissions = {
        permission.value if isinstance(permission, PermissionCode) else permission
        for permission in permissions
    }

    def permission_dependency(user: CurrentUser) -> User:
        granted_permissions = get_user_permission_codes(user)
        if required_permissions - granted_permissions:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=FORBIDDEN_DETAIL,
            )
        return user

    return permission_dependency


def require_any_permission(*permissions: PermissionCode | str) -> Callable[[User], User]:
    allowed_permissions = {
        permission.value if isinstance(permission, PermissionCode) else permission
        for permission in permissions
    }

    def permission_dependency(user: CurrentUser) -> User:
        granted_permissions = get_user_permission_codes(user)
        if not granted_permissions.intersection(allowed_permissions):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=FORBIDDEN_DETAIL,
            )
        return user

    return permission_dependency

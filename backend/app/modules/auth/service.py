from datetime import datetime, timedelta, timezone
from uuid import uuid4

from fastapi import Request
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.config import get_settings
from app.core.exceptions import APIError
from app.core.security import (
    TokenError,
    create_access_token,
    create_realtime_token,
    create_refresh_token,
    decode_token,
    verify_password,
)
from app.modules.audit.service import record_audit_event
from app.modules.auth.models import RefreshTokenSession
from app.modules.auth.schemas import RealtimeTokenResponse, UserProfileResponse
from app.modules.users.models import Role, User, UserStatus
from app.modules.users.rbac import get_user_permission_codes, get_user_role_codes


def _as_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def _user_security_snapshot(user: User) -> dict[str, object]:
    return {
        "email": user.email,
        "role": user.role,
        "status": user.status,
        "failed_login_attempts": user.failed_login_attempts,
        "last_login_at": user.last_login_at,
        "locked_until": user.locked_until,
    }


def _authentication_error() -> APIError:
    return APIError(status_code=401, code="invalid_credentials", message="Invalid email or password")


def _session_authentication_error() -> APIError:
    return APIError(status_code=401, code="authentication_failed", message="Authentication failed")


def _is_user_locked(user: User) -> bool:
    return user.locked_until is not None and _as_utc(user.locked_until) > datetime.now(timezone.utc)


def _load_user_security_context_by_email(db: Session, email: str) -> User | None:
    return db.scalar(
        select(User)
        .options(selectinload(User.roles).selectinload(Role.permissions))
        .where(User.email == email)
    )


def _load_user_security_context_by_id(db: Session, user_id: str) -> User | None:
    return db.scalar(
        select(User)
        .options(selectinload(User.roles).selectinload(Role.permissions))
        .where(User.id == user_id)
    )


def build_user_profile_response(user: User) -> UserProfileResponse:
    return UserProfileResponse(
        user_id=user.id,
        email=user.email,
        full_name=user.full_name,
        role=user.role,
        roles=get_user_role_codes(user),
        permissions=sorted(get_user_permission_codes(user)),
        status=user.status,
        last_login_at=user.last_login_at,
    )


def build_realtime_token_response(user: User) -> RealtimeTokenResponse:
    settings = get_settings()
    token = create_realtime_token(
        user.id,
        user.email,
        user.role,
        sorted(get_user_permission_codes(user)),
    )
    return RealtimeTokenResponse(
        access_token=token,
        expires_in_minutes=settings.realtime_token_expire_minutes,
    )


def _issue_token_pair(db: Session, user: User, request: Request | None) -> dict[str, str | int]:
    settings = get_settings()
    refresh_jti = str(uuid4())
    session = RefreshTokenSession(
        user_id=user.id,
        jti=refresh_jti,
        ip_address=request.client.host if request and request.client else None,
        user_agent=request.headers.get("user-agent") if request else None,
        expires_at=datetime.now(timezone.utc) + timedelta(minutes=settings.refresh_token_expire_minutes),
    )
    db.add(session)
    db.flush()

    access_token = create_access_token(user.id, user.email, user.role)
    refresh_token = create_refresh_token(user.id, session.id, refresh_jti)
    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "access_token_expires_in_minutes": settings.access_token_expire_minutes,
        "refresh_token_expires_in_minutes": settings.refresh_token_expire_minutes,
        "role": user.role,
        "roles": get_user_role_codes(user),
        "permissions": sorted(get_user_permission_codes(user)),
        "full_name": user.full_name,
    }


def authenticate_user(db: Session, *, email: str, password: str, request: Request | None) -> dict[str, str | int]:
    normalized_email = email.lower().strip()
    settings = get_settings()
    user = _load_user_security_context_by_email(db, normalized_email)
    if not user:
        record_audit_event(
            db,
            action="auth.login.failed",
            entity_type="user",
            entity_id=None,
            request=request,
            metadata={"email": normalized_email, "reason": "user_not_found"},
            outcome="failure",
            is_sensitive=True,
        )
        db.commit()
        raise _authentication_error()
    if user.status != UserStatus.ACTIVE.value:
        user_snapshot = _user_security_snapshot(user)
        record_audit_event(
            db,
            action="auth.login.failed",
            entity_type="user",
            entity_id=user.id,
            actor_user_id=user.id,
            request=request,
            metadata={"email": user.email, "reason": "user_inactive"},
            outcome="failure",
            before_snapshot=user_snapshot,
            after_snapshot=user_snapshot,
            is_sensitive=True,
        )
        db.commit()
        raise _authentication_error()
    if _is_user_locked(user):
        user_snapshot = _user_security_snapshot(user)
        record_audit_event(
            db,
            action="auth.login.failed",
            entity_type="user",
            entity_id=user.id,
            actor_user_id=user.id,
            request=request,
            metadata={"email": user.email, "reason": "account_locked", "locked_until": user.locked_until},
            outcome="failure",
            before_snapshot=user_snapshot,
            after_snapshot=user_snapshot,
            is_sensitive=True,
        )
        db.commit()
        raise _authentication_error()
    if not verify_password(password, user.hashed_password):
        before_snapshot = _user_security_snapshot(user)
        user.failed_login_attempts += 1
        if user.failed_login_attempts >= settings.auth_max_failed_login_attempts:
            user.locked_until = datetime.now(timezone.utc) + timedelta(minutes=settings.auth_lockout_minutes)
        record_audit_event(
            db,
            action="auth.login.failed",
            entity_type="user",
            entity_id=user.id,
            actor_user_id=user.id,
            request=request,
            metadata={
                "email": user.email,
                "failed_login_attempts": user.failed_login_attempts,
                "locked_until": user.locked_until,
            },
            outcome="failure",
            before_snapshot=before_snapshot,
            after_snapshot=_user_security_snapshot(user),
            is_sensitive=True,
        )
        db.commit()
        raise _authentication_error()

    before_snapshot = _user_security_snapshot(user)
    user.failed_login_attempts = 0
    user.last_login_at = datetime.now(timezone.utc)
    user.locked_until = None
    token_pair = _issue_token_pair(db, user, request)
    record_audit_event(
        db,
        action="auth.login",
        entity_type="user",
        entity_id=user.id,
        actor_user_id=user.id,
        request=request,
        metadata={"email": user.email, "role": user.role},
        before_snapshot=before_snapshot,
        after_snapshot=_user_security_snapshot(user),
        is_sensitive=True,
    )
    db.commit()
    return token_pair


def refresh_authentication(db: Session, *, refresh_token: str, request: Request | None) -> dict[str, str | int]:
    try:
        payload = decode_token(refresh_token, "refresh")
    except TokenError as exc:
        raise _session_authentication_error() from exc
    session = db.scalar(
        select(RefreshTokenSession).where(RefreshTokenSession.id == payload["session_id"])
    )
    if (
        not session
        or session.jti != payload.get("jti")
        or session.revoked_at
        or _as_utc(session.expires_at) <= datetime.now(timezone.utc)
    ):
        raise _session_authentication_error()

    user = _load_user_security_context_by_id(db, payload["sub"])
    if not user or user.status != UserStatus.ACTIVE.value or _is_user_locked(user):
        raise _session_authentication_error()

    previous_revoked_at = session.revoked_at
    session.revoked_at = datetime.now(timezone.utc)
    token_pair = _issue_token_pair(db, user, request)
    record_audit_event(
        db,
        action="auth.refresh",
        entity_type="session",
        entity_id=session.id,
        actor_user_id=user.id,
        request=request,
        metadata={"user_id": user.id},
        before_snapshot={"revoked_at": previous_revoked_at, "user_id": user.id},
        after_snapshot={"revoked_at": session.revoked_at, "user_id": user.id},
        is_sensitive=True,
    )
    db.commit()
    return token_pair


def revoke_refresh_session(db: Session, *, refresh_token: str, request: Request | None) -> None:
    try:
        payload = decode_token(refresh_token, "refresh")
    except TokenError:
        return
    session = db.scalar(
        select(RefreshTokenSession).where(RefreshTokenSession.id == payload["session_id"])
    )
    if not session or session.jti != payload.get("jti"):
        return
    previous_revoked_at = session.revoked_at
    if not session.revoked_at:
        session.revoked_at = datetime.now(timezone.utc)
    record_audit_event(
        db,
        action="auth.logout",
        entity_type="session",
        entity_id=payload["session_id"],
        actor_user_id=payload["sub"],
        request=request,
        metadata={"session_id": payload["session_id"]},
        before_snapshot={"revoked_at": previous_revoked_at},
        after_snapshot={"revoked_at": session.revoked_at},
        is_sensitive=True,
    )
    db.commit()

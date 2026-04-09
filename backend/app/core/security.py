from datetime import datetime, timedelta, timezone
import re
from typing import Any
from uuid import uuid4

import jwt
from passlib.context import CryptContext

from app.core.config import get_settings


def _build_password_context() -> CryptContext:
    try:
        argon2_context = CryptContext(schemes=["argon2", "pbkdf2_sha256"], deprecated="auto")
        if argon2_context.handler("argon2").has_backend():
            return argon2_context
    except Exception:
        pass
    return CryptContext(schemes=["pbkdf2_sha256"], deprecated="auto")


password_context = _build_password_context()


class TokenError(ValueError):
    """Raised when a token is invalid or expired."""


class PasswordPolicyError(ValueError):
    """Raised when a password does not satisfy the platform policy."""


def hash_password(password: str) -> str:
    return password_context.hash(password)


def verify_password(password: str, hashed_password: str) -> bool:
    return password_context.verify(password, hashed_password)


def validate_password_strength(password: str) -> None:
    if len(password) < 12:
        raise PasswordPolicyError("Password must be at least 12 characters long.")
    checks = {
        "uppercase letter": re.search(r"[A-Z]", password),
        "lowercase letter": re.search(r"[a-z]", password),
        "digit": re.search(r"\d", password),
        "special character": re.search(r"[^A-Za-z0-9]", password),
    }
    missing_checks = [name for name, matched in checks.items() if not matched]
    if missing_checks:
        raise PasswordPolicyError(
            "Password must contain at least one " + ", ".join(missing_checks) + "."
        )


def _build_token(
    *,
    subject: str,
    token_type: str,
    secret: str,
    expires_in_minutes: int,
    extra_claims: dict[str, Any] | None = None,
) -> str:
    settings = get_settings()
    now = datetime.now(timezone.utc)
    payload = {
        "sub": subject,
        "type": token_type,
        "iss": settings.jwt_issuer,
        "aud": settings.jwt_audience,
        "iat": int(now.timestamp()),
        "nbf": int(now.timestamp()),
        "exp": int((now + timedelta(minutes=expires_in_minutes)).timestamp()),
        "jti": str(uuid4()),
    }
    if extra_claims:
        payload.update(extra_claims)
    return jwt.encode(payload, secret, algorithm=settings.jwt_algorithm)


def create_access_token(subject: str, email: str, role: str) -> str:
    settings = get_settings()
    return _build_token(
        subject=subject,
        token_type="access",
        secret=settings.jwt_access_secret,
        expires_in_minutes=settings.access_token_expire_minutes,
        extra_claims={"email": email, "role": role},
    )


def create_realtime_token(subject: str, email: str, role: str, permissions: list[str]) -> str:
    settings = get_settings()
    return _build_token(
        subject=subject,
        token_type="realtime",
        secret=settings.jwt_access_secret,
        expires_in_minutes=settings.realtime_token_expire_minutes,
        extra_claims={"email": email, "role": role, "permissions": permissions},
    )


def create_refresh_token(subject: str, session_id: str, jwt_id: str | None = None) -> str:
    settings = get_settings()
    return _build_token(
        subject=subject,
        token_type="refresh",
        secret=settings.jwt_refresh_secret,
        expires_in_minutes=settings.refresh_token_expire_minutes,
        extra_claims={"session_id": session_id, "jti": jwt_id or str(uuid4())},
    )


def decode_token(token: str, token_type: str) -> dict[str, Any]:
    settings = get_settings()
    secret = settings.jwt_access_secret if token_type in {"access", "realtime"} else settings.jwt_refresh_secret
    try:
        payload = jwt.decode(
            token,
            secret,
            algorithms=[settings.jwt_algorithm],
            audience=settings.jwt_audience,
            issuer=settings.jwt_issuer,
            options={
                "require": ["sub", "type", "iss", "aud", "iat", "nbf", "exp", "jti"],
            },
        )
    except jwt.PyJWTError as exc:
        raise TokenError("Invalid or expired token") from exc
    if payload.get("type") != token_type:
        raise TokenError("Unexpected token type")
    subject = payload.get("sub")
    if not isinstance(subject, str) or not subject.strip():
        raise TokenError("Invalid token subject")
    if token_type == "refresh":
        if not isinstance(payload.get("session_id"), str) or not payload["session_id"].strip():
            raise TokenError("Refresh token is missing session context")
    if token_type == "realtime":
        permissions = payload.get("permissions")
        if not isinstance(permissions, list) or not all(isinstance(item, str) for item in permissions):
            raise TokenError("Realtime token is missing permission context")
    return payload

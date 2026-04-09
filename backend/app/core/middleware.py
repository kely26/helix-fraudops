import time
from collections import defaultdict, deque
from collections.abc import Callable
from uuid import uuid4

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.middleware.trustedhost import TrustedHostMiddleware

from app.core.config import get_settings
from app.core.logging import clear_request_id, get_logger, request_id_context, set_request_id

logger = get_logger("app.middleware")
AUTH_RATE_LIMIT_BUCKETS: dict[tuple[str, str], deque[float]] = defaultdict(deque)


class RequestContextMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        request_id = request.headers.get("x-request-id", str(uuid4()))
        set_request_id(request_id)
        started_at = time.perf_counter()
        response = None
        try:
            response = await call_next(request)
        finally:
            duration_ms = int((time.perf_counter() - started_at) * 1000)
            logger.info(
                "Request completed",
                extra={
                    "method": request.method,
                    "path": request.url.path,
                    "status_code": getattr(response, "status_code", 500),
                    "duration_ms": duration_ms,
                    "client_ip": request.client.host if request.client else None,
                },
            )
            clear_request_id()
        response.headers["x-request-id"] = request_id
        response.headers["x-response-time-ms"] = str(duration_ms)
        response.headers["x-content-type-options"] = "nosniff"
        response.headers["x-frame-options"] = "DENY"
        response.headers["referrer-policy"] = "same-origin"
        response.headers["cache-control"] = "no-store"
        return response


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: Callable):
        response = await call_next(request)
        response.headers["permissions-policy"] = "geolocation=(), camera=(), microphone=()"
        response.headers["cross-origin-opener-policy"] = "same-origin"
        response.headers["cross-origin-resource-policy"] = "same-origin"
        return response


class AuthenticationContextMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: Callable):
        # Placeholder for future API key auth, mTLS identities, or SSO headers.
        request.state.principal = None
        return await call_next(request)


class RequestSizeLimitMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: Callable):
        settings = get_settings()
        content_length_header = request.headers.get("content-length")
        if content_length_header:
            try:
                content_length = int(content_length_header)
            except ValueError:
                return JSONResponse(
                    status_code=400,
                    content={"error": {"code": "invalid_request", "message": "Malformed content length"}},
                )
            if content_length > settings.max_request_body_bytes:
                return JSONResponse(
                    status_code=413,
                    content={"error": {"code": "request_too_large", "message": "Request body is too large"}},
                )
        return await call_next(request)


class AuthRateLimitMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: Callable):
        settings = get_settings()
        if request.method == "POST" and request.url.path in {
            f"{settings.api_v1_prefix}/auth/login",
            f"{settings.api_v1_prefix}/auth/refresh",
        }:
            client_ip = request.client.host if request.client else "unknown"
            bucket_key = (client_ip, request.url.path)
            current_time = time.monotonic()
            window_start = current_time - settings.auth_rate_limit_window_seconds
            attempts = AUTH_RATE_LIMIT_BUCKETS[bucket_key]

            while attempts and attempts[0] < window_start:
                attempts.popleft()

            if len(attempts) >= settings.auth_rate_limit_requests:
                return JSONResponse(
                    status_code=429,
                    content={
                        "error": {
                            "code": "rate_limit_exceeded",
                            "message": "Too many authentication attempts. Please try again shortly.",
                        }
                    },
                )

            attempts.append(current_time)

        return await call_next(request)


class ExceptionHandlingMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: Callable):
        try:
            return await call_next(request)
        except Exception:
            logger.exception("Unhandled application error")
            return JSONResponse(
                status_code=500,
                content={
                    "error": {
                        "code": "internal_server_error",
                        "message": "An unexpected error occurred.",
                        "request_id": request_id_context.get(),
                    }
                },
            )


def register_middleware(app: FastAPI) -> None:
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=get_settings().trusted_hosts)
    app.add_middleware(ExceptionHandlingMiddleware)
    app.add_middleware(AuthRateLimitMiddleware)
    app.add_middleware(RequestSizeLimitMiddleware)
    app.add_middleware(AuthenticationContextMiddleware)
    app.add_middleware(SecurityHeadersMiddleware)
    app.add_middleware(RequestContextMiddleware)

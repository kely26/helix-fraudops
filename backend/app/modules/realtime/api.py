from __future__ import annotations

from datetime import datetime, timezone
import asyncio
import json
from hashlib import sha256

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, status
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.core.config import get_settings
from app.core.security import TokenError, decode_token
from app.db.session import SessionLocal
from app.modules.realtime.schemas import LiveAlertStreamSnapshot
from app.modules.realtime.service import get_live_alert_stream_snapshot
from app.modules.users.models import Role, User, UserStatus
from app.modules.users.rbac import PermissionCode, get_user_permission_codes

router = APIRouter(prefix="/realtime", tags=["Realtime"])
WEBSOCKET_SUBPROTOCOL = "helix-live-alerts.v1"


def _snapshot_digest(snapshot: LiveAlertStreamSnapshot) -> str:
    payload = json.dumps(snapshot.model_dump(mode="json"), sort_keys=True)
    return sha256(payload.encode("utf-8")).hexdigest()


def _load_realtime_user(access_token: str) -> User | None:
    try:
        payload = decode_token(access_token, "realtime")
    except TokenError:
        return None

    with SessionLocal() as db:
        user = db.scalar(
            select(User)
            .options(selectinload(User.roles).selectinload(Role.permissions))
            .where(User.id == payload["sub"])
        )
        if not user or user.status != UserStatus.ACTIVE.value:
            return None
        if user.locked_until is not None:
            locked_until = user.locked_until
            if locked_until.tzinfo is None:
                locked_until = locked_until.replace(tzinfo=timezone.utc)
            if locked_until.astimezone(timezone.utc) > datetime.now(timezone.utc):
                return None
        if PermissionCode.ALERTS_READ.value not in get_user_permission_codes(user):
            return None
        return user


def _load_snapshot() -> LiveAlertStreamSnapshot:
    with SessionLocal() as db:
        return get_live_alert_stream_snapshot(db)


@router.websocket("/alerts/ws")
async def stream_alerts(websocket: WebSocket) -> None:
    requested_protocols = [
        value.strip()
        for value in (websocket.headers.get("sec-websocket-protocol") or "").split(",")
        if value.strip()
    ]
    token = (
        requested_protocols[1]
        if len(requested_protocols) >= 2 and requested_protocols[0] == WEBSOCKET_SUBPROTOCOL
        else None
    )
    if not token:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return

    user = await asyncio.to_thread(_load_realtime_user, token)
    if user is None:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return

    await websocket.accept(subprotocol=WEBSOCKET_SUBPROTOCOL)
    previous_digest: str | None = None
    settings = get_settings()

    try:
        while True:
            snapshot = await asyncio.to_thread(_load_snapshot)
            digest = _snapshot_digest(snapshot)
            if digest != previous_digest:
                await websocket.send_json(
                    {
                        "event": "alerts.snapshot",
                        "user_id": user.id,
                        "payload": snapshot.model_dump(mode="json"),
                    }
                )
                previous_digest = digest
            await asyncio.sleep(max(1, settings.realtime_alert_poll_seconds))
    except WebSocketDisconnect:
        return

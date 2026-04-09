from datetime import datetime

from fastapi import APIRouter, Depends

from app.core.dependencies import DatabaseSession, require_permissions, require_roles
from app.core.pagination import Page, PageParams
from app.modules.audit.schemas import AuditLogResponse
from app.modules.audit.service import list_audit_logs
from app.modules.users.models import UserRole
from app.modules.users.rbac import PermissionCode

router = APIRouter(prefix="/audit-logs", tags=["Audit Logs"])


@router.get("", response_model=Page[AuditLogResponse])
def get_audit_logs(
    db: DatabaseSession,
    params: PageParams = Depends(),
    _: object = Depends(require_roles(UserRole.ADMIN)),
    __: object = Depends(require_permissions(PermissionCode.AUDIT_LOGS_READ)),
    action: str | None = None,
    entity_type: str | None = None,
    entity_id: str | None = None,
    actor_user_id: str | None = None,
    outcome: str | None = None,
    correlation_id: str | None = None,
    is_sensitive: bool | None = None,
    occurred_from: datetime | None = None,
    occurred_to: datetime | None = None,
):
    return list_audit_logs(
        db,
        params=params,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        actor_user_id=actor_user_id,
        outcome=outcome,
        correlation_id=correlation_id,
        is_sensitive=is_sensitive,
        occurred_from=occurred_from,
        occurred_to=occurred_to,
    )

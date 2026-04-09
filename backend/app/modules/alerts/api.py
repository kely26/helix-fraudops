from fastapi import APIRouter, Depends, Request

from app.core.dependencies import CurrentUser, DatabaseSession, require_permissions, require_roles
from app.core.pagination import Page, PageParams
from app.modules.alerts.schemas import (
    AlertAssignRequest,
    AlertCloseRequest,
    AlertDetailResponse,
    AlertEscalateRequest,
    AlertResponse,
    AlertReviewRequest,
    AlertTimelineEventResponse,
    AlertUpdateRequest,
)
from app.modules.alerts.service import (
    assign_alert,
    close_alert,
    escalate_alert,
    get_alert_detail,
    list_alert_timeline,
    list_alerts,
    review_alert,
    update_alert,
)
from app.modules.users.models import UserRole
from app.modules.users.rbac import PermissionCode

router = APIRouter(prefix="/alerts", tags=["Alerts"])


@router.get("", response_model=Page[AlertResponse])
def get_alerts(
    db: DatabaseSession,
    params: PageParams = Depends(),
    _: object = Depends(
        require_roles(
            UserRole.ADMIN,
            UserRole.FRAUD_ANALYST,
            UserRole.INVESTIGATOR,
            UserRole.VIEWER,
        )
    ),
    __: object = Depends(require_permissions(PermissionCode.ALERTS_READ)),
    severity: str | None = None,
    status: str | None = None,
    assigned_to_user_id: str | None = None,
    customer_id: str | None = None,
    account_id: str | None = None,
    rule_code: str | None = None,
    min_score: float | None = None,
    max_score: float | None = None,
):
    return list_alerts(
        db,
        params=params,
        severity=severity,
        status=status,
        assigned_to_user_id=assigned_to_user_id,
        customer_id=customer_id,
        account_id=account_id,
        rule_code=rule_code,
        min_score=min_score,
        max_score=max_score,
    )


@router.get("/{alert_id}", response_model=AlertDetailResponse)
def get_alert(
    alert_id: str,
    db: DatabaseSession,
    _: object = Depends(
        require_roles(
            UserRole.ADMIN,
            UserRole.FRAUD_ANALYST,
            UserRole.INVESTIGATOR,
            UserRole.VIEWER,
        )
    ),
    __: object = Depends(require_permissions(PermissionCode.ALERTS_READ)),
):
    return get_alert_detail(db, alert_id=alert_id)


@router.get("/{alert_id}/timeline", response_model=list[AlertTimelineEventResponse])
def get_alert_history(
    alert_id: str,
    db: DatabaseSession,
    _: object = Depends(
        require_roles(
            UserRole.ADMIN,
            UserRole.FRAUD_ANALYST,
            UserRole.INVESTIGATOR,
            UserRole.VIEWER,
        )
    ),
    __: object = Depends(require_permissions(PermissionCode.ALERTS_READ)),
):
    return list_alert_timeline(db, alert_id=alert_id)


@router.post("/{alert_id}/assign", response_model=AlertResponse)
def assign_alert_route(
    alert_id: str,
    payload: AlertAssignRequest,
    request: Request,
    db: DatabaseSession,
    user: CurrentUser,
    _: object = Depends(require_roles(UserRole.ADMIN, UserRole.FRAUD_ANALYST, UserRole.INVESTIGATOR)),
    __: object = Depends(require_permissions(PermissionCode.ALERTS_WRITE)),
):
    return assign_alert(db, alert_id=alert_id, payload=payload, actor_user_id=user.id, request=request)


@router.post("/{alert_id}/review", response_model=AlertResponse)
def review_alert_route(
    alert_id: str,
    payload: AlertReviewRequest,
    request: Request,
    db: DatabaseSession,
    user: CurrentUser,
    _: object = Depends(require_roles(UserRole.ADMIN, UserRole.FRAUD_ANALYST, UserRole.INVESTIGATOR)),
    __: object = Depends(require_permissions(PermissionCode.ALERTS_WRITE)),
):
    return review_alert(db, alert_id=alert_id, payload=payload, actor_user_id=user.id, request=request)


@router.post("/{alert_id}/escalate", response_model=AlertResponse)
def escalate_alert_route(
    alert_id: str,
    payload: AlertEscalateRequest,
    request: Request,
    db: DatabaseSession,
    user: CurrentUser,
    _: object = Depends(require_roles(UserRole.ADMIN, UserRole.FRAUD_ANALYST, UserRole.INVESTIGATOR)),
    __: object = Depends(require_permissions(PermissionCode.ALERTS_WRITE)),
):
    return escalate_alert(db, alert_id=alert_id, payload=payload, actor_user_id=user.id, request=request)


@router.post("/{alert_id}/close", response_model=AlertResponse)
def close_alert_route(
    alert_id: str,
    payload: AlertCloseRequest,
    request: Request,
    db: DatabaseSession,
    user: CurrentUser,
    _: object = Depends(require_roles(UserRole.ADMIN, UserRole.FRAUD_ANALYST, UserRole.INVESTIGATOR)),
    __: object = Depends(require_permissions(PermissionCode.ALERTS_WRITE)),
):
    return close_alert(db, alert_id=alert_id, payload=payload, actor_user_id=user.id, request=request)


@router.patch("/{alert_id}", response_model=AlertResponse)
def patch_alert(
    alert_id: str,
    payload: AlertUpdateRequest,
    request: Request,
    db: DatabaseSession,
    user: CurrentUser,
    _: object = Depends(require_roles(UserRole.ADMIN, UserRole.FRAUD_ANALYST, UserRole.INVESTIGATOR)),
    __: object = Depends(require_permissions(PermissionCode.ALERTS_WRITE)),
):
    return update_alert(db, alert_id=alert_id, payload=payload, actor_user_id=user.id, request=request)

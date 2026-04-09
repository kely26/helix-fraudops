from fastapi import APIRouter, Depends, Request

from app.core.dependencies import CurrentUser, DatabaseSession, require_permissions, require_roles
from app.core.pagination import Page, PageParams
from app.modules.cases.schemas import (
    CaseAssignRequest,
    CaseCreateFromAlertRequest,
    CaseCreateRequest,
    CaseDetailResponse,
    CaseEventResponse,
    CaseNoteCreateRequest,
    CaseNoteResponse,
    CaseResponse,
    CaseStatusUpdateRequest,
    CaseSummaryResponse,
    CaseTransactionAttachRequest,
    CaseUpdateRequest,
)
from app.modules.cases.service import (
    add_case_note,
    assign_case,
    attach_related_transactions,
    create_case,
    create_case_from_alert,
    get_case_detail,
    get_case_summary,
    list_case_timeline,
    list_cases,
    update_case,
    update_case_status,
)
from app.modules.users.models import UserRole
from app.modules.users.rbac import PermissionCode

router = APIRouter(prefix="/cases", tags=["Cases"])


@router.get("", response_model=Page[CaseSummaryResponse])
def get_cases(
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
    __: object = Depends(require_permissions(PermissionCode.CASES_READ)),
    status: str | None = None,
    priority: str | None = None,
    assigned_to_user_id: str | None = None,
    q: str | None = None,
):
    return list_cases(
        db,
        params=params,
        status=status,
        priority=priority,
        assigned_to_user_id=assigned_to_user_id,
        q=q,
    )


@router.get("/{case_id}", response_model=CaseDetailResponse)
def get_case(
    case_id: str,
    db: DatabaseSession,
    _: object = Depends(
        require_roles(UserRole.ADMIN, UserRole.FRAUD_ANALYST, UserRole.INVESTIGATOR, UserRole.VIEWER)
    ),
    __: object = Depends(require_permissions(PermissionCode.CASES_READ)),
):
    return get_case_detail(db, case_id=case_id)


@router.get("/{case_id}/summary", response_model=CaseSummaryResponse)
def get_case_summary_route(
    case_id: str,
    db: DatabaseSession,
    _: object = Depends(
        require_roles(UserRole.ADMIN, UserRole.FRAUD_ANALYST, UserRole.INVESTIGATOR, UserRole.VIEWER)
    ),
    __: object = Depends(require_permissions(PermissionCode.CASES_READ)),
):
    return get_case_summary(db, case_id=case_id)


@router.get("/{case_id}/timeline", response_model=list[CaseEventResponse])
def get_case_timeline(
    case_id: str,
    db: DatabaseSession,
    _: object = Depends(
        require_roles(UserRole.ADMIN, UserRole.FRAUD_ANALYST, UserRole.INVESTIGATOR, UserRole.VIEWER)
    ),
    __: object = Depends(require_permissions(PermissionCode.CASES_READ)),
):
    return list_case_timeline(db, case_id=case_id)


@router.post("", response_model=CaseResponse, status_code=201)
def post_case(
    payload: CaseCreateRequest,
    request: Request,
    db: DatabaseSession,
    user: CurrentUser,
    _: object = Depends(require_roles(UserRole.ADMIN, UserRole.FRAUD_ANALYST, UserRole.INVESTIGATOR)),
    __: object = Depends(require_permissions(PermissionCode.CASES_WRITE)),
):
    return create_case(db, payload=payload, actor_user_id=user.id, request=request)


@router.post("/from-alerts/{alert_id}", response_model=CaseResponse, status_code=201)
def post_case_from_alert(
    alert_id: str,
    payload: CaseCreateFromAlertRequest,
    request: Request,
    db: DatabaseSession,
    user: CurrentUser,
    _: object = Depends(require_roles(UserRole.ADMIN, UserRole.FRAUD_ANALYST, UserRole.INVESTIGATOR)),
    __: object = Depends(require_permissions(PermissionCode.CASES_WRITE)),
):
    return create_case_from_alert(
        db,
        alert_id=alert_id,
        payload=payload,
        actor_user_id=user.id,
        request=request,
    )


@router.patch("/{case_id}", response_model=CaseResponse)
def patch_case(
    case_id: str,
    payload: CaseUpdateRequest,
    request: Request,
    db: DatabaseSession,
    user: CurrentUser,
    _: object = Depends(require_roles(UserRole.ADMIN, UserRole.FRAUD_ANALYST, UserRole.INVESTIGATOR)),
    __: object = Depends(require_permissions(PermissionCode.CASES_WRITE)),
):
    return update_case(db, case_id=case_id, payload=payload, actor_user_id=user.id, request=request)


@router.post("/{case_id}/assign", response_model=CaseResponse)
def assign_case_route(
    case_id: str,
    payload: CaseAssignRequest,
    request: Request,
    db: DatabaseSession,
    user: CurrentUser,
    _: object = Depends(require_roles(UserRole.ADMIN, UserRole.FRAUD_ANALYST, UserRole.INVESTIGATOR)),
    __: object = Depends(require_permissions(PermissionCode.CASES_WRITE)),
):
    return assign_case(db, case_id=case_id, payload=payload, actor_user_id=user.id, request=request)


@router.post("/{case_id}/status", response_model=CaseResponse)
def post_case_status(
    case_id: str,
    payload: CaseStatusUpdateRequest,
    request: Request,
    db: DatabaseSession,
    user: CurrentUser,
    _: object = Depends(require_roles(UserRole.ADMIN, UserRole.FRAUD_ANALYST, UserRole.INVESTIGATOR)),
    __: object = Depends(require_permissions(PermissionCode.CASES_WRITE)),
):
    return update_case_status(
        db,
        case_id=case_id,
        payload=payload,
        actor_user_id=user.id,
        request=request,
    )


@router.post("/{case_id}/notes", response_model=CaseNoteResponse, status_code=201)
def post_case_note(
    case_id: str,
    payload: CaseNoteCreateRequest,
    request: Request,
    db: DatabaseSession,
    user: CurrentUser,
    _: object = Depends(require_roles(UserRole.ADMIN, UserRole.FRAUD_ANALYST, UserRole.INVESTIGATOR)),
    __: object = Depends(require_permissions(PermissionCode.CASES_WRITE)),
):
    return add_case_note(db, case_id=case_id, payload=payload, actor_user_id=user.id, request=request)


@router.post("/{case_id}/transactions", response_model=CaseDetailResponse)
def post_case_transactions(
    case_id: str,
    payload: CaseTransactionAttachRequest,
    request: Request,
    db: DatabaseSession,
    user: CurrentUser,
    _: object = Depends(require_roles(UserRole.ADMIN, UserRole.FRAUD_ANALYST, UserRole.INVESTIGATOR)),
    __: object = Depends(require_permissions(PermissionCode.CASES_WRITE)),
):
    return attach_related_transactions(
        db,
        case_id=case_id,
        payload=payload,
        actor_user_id=user.id,
        request=request,
    )

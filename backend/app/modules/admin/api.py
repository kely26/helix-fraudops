from fastapi import APIRouter, Depends, Request

from app.core.dependencies import CurrentUser, DatabaseSession, require_permissions, require_roles
from app.modules.admin.schemas import (
    AdminUserResponse,
    FraudRuleAdminResponse,
    FraudRuleUpdateRequest,
    SystemSettingResponse,
    SystemSettingUpdateRequest,
)
from app.modules.admin.service import (
    list_fraud_rules,
    list_system_settings,
    list_users,
    update_fraud_rule,
    update_system_setting,
)
from app.modules.users.models import UserRole
from app.modules.users.rbac import PermissionCode

router = APIRouter(prefix="/admin", tags=["Admin"])


@router.get("/settings", response_model=list[SystemSettingResponse])
def get_system_settings(
    db: DatabaseSession,
    _: object = Depends(require_roles(UserRole.ADMIN)),
    __: object = Depends(require_permissions(PermissionCode.ADMIN_SETTINGS_READ)),
):
    return list_system_settings(db)


@router.put("/settings/{key}", response_model=SystemSettingResponse)
def put_system_setting(
    key: str,
    payload: SystemSettingUpdateRequest,
    request: Request,
    db: DatabaseSession,
    user: CurrentUser,
    _: object = Depends(require_roles(UserRole.ADMIN)),
    __: object = Depends(require_permissions(PermissionCode.ADMIN_SETTINGS_WRITE)),
):
    return update_system_setting(
        db,
        key=key,
        payload=payload,
        actor_user_id=user.id,
        request=request,
    )


@router.get("/users", response_model=list[AdminUserResponse])
def get_users(
    db: DatabaseSession,
    _: object = Depends(require_roles(UserRole.ADMIN)),
    __: object = Depends(require_permissions(PermissionCode.ADMIN_USERS_READ)),
):
    return list_users(db)


@router.get("/fraud-rules", response_model=list[FraudRuleAdminResponse])
def get_fraud_rules(
    db: DatabaseSession,
    _: object = Depends(require_roles(UserRole.ADMIN)),
    __: object = Depends(require_permissions(PermissionCode.ADMIN_SETTINGS_READ)),
):
    return list_fraud_rules(db)


@router.put("/fraud-rules/{rule_id}", response_model=FraudRuleAdminResponse)
def put_fraud_rule(
    rule_id: str,
    payload: FraudRuleUpdateRequest,
    request: Request,
    db: DatabaseSession,
    user: CurrentUser,
    _: object = Depends(require_roles(UserRole.ADMIN)),
    __: object = Depends(require_permissions(PermissionCode.ADMIN_SETTINGS_WRITE)),
):
    return update_fraud_rule(
        db,
        rule_id=rule_id,
        payload=payload,
        actor_user_id=user.id,
        request=request,
    )

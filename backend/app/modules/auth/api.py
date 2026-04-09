from fastapi import APIRouter, Depends, Request, Response

from app.core.dependencies import CurrentUser, DatabaseSession, require_permissions, require_roles
from app.modules.auth.schemas import (
    LoginRequest,
    LogoutRequest,
    ProtectedEndpointExampleResponse,
    RealtimeTokenResponse,
    RefreshRequest,
    TokenPairResponse,
    UserProfileResponse,
)
from app.modules.auth.service import (
    authenticate_user,
    build_realtime_token_response,
    build_user_profile_response,
    refresh_authentication,
    revoke_refresh_session,
)
from app.modules.users.models import UserRole
from app.modules.users.rbac import PermissionCode

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/login", response_model=TokenPairResponse)
def login(payload: LoginRequest, request: Request, db: DatabaseSession):
    return authenticate_user(db, email=payload.email, password=payload.password, request=request)


@router.post("/refresh", response_model=TokenPairResponse)
def refresh(payload: RefreshRequest, request: Request, db: DatabaseSession):
    return refresh_authentication(db, refresh_token=payload.refresh_token, request=request)


@router.post("/logout", status_code=204)
def logout(payload: LogoutRequest, request: Request, db: DatabaseSession):
    revoke_refresh_session(db, refresh_token=payload.refresh_token, request=request)
    return Response(status_code=204)


@router.get("/me", response_model=UserProfileResponse)
def get_current_profile(
    user: CurrentUser,
    _: object = Depends(require_permissions(PermissionCode.AUTH_PROFILE_READ)),
):
    return build_user_profile_response(user)


@router.get("/access-context", response_model=UserProfileResponse)
def get_access_context(
    user: CurrentUser,
    _: object = Depends(require_permissions(PermissionCode.AUTH_ACCESS_CONTEXT_READ)),
):
    return build_user_profile_response(user)


@router.post("/realtime-token", response_model=RealtimeTokenResponse)
def issue_realtime_token(
    user: CurrentUser,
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
    return build_realtime_token_response(user)


@router.get("/examples/role-guard", response_model=ProtectedEndpointExampleResponse)
def role_guard_example(
    user: CurrentUser,
    _: object = Depends(require_roles(UserRole.ADMIN, UserRole.FRAUD_ANALYST)),
):
    return ProtectedEndpointExampleResponse(
        access="granted",
        guard_type="role",
        principal_email=user.email,
        principal_role=user.role,
    )


@router.get("/examples/permission-guard", response_model=ProtectedEndpointExampleResponse)
def permission_guard_example(
    user: CurrentUser,
    _: object = Depends(require_permissions(PermissionCode.ALERTS_WRITE)),
):
    return ProtectedEndpointExampleResponse(
        access="granted",
        guard_type="permission",
        principal_email=user.email,
        principal_role=user.role,
    )

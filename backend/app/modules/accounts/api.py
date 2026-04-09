from fastapi import APIRouter, Depends

from app.core.dependencies import DatabaseSession, require_permissions, require_roles
from app.core.pagination import Page, PageParams
from app.modules.accounts.schemas import WalletAccountResponse
from app.modules.accounts.service import list_accounts
from app.modules.users.models import UserRole
from app.modules.users.rbac import PermissionCode

router = APIRouter(prefix="/accounts", tags=["Accounts"])


@router.get("", response_model=Page[WalletAccountResponse])
def get_accounts(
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
    __: object = Depends(require_permissions(PermissionCode.ACCOUNTS_READ)),
    provider: str | None = None,
    min_risk_score: float | None = None,
):
    return list_accounts(db, params=params, provider=provider, min_risk_score=min_risk_score)

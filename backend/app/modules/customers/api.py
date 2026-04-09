from fastapi import APIRouter, Depends

from app.core.dependencies import DatabaseSession, require_permissions, require_roles
from app.core.pagination import Page, PageParams
from app.modules.customers.schemas import CustomerResponse
from app.modules.customers.service import list_customers
from app.modules.users.models import UserRole
from app.modules.users.rbac import PermissionCode

router = APIRouter(prefix="/customers", tags=["Customers"])


@router.get("", response_model=Page[CustomerResponse])
def get_customers(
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
    __: object = Depends(require_permissions(PermissionCode.CUSTOMERS_READ)),
    search: str | None = None,
):
    return list_customers(db, params=params, search=search)

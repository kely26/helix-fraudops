from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.pagination import Page, PageParams, build_page
from app.modules.accounts.models import WalletAccount
from app.modules.accounts.schemas import WalletAccountResponse


def list_accounts(
    db: Session,
    *,
    params: PageParams,
    provider: str | None = None,
    min_risk_score: float | None = None,
) -> Page[WalletAccountResponse]:
    filters = []
    if provider:
        filters.append(WalletAccount.provider == provider)
    if min_risk_score is not None:
        filters.append(WalletAccount.risk_score >= min_risk_score)

    query = select(WalletAccount).where(*filters).order_by(WalletAccount.risk_score.desc())
    records = db.scalars(query.offset(params.offset).limit(params.page_size)).all()
    total_items = db.scalar(select(func.count()).select_from(WalletAccount).where(*filters)) or 0
    return build_page(
        items=[WalletAccountResponse.model_validate(record) for record in records],
        total_items=total_items,
        params=params,
    )


from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.pagination import Page, PageParams, build_page
from app.modules.customers.models import Customer
from app.modules.customers.schemas import CustomerResponse


def list_customers(db: Session, *, params: PageParams, search: str | None = None) -> Page[CustomerResponse]:
    filters = []
    if search:
        filters.append(Customer.full_name.ilike(f"%{search}%"))

    query = select(Customer).where(*filters).order_by(Customer.created_at.desc())
    records = db.scalars(query.offset(params.offset).limit(params.page_size)).all()
    total_items = db.scalar(select(func.count()).select_from(Customer).where(*filters)) or 0
    return build_page(
        items=[CustomerResponse.model_validate(record) for record in records],
        total_items=total_items,
        params=params,
    )


from math import ceil
from typing import Generic, TypeVar

from pydantic import BaseModel, Field

T = TypeVar("T")


class PageParams(BaseModel):
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=25, ge=1, le=100)
    sort_by: str = "created_at"
    sort_order: str = Field(default="desc", pattern="^(asc|desc)$")

    @property
    def offset(self) -> int:
        return (self.page - 1) * self.page_size


class Page(BaseModel, Generic[T]):
    items: list[T]
    page: int
    page_size: int
    total_items: int
    total_pages: int


def build_page(*, items: list[T], total_items: int, params: PageParams) -> Page[T]:
    return Page(
        items=items,
        page=params.page,
        page_size=params.page_size,
        total_items=total_items,
        total_pages=max(1, ceil(total_items / params.page_size)) if total_items else 1,
    )


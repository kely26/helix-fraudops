from fastapi import APIRouter

from app.api.v1.router import v1_router
from app.core.config import get_settings

api_router = APIRouter()
api_router.include_router(v1_router, prefix=get_settings().api_v1_prefix)

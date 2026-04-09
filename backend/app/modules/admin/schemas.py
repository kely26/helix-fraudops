from decimal import Decimal
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class SystemSettingResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    key: str
    value: dict[str, Any]
    description: str | None
    updated_by_user_id: str | None


class SystemSettingUpdateRequest(BaseModel):
    value: dict[str, Any]
    description: str | None = None


class AdminUserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    email: str
    full_name: str
    role: str
    status: str


class FraudRuleAdminResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    code: str
    name: str
    description: str
    category: str
    status: str
    default_severity: str
    threshold_value: Decimal | None
    weight: Decimal
    version: int
    config_payload: dict[str, Any]


class FraudRuleUpdateRequest(BaseModel):
    name: str | None = Field(default=None, min_length=3, max_length=128)
    description: str | None = Field(default=None, min_length=8, max_length=2000)
    category: str | None = Field(default=None, min_length=3, max_length=64)
    status: str | None = Field(default=None, min_length=3, max_length=32)
    default_severity: str | None = Field(default=None, min_length=3, max_length=16)
    threshold_value: Decimal | None = None
    weight: Decimal | None = None
    config_payload: dict[str, Any] | None = None

from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=12, max_length=128)


class RefreshRequest(BaseModel):
    refresh_token: str


class LogoutRequest(BaseModel):
    refresh_token: str


class UserProfileResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    user_id: str
    email: EmailStr
    full_name: str
    role: str
    roles: list[str]
    permissions: list[str]
    status: str
    last_login_at: datetime | None


class TokenPairResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    access_token_expires_in_minutes: int
    refresh_token_expires_in_minutes: int
    role: str
    roles: list[str]
    permissions: list[str]
    full_name: str


class RealtimeTokenResponse(BaseModel):
    access_token: str
    token_type: str = "realtime"
    expires_in_minutes: int


class ProtectedEndpointExampleResponse(BaseModel):
    access: str
    guard_type: str
    principal_email: EmailStr
    principal_role: str

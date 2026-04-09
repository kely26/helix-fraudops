from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from app.modules.alerts.schemas import AlertResponse


class CaseNoteCreateRequest(BaseModel):
    note_text: str = Field(min_length=3, max_length=4000)
    is_internal: bool = True


class CaseNoteResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    case_id: str
    author_user_id: str
    note_text: str
    is_internal: bool
    created_at: datetime


class CaseTransactionAttachRequest(BaseModel):
    transaction_ids: list[str] = Field(min_length=1, max_length=100)
    note: str | None = Field(default=None, max_length=1000)


class CaseTransactionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    transaction_id: str
    linked_by_user_id: str | None
    note: str | None
    created_at: datetime
    external_transaction_id: str
    transaction_type: str
    status: str
    currency: str
    amount: float
    occurred_at: datetime
    risk_score: float
    risk_level: str


class CaseEventResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    action: str
    actor_user_id: str | None
    previous_status: str | None
    new_status: str | None
    note: str | None
    event_metadata: dict[str, Any]
    occurred_at: datetime


class CaseCreateRequest(BaseModel):
    title: str = Field(min_length=3, max_length=255)
    summary: str = Field(min_length=10, max_length=4000)
    priority: Literal["low", "medium", "high", "critical"] = "medium"
    assigned_to_user_id: str | None = None
    alert_ids: list[str] = Field(default_factory=list, max_length=50)
    related_transaction_ids: list[str] = Field(default_factory=list, max_length=100)


class CaseCreateFromAlertRequest(BaseModel):
    title: str | None = Field(default=None, min_length=3, max_length=255)
    summary: str | None = Field(default=None, min_length=10, max_length=4000)
    priority: Literal["low", "medium", "high", "critical"] | None = None
    assigned_to_user_id: str | None = None
    related_transaction_ids: list[str] = Field(default_factory=list, max_length=100)


class CaseAssignRequest(BaseModel):
    assigned_to_user_id: str
    note: str | None = Field(default=None, max_length=1000)


class CaseStatusUpdateRequest(BaseModel):
    status: Literal["new", "active", "pending_external_info", "confirmed_fraud", "closed"]
    note: str | None = Field(default=None, max_length=1000)
    resolution_notes: str | None = Field(default=None, max_length=4000)


class CaseUpdateRequest(BaseModel):
    title: str | None = Field(default=None, min_length=3, max_length=255)
    summary: str | None = Field(default=None, min_length=10, max_length=4000)
    priority: Literal["low", "medium", "high", "critical"] | None = None
    resolution_notes: str | None = Field(default=None, max_length=4000)


class CaseResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    case_number: str
    title: str
    summary: str
    status: str
    priority: str
    assigned_to_user_id: str | None
    opened_by_user_id: str
    resolution_notes: str | None
    closed_at: datetime | None
    created_at: datetime
    updated_at: datetime


class CaseSummaryResponse(CaseResponse):
    alert_count: int
    related_transaction_count: int
    note_count: int
    latest_note_preview: str | None
    latest_event_at: datetime | None


class CaseDetailResponse(CaseResponse):
    alerts: list[AlertResponse]
    notes: list[CaseNoteResponse]
    related_transactions: list[CaseTransactionResponse]
    timeline: list[CaseEventResponse]

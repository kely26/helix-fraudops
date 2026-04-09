from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class AlertTimelineEventResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    action: str
    actor_user_id: str | None
    previous_status: str | None
    new_status: str | None
    note: str | None
    event_metadata: dict[str, Any]
    occurred_at: datetime


class AlertResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    transaction_id: str
    customer_id: str
    account_id: str
    assigned_to_user_id: str | None
    case_id: str | None
    fraud_rule_id: str | None
    risk_score_id: str | None
    rule_code: str
    title: str
    description: str
    severity: str
    status: str
    score: float
    rule_hits: dict[str, Any]
    detected_at: datetime
    resolved_at: datetime | None
    resolution_reason: str | None
    created_at: datetime
    updated_at: datetime


class AlertDetailResponse(AlertResponse):
    timeline: list[AlertTimelineEventResponse]


class AlertAssignRequest(BaseModel):
    assigned_to_user_id: str
    note: str | None = Field(default=None, max_length=1000)


class AlertEscalateRequest(BaseModel):
    reason: str = Field(min_length=3, max_length=1000)
    assigned_to_user_id: str | None = None


class AlertCloseRequest(BaseModel):
    resolution_status: Literal["false_positive", "confirmed_fraud", "resolved"]
    resolution_reason: str = Field(min_length=3, max_length=1000)


class AlertReviewRequest(BaseModel):
    note: str | None = Field(default=None, max_length=1000)


class AlertUpdateRequest(BaseModel):
    status: Literal[
        "open",
        "under_review",
        "escalated",
        "false_positive",
        "confirmed_fraud",
        "resolved",
    ] | None = None
    assigned_to_user_id: str | None = None
    case_id: str | None = None
    resolution_reason: str | None = Field(default=None, max_length=1000)
    note: str | None = Field(default=None, max_length=1000)

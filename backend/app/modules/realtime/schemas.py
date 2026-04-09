from datetime import datetime

from pydantic import BaseModel


class LiveAlertStreamAlert(BaseModel):
    id: str
    title: str
    severity: str
    status: str
    score: float
    rule_code: str
    detected_at: datetime
    account_id: str
    customer_id: str
    transaction_id: str
    assigned_to_user_id: str | None = None


class LiveAlertStreamSummary(BaseModel):
    total_open: int
    escalated_count: int
    critical_open_count: int
    unassigned_count: int


class LiveAlertStreamSnapshot(BaseModel):
    generated_at: datetime
    summary: LiveAlertStreamSummary
    recent_alerts: list[LiveAlertStreamAlert]

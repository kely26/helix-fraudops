from __future__ import annotations

from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.worker.schemas import JobEnqueueResponse


class MetricCard(BaseModel):
    label: str
    value: float
    delta: float | None = None


class DashboardOverviewResponse(BaseModel):
    metrics: list[MetricCard]
    alert_severity_breakdown: dict[str, int]
    top_countries: dict[str, int]


class DashboardFilterParams(BaseModel):
    date_from: datetime | None = None
    date_to: datetime | None = None
    provider: str | None = None
    channel: str | None = None
    top_n: int = Field(default=5, ge=1, le=20)

    @model_validator(mode="after")
    def validate_date_range(self) -> "DashboardFilterParams":
        if self.date_from and self.date_to and self.date_from > self.date_to:
            raise ValueError("date_from must be earlier than or equal to date_to")
        return self


class AppliedDashboardFilters(BaseModel):
    date_from: datetime
    date_to: datetime
    provider: str | None = None
    channel: str | None = None
    top_n: int


class DashboardSummaryMetrics(BaseModel):
    total_transactions_ingested: int


class BreakdownEntry(BaseModel):
    key: str
    count: int


class FraudTrendPoint(BaseModel):
    date: date
    alert_count: int
    critical_alert_count: int
    suspicious_transaction_count: int
    suspicious_volume: float


class TopRiskyWalletEntry(BaseModel):
    wallet_account_id: str
    provider: str
    msisdn: str
    account_number_masked: str
    current_risk_score: float
    average_transaction_risk_score: float
    max_transaction_risk_score: float
    suspicious_transaction_count: int
    total_transactions: int


class TopRiskyDeviceEntry(BaseModel):
    device_id: str
    trust_level: str | None = None
    trust_score: float | None = None
    average_transaction_risk_score: float
    max_transaction_risk_score: float
    suspicious_transaction_count: int
    total_transactions: int
    recent_country_hint: str | None = None


class AnalystResponseTimeMetric(BaseModel):
    average_minutes: float | None = None
    measured_alerts: int


class FraudLossPreventedEstimate(BaseModel):
    estimated_amount: float
    currency: str
    methodology: str
    is_placeholder: bool


class DailyTransactionHeatmapCell(BaseModel):
    date: date
    hour: int
    transaction_count: int


class CaseResolutionStatistics(BaseModel):
    total_cases: int
    open_cases: int
    closed_cases: int
    confirmed_fraud_cases: int
    pending_external_info_cases: int
    average_resolution_hours: float | None = None
    resolution_rate: float


class DashboardAnalyticsResponse(BaseModel):
    generated_at: datetime
    filters: AppliedDashboardFilters
    summary: DashboardSummaryMetrics
    alerts_by_severity: list[BreakdownEntry]
    alerts_by_status: list[BreakdownEntry]
    fraud_trend: list[FraudTrendPoint]
    top_risky_wallets: list[TopRiskyWalletEntry]
    top_risky_devices: list[TopRiskyDeviceEntry]
    average_analyst_response_time: AnalystResponseTimeMetric
    fraud_loss_prevented_estimate: FraudLossPreventedEstimate
    daily_transaction_heatmap: list[DailyTransactionHeatmapCell]
    case_resolution_statistics: CaseResolutionStatistics


class FraudTrendResponse(BaseModel):
    generated_at: datetime
    filters: AppliedDashboardFilters
    points: list[FraudTrendPoint]


class DailyTransactionHeatmapResponse(BaseModel):
    generated_at: datetime
    filters: AppliedDashboardFilters
    cells: list[DailyTransactionHeatmapCell]


class DailyReportGenerationRequest(BaseModel):
    generated_for_date: date | None = None
    provider: str | None = None
    channel: str | None = None


class GeneratedReportResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    report_type: str
    status: str
    requested_by_user_id: str | None
    generated_for_date: date | None
    provider: str | None
    channel: str | None
    filters: dict[str, object]
    artifact_payload: dict[str, object] | None
    error_message: str | None
    started_at: datetime | None
    completed_at: datetime | None
    created_at: datetime
    updated_at: datetime


class ReportGenerationAcceptedResponse(BaseModel):
    job: JobEnqueueResponse
    report: GeneratedReportResponse

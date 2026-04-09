from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.modules.fraud.result_models import FraudAssessment, RuleHit, ScoreContribution
from app.modules.transactions.models import TransactionStatus, TransactionType


class FraudRingFilters(BaseModel):
    date_from: datetime | None = None
    date_to: datetime | None = None
    min_risk_score: float = Field(default=60.0, ge=0, le=100)
    limit: int = Field(default=30, ge=5, le=80)

    @field_validator("date_from", "date_to", mode="before")
    @classmethod
    def normalize_dates(cls, value: datetime | None) -> datetime | None:
        if value is None:
            return value
        if value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)
        return value.astimezone(timezone.utc)


class FraudGraphSummary(BaseModel):
    suspicious_transaction_count: int
    alert_count: int
    connected_component_count: int
    total_exposure: float


class FraudGraphNode(BaseModel):
    id: str
    entity_type: str
    label: str
    secondary_label: str | None = None
    risk_score: float | None = None
    severity: str | None = None
    cluster_id: str
    emphasis: str = "normal"
    metadata: dict[str, Any] = Field(default_factory=dict)


class FraudGraphEdge(BaseModel):
    id: str
    source: str
    target: str
    relation: str
    cluster_id: str
    weight: float = 1.0
    risk_score: float | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class FraudGraphCluster(BaseModel):
    cluster_id: str
    label: str
    risk_level: str
    suspicious_transaction_count: int
    alert_count: int
    node_count: int
    edge_count: int
    total_exposure: float
    top_rule_codes: list[str] = Field(default_factory=list)
    wallet_labels: list[str] = Field(default_factory=list)


class FraudRingAnalysisResponse(BaseModel):
    generated_at: datetime
    filters: FraudRingFilters
    summary: FraudGraphSummary
    nodes: list[FraudGraphNode]
    edges: list[FraudGraphEdge]
    clusters: list[FraudGraphCluster]


class FraudSimulationGeolocationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    country_code: str | None = Field(default=None, min_length=2, max_length=3)
    city: str | None = Field(default=None, max_length=128)
    latitude: Decimal | None = None
    longitude: Decimal | None = None

    @field_validator("country_code")
    @classmethod
    def normalize_country_code(cls, value: str | None) -> str | None:
        if value is None:
            return value
        return value.upper().strip()


class FraudSimulationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source_account_id: str
    destination_account_id: str
    amount: Decimal = Field(gt=0)
    currency: str = "UGX"
    channel: str = Field(default="mobile_app", min_length=2, max_length=32)
    transaction_type: str = TransactionType.P2P_TRANSFER.value
    status: str = TransactionStatus.COMPLETED.value
    device_id: str | None = None
    telecom_provider: str | None = Field(default=None, min_length=2, max_length=64)
    ip_address: str | None = None
    geolocation: FraudSimulationGeolocationRequest | None = None
    sim_swap_flag: bool = False
    occurred_at: datetime

    @field_validator("occurred_at")
    @classmethod
    def normalize_occurred_at(cls, value: datetime) -> datetime:
        if value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)
        return value.astimezone(timezone.utc)

    @field_validator("currency")
    @classmethod
    def normalize_currency(cls, value: str) -> str:
        return value.upper().strip()

    @field_validator("channel")
    @classmethod
    def normalize_channel(cls, value: str) -> str:
        return value.lower().strip()

    @field_validator("transaction_type")
    @classmethod
    def validate_transaction_type(cls, value: str) -> str:
        normalized = value.lower().strip()
        allowed = {item.value for item in TransactionType}
        if normalized not in allowed:
            raise ValueError(f"Unsupported transaction type '{value}'.")
        return normalized

    @field_validator("status")
    @classmethod
    def validate_status(cls, value: str) -> str:
        normalized = value.lower().strip()
        allowed = {item.value for item in TransactionStatus}
        if normalized not in allowed:
            raise ValueError(f"Unsupported transaction status '{value}'.")
        return normalized


class SimulationDeviceRiskProfile(BaseModel):
    device_id: str | None = None
    is_known_device: bool
    matches_last_seen_device: bool
    trust_level: str | None = None
    trust_score: float | None = None
    first_seen_at: datetime | None = None
    last_seen_at: datetime | None = None
    explanation: str


class FraudSimulationResponse(BaseModel):
    scenario_reference: str
    scenario_summary: str
    assessment: FraudAssessment
    device_risk_profile: SimulationDeviceRiskProfile


class RiskScoreHistoryPointResponse(BaseModel):
    risk_score_id: str
    evaluated_at: datetime
    total_score: float
    anomaly_score: float
    confidence_score: float
    severity_band: str


class TransactionRiskExplanationResponse(BaseModel):
    transaction_id: str
    external_transaction_id: str
    latest_risk_score_id: str
    total_score: float
    rules_score: float
    anomaly_score: float
    ml_score: float
    confidence_score: float
    risk_level: str
    severity_band: str
    scoring_strategy: str
    model_version: str | None
    rules_version: str | None
    evaluated_at: datetime
    primary_rule_code: str | None
    triggered_rules: list[RuleHit]
    score_breakdown: list[ScoreContribution]
    historical_scores: list[RiskScoreHistoryPointResponse]


__all__ = [
    "FraudAssessment",
    "FraudGraphCluster",
    "FraudGraphEdge",
    "FraudGraphNode",
    "FraudGraphSummary",
    "FraudRingAnalysisResponse",
    "FraudRingFilters",
    "FraudSimulationRequest",
    "FraudSimulationResponse",
    "RiskScoreHistoryPointResponse",
    "RuleHit",
    "ScoreContribution",
    "SimulationDeviceRiskProfile",
    "TransactionRiskExplanationResponse",
]

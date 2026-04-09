from datetime import datetime
from typing import Any

from pydantic import BaseModel


class RuleHit(BaseModel):
    code: str
    title: str
    category: str
    score: float
    confidence: float
    severity: str
    description: str
    explanation: str
    evidence: dict[str, Any]
    fraud_rule_id: str | None = None


class ScoreContribution(BaseModel):
    signal_type: str
    signal_code: str
    signal_name: str
    raw_score: float
    normalized_score: float
    weight: float
    weighted_score: float
    confidence: float
    severity: str
    explanation: str
    evidence: dict[str, Any]


class FraudAssessment(BaseModel):
    transaction_id: str
    evaluated_at: datetime
    total_score: float
    rules_score: float
    anomaly_score: float
    ml_score: float
    confidence_score: float
    risk_level: str
    severity_band: str
    alert_recommended: bool
    scoring_strategy: str
    weight_configuration: dict[str, float]
    alert_id: str | None = None
    risk_score_id: str | None = None
    primary_rule_code: str | None = None
    primary_rule_id: str | None = None
    triggered_rules: list[RuleHit]
    score_breakdown: list[ScoreContribution]

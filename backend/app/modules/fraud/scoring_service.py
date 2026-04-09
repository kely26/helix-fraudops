from __future__ import annotations

from dataclasses import dataclass, field

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.admin.models import SystemSetting
from app.modules.fraud.interfaces import FraudRuleContext, clamp_score, to_float
from app.modules.fraud.models import FraudRuleSeverity
from app.modules.fraud.result_models import FraudAssessment, RuleHit, ScoreContribution

SCORING_STRATEGY_VERSION = "weighted-hybrid-risk-v1"
HEURISTIC_ANOMALY_MODEL_VERSION = "heuristic-anomaly-v2"
SCORING_CONFIGURATION_KEY = "fraud.scoring"


def _coalesce_float(value: object, default: float) -> float:
    if value is None:
        return default
    return to_float(value)


@dataclass(slots=True)
class RiskScoreThresholds:
    medium_min: float = 40.0
    high_min: float = 70.0
    critical_min: float = 90.0
    alert_threshold: float = 70.0

    def merge(self, payload: dict[str, object]) -> "RiskScoreThresholds":
        return RiskScoreThresholds(
            medium_min=_coalesce_float(payload.get("medium_min"), self.medium_min),
            high_min=_coalesce_float(payload.get("high_min"), self.high_min),
            critical_min=_coalesce_float(payload.get("critical_min"), self.critical_min),
            alert_threshold=_coalesce_float(payload.get("alert_threshold"), self.alert_threshold),
        )

    def as_dict(self) -> dict[str, float]:
        return {
            "medium_min": self.medium_min,
            "high_min": self.high_min,
            "critical_min": self.critical_min,
            "alert_threshold": self.alert_threshold,
        }


@dataclass(slots=True)
class RiskScoreWeights:
    rules_weight: float = 0.7
    anomaly_weight: float = 0.3
    ml_weight: float = 0.0

    def merge(self, payload: dict[str, object]) -> "RiskScoreWeights":
        merged = RiskScoreWeights(
            rules_weight=max(0.0, _coalesce_float(payload.get("rules_weight"), self.rules_weight)),
            anomaly_weight=max(
                0.0,
                _coalesce_float(payload.get("anomaly_weight"), self.anomaly_weight),
            ),
            ml_weight=max(0.0, _coalesce_float(payload.get("ml_weight"), self.ml_weight)),
        )
        return merged.normalized()

    def normalized(self) -> "RiskScoreWeights":
        total = self.rules_weight + self.anomaly_weight + self.ml_weight
        if total <= 0:
            return RiskScoreWeights()
        return RiskScoreWeights(
            rules_weight=round(self.rules_weight / total, 4),
            anomaly_weight=round(self.anomaly_weight / total, 4),
            ml_weight=round(self.ml_weight / total, 4),
        )

    def as_dict(self) -> dict[str, float]:
        return {
            "rules_weight": self.rules_weight,
            "anomaly_weight": self.anomaly_weight,
            "ml_weight": self.ml_weight,
        }


@dataclass(slots=True)
class RiskScoringConfiguration:
    weights: RiskScoreWeights = field(default_factory=RiskScoreWeights)
    thresholds: RiskScoreThresholds = field(default_factory=RiskScoreThresholds)
    anomaly_raw_cap: float = 25.0
    anomaly_confidence: float = 55.0
    ml_default_score: float = 0.0

    def merge(self, payload: dict[str, object]) -> "RiskScoringConfiguration":
        weights_payload = payload.get("weights")
        thresholds_payload = payload.get("thresholds")
        return RiskScoringConfiguration(
            weights=self.weights.merge(weights_payload if isinstance(weights_payload, dict) else {}),
            thresholds=self.thresholds.merge(
                thresholds_payload if isinstance(thresholds_payload, dict) else {}
            ),
            anomaly_raw_cap=_coalesce_float(payload.get("anomaly_raw_cap"), self.anomaly_raw_cap),
            anomaly_confidence=_coalesce_float(
                payload.get("anomaly_confidence"),
                self.anomaly_confidence,
            ),
            ml_default_score=_coalesce_float(payload.get("ml_default_score"), self.ml_default_score),
        )


class RiskScoringService:
    def __init__(self, db: Session | None) -> None:
        self.db = db

    def load_configuration(self) -> RiskScoringConfiguration:
        configuration = RiskScoringConfiguration()
        if self.db is None:
            return configuration

        setting = self.db.scalar(
            select(SystemSetting).where(SystemSetting.key == SCORING_CONFIGURATION_KEY)
        )
        if setting is None or not isinstance(setting.value, dict):
            return configuration
        return configuration.merge(setting.value)

    def calculate_anomaly_score(
        self,
        context: FraudRuleContext,
        *,
        configuration: RiskScoringConfiguration | None = None,
    ) -> float:
        config = configuration or self.load_configuration()
        recent_velocity_count = context.recent_velocity_count(15)
        recent_velocity_total = context.recent_velocity_total(15)
        amount = to_float(context.transaction.amount)
        device_delta = (
            4.0
            if context.transaction.device_id
            and context.source_account.last_device_id
            and context.transaction.device_id != context.source_account.last_device_id
            else 0.0
        )
        sim_swap_delta = 6.0 if context.transaction.sim_swap_flag else 0.0
        raw_anomaly_score = clamp_score(
            (amount / 1_000_000.0) * 5.0
            + max(0.0, recent_velocity_count - 1)
            + min(10.0, recent_velocity_total / 1_000_000.0)
            + device_delta
            + sim_swap_delta,
            maximum=config.anomaly_raw_cap,
        )
        return self._normalize_score(raw_anomaly_score, config.anomaly_raw_cap)

    def score_transaction(
        self,
        *,
        context: FraudRuleContext,
        triggered_rules: list[RuleHit],
        evaluated_at,
    ) -> FraudAssessment:
        configuration = self.load_configuration()
        rules_score = clamp_score(sum(rule.score for rule in triggered_rules))
        anomaly_score = self.calculate_anomaly_score(context, configuration=configuration)
        ml_score = clamp_score(configuration.ml_default_score)

        weights = configuration.weights
        rules_component = rules_score * weights.rules_weight
        anomaly_component = anomaly_score * weights.anomaly_weight
        ml_component = ml_score * weights.ml_weight
        total_score = clamp_score(rules_component + anomaly_component + ml_component)

        score_breakdown = self._build_breakdown(
            triggered_rules=triggered_rules,
            rules_score=rules_score,
            anomaly_score=anomaly_score,
            anomaly_component=anomaly_component,
            ml_score=ml_score,
            ml_component=ml_component,
            weights=weights,
            configuration=configuration,
        )
        confidence_score = self._calculate_confidence_score(score_breakdown, weights)
        risk_level = self._risk_label(total_score, configuration.thresholds)
        severity_band = self._severity_band(total_score, configuration.thresholds)
        primary_rule = triggered_rules[0] if triggered_rules else None

        return FraudAssessment(
            transaction_id=context.transaction.id,
            evaluated_at=evaluated_at,
            total_score=total_score,
            rules_score=rules_score,
            anomaly_score=anomaly_score,
            ml_score=ml_score,
            confidence_score=confidence_score,
            risk_level=risk_level,
            severity_band=severity_band,
            alert_recommended=total_score >= configuration.thresholds.alert_threshold,
            scoring_strategy=SCORING_STRATEGY_VERSION,
            weight_configuration=weights.as_dict(),
            primary_rule_code=primary_rule.code if primary_rule else None,
            primary_rule_id=primary_rule.fraud_rule_id if primary_rule else None,
            triggered_rules=triggered_rules,
            score_breakdown=score_breakdown,
        )

    def _build_breakdown(
        self,
        *,
        triggered_rules: list[RuleHit],
        rules_score: float,
        anomaly_score: float,
        anomaly_component: float,
        ml_score: float,
        ml_component: float,
        weights: RiskScoreWeights,
        configuration: RiskScoringConfiguration,
    ) -> list[ScoreContribution]:
        contributions: list[ScoreContribution] = []
        raw_rules_total = sum(rule.score for rule in triggered_rules)
        normalized_rules_factor = (rules_score / raw_rules_total) if raw_rules_total > 0 else 0.0

        for rule in triggered_rules:
            normalized_signal_score = clamp_score(rule.score * normalized_rules_factor)
            weighted_signal_score = clamp_score(normalized_signal_score * weights.rules_weight)
            contributions.append(
                ScoreContribution(
                    signal_type="rule",
                    signal_code=rule.code,
                    signal_name=rule.title,
                    raw_score=rule.score,
                    normalized_score=normalized_signal_score,
                    weight=weights.rules_weight,
                    weighted_score=weighted_signal_score,
                    confidence=rule.confidence,
                    severity=rule.severity,
                    explanation=rule.explanation,
                    evidence=rule.evidence,
                )
            )

        contributions.append(
            ScoreContribution(
                signal_type="anomaly",
                signal_code="behavioral_anomaly",
                signal_name="Behavioral anomaly signal",
                raw_score=anomaly_score,
                normalized_score=anomaly_score,
                weight=weights.anomaly_weight,
                weighted_score=clamp_score(anomaly_component),
                confidence=configuration.anomaly_confidence,
                severity=self._severity_band(anomaly_score, configuration.thresholds),
                explanation=(
                    "Deterministic anomaly heuristics evaluated velocity, transaction value, "
                    "device change, and SIM swap indicators."
                ),
                evidence={"normalized_anomaly_score": anomaly_score},
            )
        )
        contributions.append(
            ScoreContribution(
                signal_type="ml_placeholder",
                signal_code="future_ml_blend",
                signal_name="Future ML blend placeholder",
                raw_score=ml_score,
                normalized_score=ml_score,
                weight=weights.ml_weight,
                weighted_score=clamp_score(ml_component),
                confidence=0.0,
                severity=FraudRuleSeverity.LOW.value,
                explanation=(
                    "The ML blend slot is reserved for a future model score. It remains deterministic "
                    "and contributes zero until an approved model is introduced."
                ),
                evidence={"model_version": None, "enabled": weights.ml_weight > 0},
            )
        )
        return contributions

    def _calculate_confidence_score(
        self,
        contributions: list[ScoreContribution],
        weights: RiskScoreWeights,
    ) -> float:
        weighted_total = sum(contribution.weighted_score for contribution in contributions)
        if weighted_total <= 0:
            return 0.0

        confidence_total = sum(
            contribution.weighted_score * contribution.confidence
            for contribution in contributions
        )
        diversity_bonus = min(
            8.0,
            sum(1 for contribution in contributions if contribution.signal_type == "rule") * 1.5,
        )
        ml_penalty = 2.0 if weights.ml_weight > 0 else 0.0
        return clamp_score((confidence_total / weighted_total) + diversity_bonus - ml_penalty)

    def _risk_label(self, score: float, thresholds: RiskScoreThresholds) -> str:
        if score >= thresholds.critical_min:
            return "critical"
        if score >= thresholds.high_min:
            return "high"
        if score >= thresholds.medium_min:
            return "medium"
        return "low"

    def _severity_band(self, score: float, thresholds: RiskScoreThresholds) -> str:
        if score >= thresholds.critical_min:
            return FraudRuleSeverity.CRITICAL.value
        if score >= thresholds.high_min:
            return FraudRuleSeverity.HIGH.value
        if score >= thresholds.medium_min:
            return FraudRuleSeverity.MEDIUM.value
        return FraudRuleSeverity.LOW.value

    def _normalize_score(self, raw_value: float, cap: float) -> float:
        if cap <= 0:
            return 0.0
        return clamp_score((raw_value / cap) * 100.0)

from app.modules.fraud.interfaces import BaseFraudRule, FraudRuleContext, RuleConfig, to_float
from app.modules.fraud.models import FraudRuleCategory, FraudRuleSeverity


class CustomThresholdDatabaseRule(BaseFraudRule):
    code = "custom_threshold_database_rule"
    name = "Custom threshold database rule"
    description = "A database-configured threshold rule was triggered."
    category = FraudRuleCategory.BEHAVIORAL
    default_severity = FraudRuleSeverity.MEDIUM
    default_weight = 1.0
    default_confidence = 75.0

    def evaluate(self, context: FraudRuleContext, config: RuleConfig):
        metric = str(config.config_payload.get("metric", "")).strip()
        threshold = self.numeric_threshold(config, 0.0)
        if not metric:
            return None

        metric_value: float | None = None
        explanation: str | None = None
        evidence: dict[str, object] = {"metric": metric, "threshold": threshold}

        if metric == "amount_gte":
            metric_value = to_float(context.transaction.amount)
            explanation = f"Transaction amount {metric_value:,.2f} exceeded configured threshold {threshold:,.2f}."
        elif metric == "same_amount_count_10m":
            metric_value = float(context.recent_same_amount_count(10))
            explanation = f"Same-amount transfer count of {metric_value:.0f} exceeded threshold {threshold:.0f}."
        elif metric == "distinct_destinations_1h":
            metric_value = float(context.distinct_destinations_count(1))
            explanation = f"Distinct destination count of {metric_value:.0f} exceeded threshold {threshold:.0f}."
        elif metric == "source_velocity_total_15m":
            metric_value = context.recent_velocity_total(15)
            explanation = f"15-minute source velocity total of {metric_value:,.2f} exceeded threshold {threshold:,.2f}."
        elif metric == "destination_source_count_24h":
            metric_value = float(context.risky_destination_source_count(24))
            explanation = f"Destination source concentration of {metric_value:.0f} exceeded threshold {threshold:.0f}."
        else:
            return None

        if metric_value < threshold:
            return None

        configured_score = to_float(config.config_payload.get("score")) or 12.0
        return self.build_hit(
            config,
            score=self.scaled_score(config, configured_score),
            confidence=self.scaled_confidence(config),
            explanation=str(config.config_payload.get("message") or explanation),
            evidence={**evidence, "metric_value": round(metric_value, 2)},
        )

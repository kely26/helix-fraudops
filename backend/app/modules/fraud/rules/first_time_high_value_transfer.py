from app.modules.fraud.interfaces import BaseFraudRule, FraudRuleContext, RuleConfig, to_float
from app.modules.fraud.models import FraudRuleCategory, FraudRuleSeverity


class FirstTimeHighValueTransferRule(BaseFraudRule):
    code = "first_time_high_value_transfer"
    name = "First-time high-value transfer"
    description = "A first observed transfer exceeds the platform's high-value threshold."
    category = FraudRuleCategory.BEHAVIORAL
    default_severity = FraudRuleSeverity.HIGH
    default_threshold = 1000000
    default_weight = 0.9
    default_confidence = 74.0
    default_config_payload = {"window_days": 180}

    def evaluate(self, context: FraudRuleContext, config: RuleConfig):
        window_days = int(self.numeric_config(config, "window_days", 180))
        high_value_threshold = self.numeric_threshold(config, 1000000.0)
        history_count = context.historical_transfer_count(window_days)
        current_amount = to_float(context.transaction.amount)
        if history_count > 0 or current_amount < high_value_threshold:
            return None

        return self.build_hit(
            config,
            score=self.scaled_score(config, 14.0, min(1.5, current_amount / high_value_threshold)),
            confidence=self.scaled_confidence(config, modifier=6.0),
            explanation=(
                f"This appears to be the first observed transfer in the last {window_days} days and its "
                f"value of {current_amount:,.2f} exceeds the high-value threshold of {high_value_threshold:,.2f}."
            ),
            evidence={"window_days": window_days, "history_count": history_count, "high_value_threshold": high_value_threshold},
        )

from app.modules.fraud.interfaces import BaseFraudRule, FraudRuleContext, RuleConfig
from app.modules.fraud.models import FraudRuleCategory, FraudRuleSeverity


class RapidRepeatedTransfersRule(BaseFraudRule):
    code = "rapid_repeated_transfers"
    name = "Rapid repeated transfers"
    description = "The wallet has executed the same amount repeatedly in a short interval."
    category = FraudRuleCategory.VELOCITY
    default_severity = FraudRuleSeverity.HIGH
    default_threshold = 3
    default_weight = 1.0
    default_confidence = 82.0
    default_config_payload = {"lookback_minutes": 10}

    def evaluate(self, context: FraudRuleContext, config: RuleConfig):
        lookback_minutes = int(self.numeric_config(config, "lookback_minutes", 10))
        threshold = int(self.numeric_threshold(config, 3))
        count = context.recent_same_amount_count(lookback_minutes)
        if count < threshold:
            return None

        return self.build_hit(
            config,
            score=self.scaled_score(config, 18.0, 1 + max(0, count - threshold) * 0.05),
            confidence=self.scaled_confidence(config, modifier=min(10.0, (count - threshold) * 3.0)),
            explanation=(
                f"{count} transfers for the same amount were observed within the last "
                f"{lookback_minutes} minutes."
            ),
            evidence={"count_last_window": count, "lookback_minutes": lookback_minutes, "amount": str(context.transaction.amount)},
        )

from app.modules.fraud.interfaces import BaseFraudRule, FraudRuleContext, RuleConfig
from app.modules.fraud.models import FraudRuleCategory, FraudRuleSeverity


class RiskyDestinationConcentrationRule(BaseFraudRule):
    code = "risky_destination_concentration"
    name = "Risky destination concentration"
    description = "A destination wallet is receiving funds from many sources in a concentrated period."
    category = FraudRuleCategory.BENEFICIARY
    default_severity = FraudRuleSeverity.HIGH
    default_threshold = 5
    default_weight = 0.95
    default_confidence = 77.0
    default_config_payload = {"lookback_hours": 24}

    def evaluate(self, context: FraudRuleContext, config: RuleConfig):
        lookback_hours = int(self.numeric_config(config, "lookback_hours", 24))
        threshold = int(self.numeric_threshold(config, 5))
        distinct_sources = context.risky_destination_source_count(lookback_hours)
        if distinct_sources < threshold:
            return None

        return self.build_hit(
            config,
            score=self.scaled_score(config, 14.0, 1 + max(0, distinct_sources - threshold) * 0.05),
            confidence=self.scaled_confidence(config, modifier=min(10.0, (distinct_sources - threshold) * 2.0)),
            explanation=(
                f"The beneficiary wallet has received funds from {distinct_sources} distinct source wallets "
                f"in the last {lookback_hours} hours."
            ),
            evidence={
                "lookback_hours": lookback_hours,
                "distinct_sources": distinct_sources,
                "threshold": threshold,
            },
        )

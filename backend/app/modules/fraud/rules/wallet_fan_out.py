from app.modules.fraud.interfaces import BaseFraudRule, FraudRuleContext, RuleConfig
from app.modules.fraud.models import FraudRuleCategory, FraudRuleSeverity


class WalletFanOutBehaviorRule(BaseFraudRule):
    code = "wallet_fan_out_behavior"
    name = "Wallet fan-out behavior"
    description = "The source wallet is distributing funds to multiple beneficiaries in a short window."
    category = FraudRuleCategory.BENEFICIARY
    default_severity = FraudRuleSeverity.HIGH
    default_threshold = 4
    default_weight = 0.95
    default_confidence = 79.0
    default_config_payload = {"lookback_hours": 1}

    def evaluate(self, context: FraudRuleContext, config: RuleConfig):
        lookback_hours = int(self.numeric_config(config, "lookback_hours", 1))
        threshold = int(self.numeric_threshold(config, 4))
        distinct_destinations = context.distinct_destinations_count(lookback_hours)
        if distinct_destinations < threshold:
            return None

        return self.build_hit(
            config,
            score=self.scaled_score(config, 15.0, 1 + max(0, distinct_destinations - threshold) * 0.08),
            confidence=self.scaled_confidence(config, modifier=min(10.0, (distinct_destinations - threshold) * 2.5)),
            explanation=(
                f"The source wallet reached {distinct_destinations} distinct destination accounts in the last "
                f"{lookback_hours} hour(s), breaching the configured threshold of {threshold}."
            ),
            evidence={
                "lookback_hours": lookback_hours,
                "distinct_destinations": distinct_destinations,
                "threshold": threshold,
            },
        )

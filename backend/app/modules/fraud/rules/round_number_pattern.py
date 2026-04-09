from decimal import Decimal

from app.modules.fraud.interfaces import BaseFraudRule, FraudRuleContext, RuleConfig, to_float
from app.modules.fraud.models import FraudRuleCategory, FraudRuleSeverity


class RoundNumberSuspiciousPatternRule(BaseFraudRule):
    code = "round_number_suspicious_pattern"
    name = "Round-number suspicious pattern"
    description = "A high-value round-number transfer matches known structuring patterns."
    category = FraudRuleCategory.AML
    default_severity = FraudRuleSeverity.MEDIUM
    default_threshold = 500000
    default_weight = 0.8
    default_confidence = 68.0
    default_config_payload = {"rounding_increment": 100000}

    def evaluate(self, context: FraudRuleContext, config: RuleConfig):
        min_amount = self.numeric_threshold(config, 500000.0)
        rounding_increment = self.numeric_config(config, "rounding_increment", 100000.0)
        amount = Decimal(str(context.transaction.amount))
        if to_float(amount) < min_amount:
            return None
        if rounding_increment <= 0 or amount % Decimal(str(rounding_increment)) != 0:
            return None

        return self.build_hit(
            config,
            score=self.scaled_score(config, 8.0),
            confidence=self.scaled_confidence(config, modifier=4.0),
            explanation=(
                f"Transfer amount {to_float(amount):,.2f} is a high-value round number aligned to the "
                f"configured increment of {rounding_increment:,.2f}."
            ),
            evidence={"amount": str(amount), "minimum_amount": min_amount, "rounding_increment": rounding_increment},
        )

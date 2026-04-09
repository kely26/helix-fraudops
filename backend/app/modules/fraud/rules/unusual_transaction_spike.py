from app.modules.fraud.interfaces import BaseFraudRule, FraudRuleContext, RuleConfig, to_float
from app.modules.fraud.models import FraudRuleCategory, FraudRuleSeverity


class UnusualTransactionAmountSpikeRule(BaseFraudRule):
    code = "unusual_transaction_spike"
    name = "Unusual transaction amount spike"
    description = "The transaction amount materially exceeds the account's historical average."
    category = FraudRuleCategory.BEHAVIORAL
    default_severity = FraudRuleSeverity.HIGH
    default_threshold = 3
    default_weight = 1.0
    default_confidence = 78.0
    default_config_payload = {"window_days": 30, "min_history_count": 3}

    def evaluate(self, context: FraudRuleContext, config: RuleConfig):
        window_days = int(self.numeric_config(config, "window_days", 30))
        multiplier = self.numeric_threshold(config, 3.0)
        min_history_count = int(self.numeric_config(config, "min_history_count", 3))
        average_amount = context.historical_average_amount(window_days)
        history_count = context.historical_transfer_count(window_days)
        current_amount = to_float(context.transaction.amount)

        if average_amount is None or history_count < min_history_count:
            return None
        if current_amount < average_amount * multiplier:
            return None

        ratio = current_amount / average_amount if average_amount else multiplier
        return self.build_hit(
            config,
            score=self.scaled_score(config, 16.0, min(1.6, ratio / multiplier)),
            confidence=self.scaled_confidence(config, modifier=min(12.0, (ratio - multiplier) * 4.0)),
            explanation=(
                f"The current amount of {current_amount:,.2f} is {ratio:.2f}x the historical average "
                f"of {average_amount:,.2f} over the last {window_days} days."
            ),
            evidence={
                "window_days": window_days,
                "history_count": history_count,
                "historic_average": average_amount,
                "multiplier_threshold": multiplier,
            },
        )

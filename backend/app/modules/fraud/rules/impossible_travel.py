from app.modules.fraud.interfaces import (
    BaseFraudRule,
    FraudRuleContext,
    RuleConfig,
    ensure_utc_datetime,
)
from app.modules.fraud.models import FraudRuleCategory, FraudRuleSeverity


class ImpossibleTravelRule(BaseFraudRule):
    code = "impossible_travel"
    name = "Impossible travel"
    description = "The same customer appears to transact from different countries too quickly."
    category = FraudRuleCategory.GEOLOCATION
    default_severity = FraudRuleSeverity.HIGH
    default_threshold = 2
    default_weight = 1.0
    default_confidence = 85.0

    def evaluate(self, context: FraudRuleContext, config: RuleConfig):
        previous_transaction = context.previous_customer_transaction()
        if previous_transaction is None:
            return None
        if not previous_transaction.location_country or not context.transaction.location_country:
            return None
        if previous_transaction.location_country == context.transaction.location_country:
            return None

        max_hours = self.numeric_threshold(config, 2.0)
        current_occurred_at = ensure_utc_datetime(context.transaction.occurred_at)
        previous_occurred_at = ensure_utc_datetime(previous_transaction.occurred_at)
        if current_occurred_at is None or previous_occurred_at is None:
            return None

        elapsed_hours = (current_occurred_at - previous_occurred_at).total_seconds() / 3600
        if elapsed_hours > max_hours:
            return None

        return self.build_hit(
            config,
            score=self.scaled_score(config, 18.0, 1.2 if elapsed_hours < 1 else 1.0),
            confidence=self.scaled_confidence(config, modifier=10.0 if elapsed_hours < 1 else 5.0),
            explanation=(
                f"The customer moved from {previous_transaction.location_country} to "
                f"{context.transaction.location_country} within {elapsed_hours:.2f} hour(s)."
            ),
            evidence={
                "previous_country": previous_transaction.location_country,
                "current_country": context.transaction.location_country,
                "elapsed_hours": round(elapsed_hours, 2),
                "threshold_hours": max_hours,
            },
        )

from datetime import timedelta, timezone

from app.modules.fraud.interfaces import BaseFraudRule, FraudRuleContext, RuleConfig
from app.modules.fraud.models import FraudRuleCategory, FraudRuleSeverity


class SimSwapRiskSignalRule(BaseFraudRule):
    code = "sim_swap_risk_signal"
    name = "SIM swap risk signal"
    description = "A placeholder SIM swap risk signal indicates recent telecom identity instability."
    category = FraudRuleCategory.DEVICE
    default_severity = FraudRuleSeverity.CRITICAL
    default_threshold = 48
    default_weight = 1.0
    default_confidence = 86.0
    default_config_payload = {"signal_source": "placeholder_upstream_flag"}

    def evaluate(self, context: FraudRuleContext, config: RuleConfig):
        lookback_hours = self.numeric_threshold(config, 48.0)
        sim_swap_detected_at = context.source_account.sim_swap_detected_at
        occurred_at = context.transaction.occurred_at

        if sim_swap_detected_at is not None and sim_swap_detected_at.tzinfo is None:
            sim_swap_detected_at = sim_swap_detected_at.replace(tzinfo=timezone.utc)
        if occurred_at.tzinfo is None:
            occurred_at = occurred_at.replace(tzinfo=timezone.utc)

        recent_sim_swap = (
            sim_swap_detected_at is not None
            and sim_swap_detected_at >= occurred_at - timedelta(hours=lookback_hours)
        )
        if not context.transaction.sim_swap_flag and not recent_sim_swap:
            return None

        return self.build_hit(
            config,
            score=self.scaled_score(config, 20.0),
            confidence=self.scaled_confidence(config, modifier=6.0),
            explanation=(
                "The transaction or linked wallet carries a recent SIM swap indicator. "
                "This rule is currently driven by upstream telecom telemetry placeholders."
            ),
            evidence={
                "sim_swap_flag": context.transaction.sim_swap_flag,
                "recent_wallet_sim_swap": recent_sim_swap,
                "lookback_hours": lookback_hours,
                "signal_source": config.config_payload.get("signal_source", "placeholder_upstream_flag"),
            },
        )

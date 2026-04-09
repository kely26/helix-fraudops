from app.modules.fraud.interfaces import BaseFraudRule, FraudRuleContext, RuleConfig, to_float
from app.modules.fraud.models import FraudRuleCategory, FraudRuleSeverity


class NewDeviceHighRiskTransactionRule(BaseFraudRule):
    code = "new_device_high_risk_transaction"
    name = "New device with high-risk transaction"
    description = "A sensitive transaction was initiated from a device not recently associated with the wallet."
    category = FraudRuleCategory.DEVICE
    default_severity = FraudRuleSeverity.HIGH
    default_threshold = 1000000
    default_weight = 1.0
    default_confidence = 84.0
    default_config_payload = {"account_risk_threshold": 40}

    def evaluate(self, context: FraudRuleContext, config: RuleConfig):
        if not context.transaction.device_id or not context.source_account.last_device_id:
            return None
        if context.transaction.device_id == context.source_account.last_device_id:
            return None

        amount_threshold = self.numeric_threshold(config, 1000000.0)
        account_risk_threshold = self.numeric_config(config, "account_risk_threshold", 40.0)
        current_amount = to_float(context.transaction.amount)
        if current_amount < amount_threshold and context.source_account.risk_score < account_risk_threshold:
            return None

        return self.build_hit(
            config,
            score=self.scaled_score(config, 18.0, 1.1 if current_amount >= amount_threshold else 1.0),
            confidence=self.scaled_confidence(config, modifier=8.0 if context.transaction.sim_swap_flag else 0.0),
            explanation=(
                f"Transaction originated from device '{context.transaction.device_id}', which differs from "
                f"the last trusted device '{context.source_account.last_device_id}'."
            ),
            evidence={
                "previous_device": context.source_account.last_device_id,
                "current_device": context.transaction.device_id,
                "amount": current_amount,
                "amount_threshold": amount_threshold,
                "account_risk_score": context.source_account.risk_score,
                "account_risk_threshold": account_risk_threshold,
            },
        )

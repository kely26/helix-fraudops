from __future__ import annotations

from decimal import Decimal
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.fraud.interfaces import FraudRuleContext, RuleConfig, to_float
from app.modules.fraud.models import (
    FraudRule,
    FraudRuleStatus,
)
from app.modules.fraud.result_models import FraudAssessment, RuleHit
from app.modules.fraud.rules import CustomThresholdDatabaseRule, get_builtin_rules
from app.modules.fraud.scoring_service import RiskScoringService

RULES_ENGINE_VERSION = "heuristic-rules-v2"


class FraudRulesEngine:
    def __init__(self, db: Session) -> None:
        self.db = db
        self._builtin_rules = get_builtin_rules()
        self._custom_threshold_rule = CustomThresholdDatabaseRule()
        self._scoring_service = RiskScoringService(db)

    def sync_rule_catalog(self) -> dict[str, FraudRule]:
        existing_rules = {
            fraud_rule.code: fraud_rule
            for fraud_rule in self.db.scalars(select(FraudRule)).all()
        }
        for builtin_rule in self._builtin_rules:
            fraud_rule = existing_rules.get(builtin_rule.code)
            if fraud_rule is None:
                fraud_rule = FraudRule(**builtin_rule.default_record_payload())
                self.db.add(fraud_rule)
                existing_rules[builtin_rule.code] = fraud_rule
            else:
                fraud_rule.name = builtin_rule.name
                fraud_rule.description = builtin_rule.description
                fraud_rule.category = builtin_rule.category.value
                if not fraud_rule.default_severity:
                    fraud_rule.default_severity = builtin_rule.default_severity.value
                if fraud_rule.threshold_value is None and builtin_rule.default_threshold is not None:
                    fraud_rule.threshold_value = Decimal(str(builtin_rule.default_threshold))
                if not fraud_rule.config_payload:
                    fraud_rule.config_payload = dict(builtin_rule.default_config_payload)
        self.db.flush()
        return existing_rules

    def _evaluate_builtin_rules(self, context: FraudRuleContext, rule_catalog: dict[str, FraudRule]) -> list[RuleHit]:
        triggered_rules: list[RuleHit] = []
        for builtin_rule in self._builtin_rules:
            config = builtin_rule.build_config(rule_catalog.get(builtin_rule.code))
            if not config.enabled:
                continue
            hit = builtin_rule.evaluate(context, config)
            if hit is not None:
                triggered_rules.append(hit)
        return triggered_rules

    def _evaluate_custom_threshold_rules(
        self,
        context: FraudRuleContext,
        rule_catalog: dict[str, FraudRule],
    ) -> list[RuleHit]:
        triggered_rules: list[RuleHit] = []
        builtin_codes = {rule.code for rule in self._builtin_rules}
        for fraud_rule in rule_catalog.values():
            if fraud_rule.code in builtin_codes:
                continue
            if fraud_rule.status != FraudRuleStatus.ACTIVE.value:
                continue
            if fraud_rule.config_payload.get("rule_type") != "custom_threshold":
                continue
            config = RuleConfig(
                code=fraud_rule.code,
                name=fraud_rule.name,
                description=fraud_rule.description,
                category=fraud_rule.category,
                severity=fraud_rule.default_severity,
                enabled=True,
                weight=to_float(fraud_rule.weight),
                threshold_value=fraud_rule.threshold_value,
                version=fraud_rule.version,
                fraud_rule_id=fraud_rule.id,
                config_payload=dict(fraud_rule.config_payload or {}),
            )
            hit = self._custom_threshold_rule.evaluate(context, config)
            if hit is not None:
                triggered_rules.append(hit)
        return triggered_rules

    def evaluate(self, context: FraudRuleContext) -> FraudAssessment:
        rule_catalog = self.sync_rule_catalog()
        triggered_rules = [
            *self._evaluate_builtin_rules(context, rule_catalog),
            *self._evaluate_custom_threshold_rules(context, rule_catalog),
        ]
        triggered_rules.sort(key=lambda rule: (rule.score, rule.confidence), reverse=True)
        return self._scoring_service.score_transaction(
            context=context,
            triggered_rules=triggered_rules,
            evaluated_at=datetime.now(timezone.utc),
        )

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from typing import Any, Callable

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.modules.accounts.models import WalletAccount
from app.modules.customers.models import Customer
from app.modules.fraud.models import FraudRule, FraudRuleCategory, FraudRuleSeverity, FraudRuleStatus
from app.modules.fraud.result_models import RuleHit
from app.modules.transactions.models import Transaction, TransactionStatus


def to_float(value: Decimal | float | int | None) -> float:
    if value is None:
        return 0.0
    return float(value)


def clamp_score(value: float, *, minimum: float = 0.0, maximum: float = 100.0) -> float:
    return max(minimum, min(maximum, round(value, 2)))


def ensure_utc_datetime(value: datetime | None) -> datetime | None:
    if value is None:
        return None
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


@dataclass(slots=True)
class RuleConfig:
    code: str
    name: str
    description: str
    category: str
    severity: str
    enabled: bool
    weight: float
    threshold_value: Decimal | None
    version: int
    fraud_rule_id: str | None
    config_payload: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class FraudRuleContext:
    db: Session
    transaction: Transaction
    source_account: WalletAccount
    customer: Customer
    destination_account: WalletAccount | None = None
    beneficiary_customer: Customer | None = None
    detected_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    _metrics: dict[str, Any] = field(default_factory=dict)

    def metric(self, key: str, loader: Callable[[], Any]) -> Any:
        if key not in self._metrics:
            self._metrics[key] = loader()
        return self._metrics[key]

    def recent_same_amount_count(self, lookback_minutes: int) -> int:
        key = f"recent_same_amount_count:{lookback_minutes}"
        return self.metric(
            key,
            lambda: (
                self.db.scalar(
                    select(func.count())
                    .select_from(Transaction)
                    .where(
                        Transaction.source_account_id == self.transaction.source_account_id,
                        Transaction.amount == self.transaction.amount,
                        Transaction.occurred_at >= self.transaction.occurred_at - timedelta(minutes=lookback_minutes),
                        Transaction.occurred_at <= self.transaction.occurred_at,
                        Transaction.status == TransactionStatus.COMPLETED.value,
                    )
                )
                or 0
            ),
        )

    def historical_average_amount(self, window_days: int) -> float | None:
        key = f"historical_average_amount:{window_days}"
        return self.metric(
            key,
            lambda: (
                lambda avg: round(to_float(avg), 2) if avg is not None else None
            )(
                self.db.scalar(
                    select(func.avg(Transaction.amount)).where(
                        Transaction.source_account_id == self.transaction.source_account_id,
                        Transaction.occurred_at >= self.transaction.occurred_at - timedelta(days=window_days),
                        Transaction.occurred_at < self.transaction.occurred_at,
                        Transaction.status == TransactionStatus.COMPLETED.value,
                    )
                )
            ),
        )

    def historical_transfer_count(self, window_days: int) -> int:
        key = f"historical_transfer_count:{window_days}"
        return self.metric(
            key,
            lambda: (
                self.db.scalar(
                    select(func.count())
                    .select_from(Transaction)
                    .where(
                        Transaction.source_account_id == self.transaction.source_account_id,
                        Transaction.occurred_at >= self.transaction.occurred_at - timedelta(days=window_days),
                        Transaction.occurred_at < self.transaction.occurred_at,
                        Transaction.status == TransactionStatus.COMPLETED.value,
                    )
                )
                or 0
            ),
        )

    def distinct_destinations_count(self, lookback_hours: int) -> int:
        key = f"distinct_destinations_count:{lookback_hours}"
        return self.metric(
            key,
            lambda: (
                self.db.scalar(
                    select(func.count(func.distinct(Transaction.destination_account_id))).where(
                        Transaction.source_account_id == self.transaction.source_account_id,
                        Transaction.occurred_at >= self.transaction.occurred_at - timedelta(hours=lookback_hours),
                        Transaction.occurred_at <= self.transaction.occurred_at,
                    )
                )
                or 0
            ),
        )

    def previous_customer_transaction(self) -> Transaction | None:
        key = "previous_customer_transaction"
        return self.metric(
            key,
            lambda: self.db.scalar(
                select(Transaction)
                .where(
                    Transaction.initiated_by_customer_id == self.transaction.initiated_by_customer_id,
                    Transaction.occurred_at < self.transaction.occurred_at,
                )
                .order_by(Transaction.occurred_at.desc())
                .limit(1)
            ),
        )

    def recent_velocity_count(self, lookback_minutes: int) -> int:
        key = f"recent_velocity_count:{lookback_minutes}"
        return self.metric(
            key,
            lambda: (
                self.db.scalar(
                    select(func.count())
                    .select_from(Transaction)
                    .where(
                        Transaction.source_account_id == self.transaction.source_account_id,
                        Transaction.occurred_at >= self.transaction.occurred_at - timedelta(minutes=lookback_minutes),
                        Transaction.occurred_at <= self.transaction.occurred_at,
                    )
                )
                or 0
            ),
        )

    def recent_velocity_total(self, lookback_minutes: int) -> float:
        key = f"recent_velocity_total:{lookback_minutes}"
        return self.metric(
            key,
            lambda: round(
                to_float(
                    self.db.scalar(
                        select(func.sum(Transaction.amount)).where(
                            Transaction.source_account_id == self.transaction.source_account_id,
                            Transaction.occurred_at
                            >= self.transaction.occurred_at - timedelta(minutes=lookback_minutes),
                            Transaction.occurred_at <= self.transaction.occurred_at,
                        )
                    )
                ),
                2,
            ),
        )

    def risky_destination_source_count(self, lookback_hours: int) -> int:
        key = f"risky_destination_source_count:{lookback_hours}"
        return self.metric(
            key,
            lambda: (
                self.db.scalar(
                    select(func.count(func.distinct(Transaction.source_account_id))).where(
                        Transaction.destination_account_id == self.transaction.destination_account_id,
                        Transaction.occurred_at >= self.transaction.occurred_at - timedelta(hours=lookback_hours),
                        Transaction.occurred_at <= self.transaction.occurred_at,
                    )
                )
                or 0
            ),
        )


class FraudRuleInterface(ABC):
    code: str
    name: str
    description: str
    category: FraudRuleCategory
    default_severity: FraudRuleSeverity
    default_threshold: Decimal | None = None
    default_weight: float = 1.0
    default_confidence: float = 75.0
    default_config_payload: dict[str, Any] = {}

    @abstractmethod
    def evaluate(self, context: FraudRuleContext, config: RuleConfig) -> RuleHit | None:
        raise NotImplementedError


class BaseFraudRule(FraudRuleInterface):
    def default_record_payload(self) -> dict[str, Any]:
        return {
            "code": self.code,
            "name": self.name,
            "description": self.description,
            "category": self.category.value,
            "status": FraudRuleStatus.ACTIVE.value,
            "default_severity": self.default_severity.value,
            "threshold_value": self.default_threshold,
            "weight": Decimal(str(self.default_weight)),
            "config_payload": dict(self.default_config_payload),
        }

    def build_config(self, fraud_rule: FraudRule | None) -> RuleConfig:
        config_payload = dict(self.default_config_payload)
        if fraud_rule:
            config_payload.update(fraud_rule.config_payload or {})

        enabled = fraud_rule is None or fraud_rule.status == FraudRuleStatus.ACTIVE.value
        return RuleConfig(
            code=fraud_rule.code if fraud_rule else self.code,
            name=fraud_rule.name if fraud_rule else self.name,
            description=fraud_rule.description if fraud_rule else self.description,
            category=fraud_rule.category if fraud_rule else self.category.value,
            severity=fraud_rule.default_severity if fraud_rule else self.default_severity.value,
            enabled=enabled,
            weight=to_float(fraud_rule.weight) if fraud_rule else self.default_weight,
            threshold_value=fraud_rule.threshold_value if fraud_rule else self.default_threshold,
            version=fraud_rule.version if fraud_rule else 1,
            fraud_rule_id=fraud_rule.id if fraud_rule else None,
            config_payload=config_payload,
        )

    def numeric_threshold(self, config: RuleConfig, fallback: float) -> float:
        if config.threshold_value is not None:
            return to_float(config.threshold_value)
        threshold = config.config_payload.get("threshold")
        return to_float(threshold) if threshold is not None else fallback

    def numeric_config(self, config: RuleConfig, key: str, fallback: float) -> float:
        value = config.config_payload.get(key)
        return to_float(value) if value is not None else fallback

    def scaled_score(self, config: RuleConfig, base_score: float, multiplier: float = 1.0) -> float:
        return clamp_score(base_score * max(config.weight, 0.1) * multiplier)

    def scaled_confidence(
        self,
        config: RuleConfig,
        *,
        base_confidence: float | None = None,
        modifier: float = 0.0,
    ) -> float:
        configured = config.config_payload.get("confidence")
        reference_confidence = to_float(configured) if configured is not None else (
            base_confidence if base_confidence is not None else self.default_confidence
        )
        return clamp_score(reference_confidence + modifier)

    def build_hit(
        self,
        config: RuleConfig,
        *,
        score: float,
        confidence: float,
        explanation: str,
        evidence: dict[str, Any],
    ) -> RuleHit:
        return RuleHit(
            code=config.code,
            title=config.name,
            category=config.category,
            score=clamp_score(score),
            confidence=clamp_score(confidence),
            severity=config.severity,
            description=config.description,
            explanation=explanation,
            evidence=evidence,
            fraud_rule_id=config.fraud_rule_id,
        )

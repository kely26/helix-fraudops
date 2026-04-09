from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import APIError
from app.modules.accounts.models import WalletAccount
from app.modules.alerts.models import Alert, AlertActionType
from app.modules.alerts.service import record_alert_timeline_event
from app.modules.customers.models import Customer
from app.modules.devices.models import Device
from app.modules.fraud.engine import RULES_ENGINE_VERSION, FraudRulesEngine
from app.modules.fraud.interfaces import FraudRuleContext
from app.modules.fraud.models import RiskScore, RiskScoreScope, RiskScoreSource
from app.modules.fraud.result_models import RuleHit, ScoreContribution
from app.modules.fraud.schemas import (
    RiskScoreHistoryPointResponse,
    TransactionRiskExplanationResponse,
)
from app.modules.fraud.scoring_service import (
    HEURISTIC_ANOMALY_MODEL_VERSION,
    SCORING_STRATEGY_VERSION,
)
from app.modules.fraud.result_models import FraudAssessment
from app.modules.transactions.models import Transaction


def _to_decimal(value: float) -> Decimal:
    return Decimal(str(round(value, 2)))


def _load_transaction_context(
    db: Session,
    transaction_id: str,
) -> tuple[Transaction, WalletAccount, Customer, WalletAccount | None, Customer | None]:
    transaction = db.scalar(select(Transaction).where(Transaction.id == transaction_id))
    if not transaction:
        raise APIError(status_code=404, code="transaction_not_found", message="Transaction was not found")

    source_account = db.scalar(select(WalletAccount).where(WalletAccount.id == transaction.source_account_id))
    customer = db.scalar(select(Customer).where(Customer.id == transaction.initiated_by_customer_id))
    destination_account = db.scalar(
        select(WalletAccount).where(WalletAccount.id == transaction.destination_account_id)
    )
    beneficiary_customer = db.scalar(
        select(Customer).where(Customer.id == transaction.beneficiary_customer_id)
    )
    if not source_account or not customer:
        raise APIError(
            status_code=400,
            code="transaction_context_invalid",
            message="Transaction context is incomplete",
        )
    return transaction, source_account, customer, destination_account, beneficiary_customer


def _resolve_device_internal_id(db: Session, transaction: Transaction) -> str | None:
    if not transaction.device_id:
        return None
    device = db.scalar(select(Device).where(Device.device_fingerprint == transaction.device_id))
    return device.id if device else None


def _persist_transaction_state(
    transaction: Transaction,
    source_account: WalletAccount,
    customer: Customer,
    assessment: FraudAssessment,
) -> None:
    transaction.risk_score = _to_decimal(assessment.total_score)
    transaction.anomaly_score = _to_decimal(assessment.anomaly_score)
    transaction.risk_level = assessment.risk_level
    transaction.processed_at = datetime.now(timezone.utc)
    transaction.scoring_summary = {
        "engine_version": RULES_ENGINE_VERSION,
        "scoring_strategy": assessment.scoring_strategy,
        "confidence_score": assessment.confidence_score,
        "severity_band": assessment.severity_band,
        "primary_rule_code": assessment.primary_rule_code,
        "alert_recommended": assessment.alert_recommended,
        "rules_score": assessment.rules_score,
        "anomaly_score": assessment.anomaly_score,
        "ml_score": assessment.ml_score,
        "weight_configuration": assessment.weight_configuration,
        "rules": [rule.model_dump() for rule in assessment.triggered_rules],
        "score_breakdown": [contribution.model_dump() for contribution in assessment.score_breakdown],
    }

    source_account.last_device_id = transaction.device_id or source_account.last_device_id
    source_account.last_known_country = transaction.location_country or source_account.last_known_country
    source_account.last_activity_at = transaction.occurred_at
    source_account.risk_score = min(
        100.0,
        round((source_account.risk_score * 0.7) + (assessment.total_score * 0.3), 2),
    )
    customer.risk_score = min(
        100.0,
        round((customer.risk_score * 0.8) + (assessment.total_score * 0.2), 2),
    )


def _create_risk_score_history_entry(
    db: Session,
    *,
    transaction: Transaction,
    source_account: WalletAccount,
    customer: Customer,
    assessment: FraudAssessment,
) -> RiskScore:
    if assessment.triggered_rules and assessment.anomaly_score > 0:
        score_source = RiskScoreSource.HYBRID.value
    elif assessment.triggered_rules:
        score_source = RiskScoreSource.RULES_ENGINE.value
    else:
        score_source = RiskScoreSource.ANOMALY_MODEL.value

    risk_score = RiskScore(
        transaction_id=transaction.id,
        customer_id=customer.id,
        wallet_account_id=source_account.id,
        device_id=_resolve_device_internal_id(db, transaction),
        fraud_rule_id=assessment.primary_rule_id,
        score_scope=RiskScoreScope.TRANSACTION.value,
        score_source=score_source,
        total_score=_to_decimal(assessment.total_score),
        anomaly_score=_to_decimal(assessment.anomaly_score),
        confidence_score=_to_decimal(assessment.confidence_score),
        severity_band=assessment.severity_band,
        model_version=HEURISTIC_ANOMALY_MODEL_VERSION,
        rules_version=RULES_ENGINE_VERSION,
        factor_summary={
            "engine_version": RULES_ENGINE_VERSION,
            "scoring_strategy": SCORING_STRATEGY_VERSION,
            "primary_rule_code": assessment.primary_rule_code,
            "rules_score": assessment.rules_score,
            "anomaly_score": assessment.anomaly_score,
            "ml_score": assessment.ml_score,
            "weight_configuration": assessment.weight_configuration,
            "triggered_rules": [rule.model_dump() for rule in assessment.triggered_rules],
            "score_breakdown": [contribution.model_dump() for contribution in assessment.score_breakdown],
        },
        evaluated_at=assessment.evaluated_at,
    )
    db.add(risk_score)
    db.flush()
    return risk_score


def _build_alert_description(assessment: FraudAssessment) -> str:
    if assessment.triggered_rules:
        return assessment.triggered_rules[0].explanation
    return "The anomaly scorer exceeded the configured review threshold."


def _summary_to_rule_hits(summary: dict[str, object]) -> list[RuleHit]:
    return [RuleHit.model_validate(item) for item in summary.get("triggered_rules", [])]


def _summary_to_score_breakdown(summary: dict[str, object]) -> list[ScoreContribution]:
    return [ScoreContribution.model_validate(item) for item in summary.get("score_breakdown", [])]


def get_transaction_risk_explanation(
    db: Session,
    transaction_id: str,
) -> TransactionRiskExplanationResponse:
    transaction = db.scalar(select(Transaction).where(Transaction.id == transaction_id))
    if not transaction:
        raise APIError(status_code=404, code="transaction_not_found", message="Transaction was not found")

    risk_scores = db.scalars(
        select(RiskScore)
        .where(RiskScore.transaction_id == transaction_id)
        .order_by(RiskScore.evaluated_at.desc(), RiskScore.created_at.desc())
        .limit(8)
    ).all()
    if not risk_scores:
        raise APIError(
            status_code=404,
            code="risk_explanation_not_found",
            message="No risk explanation is available for this transaction",
        )

    latest_risk_score = risk_scores[0]
    summary = dict(latest_risk_score.factor_summary or {})
    triggered_rules = _summary_to_rule_hits(summary)
    score_breakdown = _summary_to_score_breakdown(summary)
    history_points = [
        RiskScoreHistoryPointResponse(
            risk_score_id=risk_score.id,
            evaluated_at=risk_score.evaluated_at,
            total_score=float(risk_score.total_score),
            anomaly_score=float(risk_score.anomaly_score or 0),
            confidence_score=float(risk_score.confidence_score or 0),
            severity_band=risk_score.severity_band,
        )
        for risk_score in reversed(risk_scores)
    ]

    return TransactionRiskExplanationResponse(
        transaction_id=transaction.id,
        external_transaction_id=transaction.external_transaction_id,
        latest_risk_score_id=latest_risk_score.id,
        total_score=float(latest_risk_score.total_score),
        rules_score=float(summary.get("rules_score", 0) or 0),
        anomaly_score=float(latest_risk_score.anomaly_score or 0),
        ml_score=float(summary.get("ml_score", 0) or 0),
        confidence_score=float(latest_risk_score.confidence_score or 0),
        risk_level=transaction.risk_level,
        severity_band=latest_risk_score.severity_band,
        scoring_strategy=str(summary.get("scoring_strategy", SCORING_STRATEGY_VERSION)),
        model_version=latest_risk_score.model_version,
        rules_version=latest_risk_score.rules_version,
        evaluated_at=latest_risk_score.evaluated_at,
        primary_rule_code=summary.get("primary_rule_code"),
        triggered_rules=triggered_rules,
        score_breakdown=score_breakdown,
        historical_scores=history_points,
    )


def _upsert_alert(
    db: Session,
    *,
    transaction: Transaction,
    risk_score: RiskScore,
    assessment: FraudAssessment,
) -> Alert | None:
    existing_alert = db.scalar(select(Alert).where(Alert.transaction_id == transaction.id))
    if not assessment.alert_recommended:
        if existing_alert is not None:
            existing_alert.score = assessment.total_score
            existing_alert.rule_hits = {
                "confidence_score": assessment.confidence_score,
                "rules": [rule.model_dump() for rule in assessment.triggered_rules],
            }
            existing_alert.risk_score_id = risk_score.id
            existing_alert.fraud_rule_id = assessment.primary_rule_id
        db.flush()
        return existing_alert

    alert = existing_alert
    created = False
    if alert is None:
        alert = Alert(
            transaction_id=transaction.id,
            customer_id=transaction.initiated_by_customer_id,
            account_id=transaction.source_account_id,
            detected_at=datetime.now(timezone.utc),
        )
        db.add(alert)
        created = True

    alert.rule_code = assessment.primary_rule_code or "heuristic_anomaly"
    alert.title = (
        assessment.triggered_rules[0].title
        if assessment.triggered_rules
        else "Suspicious mobile money transaction detected"
    )
    alert.description = _build_alert_description(assessment)
    alert.severity = assessment.severity_band
    alert.score = assessment.total_score
    alert.rule_hits = {
        "confidence_score": assessment.confidence_score,
        "rules": [rule.model_dump() for rule in assessment.triggered_rules],
    }
    alert.fraud_rule_id = assessment.primary_rule_id
    alert.risk_score_id = risk_score.id
    db.flush()
    if created:
        record_alert_timeline_event(
            db,
            alert=alert,
            action=AlertActionType.SYSTEM_CREATED.value,
            previous_status=None,
            new_status=alert.status,
            note="Alert created automatically after transaction risk crossed the review threshold.",
            event_metadata={
                "risk_score_id": risk_score.id,
                "score": assessment.total_score,
                "severity": alert.severity,
                "rule_code": alert.rule_code,
            },
        )
    return alert


def evaluate_transaction(db: Session, transaction_id: str) -> FraudAssessment:
    transaction, source_account, customer, destination_account, beneficiary_customer = _load_transaction_context(
        db,
        transaction_id,
    )
    engine = FraudRulesEngine(db)
    assessment = engine.evaluate(
        FraudRuleContext(
            db=db,
            transaction=transaction,
            source_account=source_account,
            customer=customer,
            destination_account=destination_account,
            beneficiary_customer=beneficiary_customer,
        )
    )

    _persist_transaction_state(transaction, source_account, customer, assessment)
    risk_score = _create_risk_score_history_entry(
        db,
        transaction=transaction,
        source_account=source_account,
        customer=customer,
        assessment=assessment,
    )
    alert = _upsert_alert(db, transaction=transaction, risk_score=risk_score, assessment=assessment)
    db.flush()

    return assessment.model_copy(
        update={
            "risk_score_id": risk_score.id,
            "alert_id": alert.id if alert else None,
        }
    )

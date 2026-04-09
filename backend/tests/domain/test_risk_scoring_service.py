from datetime import datetime, timezone
from decimal import Decimal
from types import SimpleNamespace

from sqlalchemy import func, select

from app.modules.fraud.models import RiskScore
from app.modules.fraud.result_models import RuleHit
from app.modules.fraud.scoring_service import RiskScoringService
from app.modules.fraud.service import evaluate_transaction
from app.modules.transactions.models import Transaction


class StubFraudContext:
    def __init__(self) -> None:
        self.transaction = SimpleNamespace(
            id="txn-risk-001",
            amount=Decimal("1500000.00"),
            device_id="device-new-01",
            sim_swap_flag=True,
        )
        self.source_account = SimpleNamespace(last_device_id="device-old-01")

    def recent_velocity_count(self, lookback_minutes: int) -> int:
        assert lookback_minutes == 15
        return 4

    def recent_velocity_total(self, lookback_minutes: int) -> float:
        assert lookback_minutes == 15
        return 2_300_000.0


def test_risk_scoring_service_combines_signals_into_weighted_score():
    service = RiskScoringService(db=None)
    context = StubFraudContext()
    triggered_rules = [
        RuleHit(
            code="rapid_repeated_transfers",
            title="Rapid repeated transfers",
            category="velocity",
            score=22.0,
            confidence=88.0,
            severity="high",
            description="Rapid repeated transfer pattern detected.",
            explanation="Four repeated transfers occurred within ten minutes.",
            evidence={"count_last_window": 4},
        ),
        RuleHit(
            code="new_device_high_risk_transaction",
            title="New device with high-risk transaction",
            category="device",
            score=19.0,
            confidence=90.0,
            severity="high",
            description="High-value transfer originated from a new device.",
            explanation="The current device differs from the trusted wallet device.",
            evidence={"previous_device": "device-old-01", "current_device": "device-new-01"},
        ),
    ]

    assessment = service.score_transaction(
        context=context,
        triggered_rules=triggered_rules,
        evaluated_at=datetime.now(timezone.utc),
    )

    assert 0 <= assessment.total_score <= 100
    assert assessment.risk_level in {"medium", "high", "critical"}
    assert assessment.scoring_strategy == "weighted-hybrid-risk-v1"
    assert assessment.weight_configuration == {
        "rules_weight": 0.7,
        "anomaly_weight": 0.3,
        "ml_weight": 0.0,
    }
    assert assessment.rules_score == 41.0
    assert assessment.anomaly_score > 0
    assert {contribution.signal_type for contribution in assessment.score_breakdown} == {
        "rule",
        "anomaly",
        "ml_placeholder",
    }
    assert any(
        contribution.signal_code == "future_ml_blend" and contribution.weighted_score == 0
        for contribution in assessment.score_breakdown
    )


def test_evaluate_transaction_appends_risk_score_history(reset_database, db_session_factory):
    with db_session_factory() as session:
        transaction = session.scalar(
            select(Transaction).where(Transaction.external_transaction_id == "TX-0003")
        )
        baseline_count = session.scalar(
            select(func.count()).select_from(RiskScore).where(RiskScore.transaction_id == transaction.id)
        )

        first_assessment = evaluate_transaction(session, transaction.id)
        session.commit()
        second_assessment = evaluate_transaction(session, transaction.id)
        session.commit()

        updated_count = session.scalar(
            select(func.count()).select_from(RiskScore).where(RiskScore.transaction_id == transaction.id)
        )
        latest_risk_score = session.scalar(
            select(RiskScore)
            .where(RiskScore.transaction_id == transaction.id)
            .order_by(RiskScore.evaluated_at.desc(), RiskScore.created_at.desc())
            .limit(1)
        )

        assert updated_count == baseline_count + 2
        assert first_assessment.risk_score_id != second_assessment.risk_score_id
        assert latest_risk_score.factor_summary["scoring_strategy"] == "weighted-hybrid-risk-v1"
        assert latest_risk_score.factor_summary["score_breakdown"]

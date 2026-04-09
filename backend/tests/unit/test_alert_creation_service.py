from datetime import datetime, timedelta, timezone
from decimal import Decimal

from sqlalchemy import select

from app.modules.alerts.models import Alert, AlertActionType, AlertEvent, AlertStatus
from app.modules.fraud.models import RiskScore
from app.modules.fraud.service import evaluate_transaction
from tests.fixtures.builders import create_repeated_transfer_sequence


def test_evaluate_transaction_creates_risk_score_history_and_alert(db_session):
    transaction = create_repeated_transfer_sequence(
        db_session,
        repeat_count=3,
        amount=Decimal("1200000.00"),
        start_at=datetime.now(timezone.utc) - timedelta(minutes=6),
        location_countries=["KE", "KE", "KE"],
        sim_swap_flag=True,
        device_prefix="alert-service",
    )

    assessment = evaluate_transaction(db_session, transaction.id)
    db_session.commit()

    assert assessment.alert_id is not None
    assert assessment.risk_score_id is not None
    assert assessment.alert_recommended is True

    alert = db_session.scalar(select(Alert).where(Alert.id == assessment.alert_id))
    risk_score = db_session.scalar(select(RiskScore).where(RiskScore.id == assessment.risk_score_id))
    timeline = db_session.scalars(
        select(AlertEvent)
        .where(AlertEvent.alert_id == assessment.alert_id)
        .order_by(AlertEvent.occurred_at.asc())
    ).all()

    assert alert is not None
    assert risk_score is not None
    assert alert.status == AlertStatus.OPEN.value
    assert alert.risk_score_id == risk_score.id
    assert alert.rule_hits["rules"]
    assert timeline[0].action == AlertActionType.SYSTEM_CREATED.value
    assert timeline[0].event_metadata["risk_score_id"] == risk_score.id

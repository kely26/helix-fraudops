from datetime import datetime, timedelta, timezone
from decimal import Decimal

from app.modules.fraud.interfaces import FraudRuleContext
from app.modules.fraud.rules.impossible_travel import ImpossibleTravelRule
from app.modules.fraud.rules.rapid_repeated_transfers import RapidRepeatedTransfersRule
from tests.fixtures.builders import (
    create_repeated_transfer_sequence,
    create_transaction,
    get_customer_by_ref,
    get_wallet_by_customer_ref,
)


def test_rapid_repeated_transfers_rule_emits_explainable_hit(db_session):
    transaction = create_repeated_transfer_sequence(
        db_session,
        repeat_count=3,
        amount=Decimal("450000.00"),
        start_at=datetime.now(timezone.utc) - timedelta(minutes=5),
        location_countries=["UG", "UG", "UG"],
    )
    source_account = get_wallet_by_customer_ref(db_session, "CUST-1001")
    destination_account = get_wallet_by_customer_ref(db_session, "CUST-1002")
    customer = get_customer_by_ref(db_session, "CUST-1001")
    beneficiary_customer = get_customer_by_ref(db_session, "CUST-1002")

    rule = RapidRepeatedTransfersRule()
    hit = rule.evaluate(
        FraudRuleContext(
            db=db_session,
            transaction=transaction,
            source_account=source_account,
            customer=customer,
            destination_account=destination_account,
            beneficiary_customer=beneficiary_customer,
        ),
        rule.build_config(None),
    )

    assert hit is not None
    assert hit.code == "rapid_repeated_transfers"
    assert hit.confidence >= 80
    assert hit.evidence["count_last_window"] >= 3
    assert "same amount" in hit.explanation.lower()


def test_impossible_travel_rule_detects_cross_border_activity_within_threshold(db_session):
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    create_transaction(
        db_session,
        external_transaction_id="TX-TRAVEL-BASE",
        amount=Decimal("180000.00"),
        occurred_at=now - timedelta(minutes=45),
        location_country="UG",
        location_city="Kampala",
        device_id="travel-device-base",
    )
    current_transaction = create_transaction(
        db_session,
        external_transaction_id="TX-TRAVEL-CURRENT",
        amount=Decimal("190000.00"),
        occurred_at=now,
        location_country="KE",
        location_city="Nairobi",
        device_id="travel-device-current",
    )
    db_session.commit()

    source_account = get_wallet_by_customer_ref(db_session, "CUST-1001")
    destination_account = get_wallet_by_customer_ref(db_session, "CUST-1002")
    customer = get_customer_by_ref(db_session, "CUST-1001")
    beneficiary_customer = get_customer_by_ref(db_session, "CUST-1002")

    rule = ImpossibleTravelRule()
    hit = rule.evaluate(
        FraudRuleContext(
            db=db_session,
            transaction=current_transaction,
            source_account=source_account,
            customer=customer,
            destination_account=destination_account,
            beneficiary_customer=beneficiary_customer,
        ),
        rule.build_config(None),
    )

    assert hit is not None
    assert hit.code == "impossible_travel"
    assert hit.evidence["previous_country"] == "UG"
    assert hit.evidence["current_country"] == "KE"
    assert hit.evidence["elapsed_hours"] <= hit.evidence["threshold_hours"]

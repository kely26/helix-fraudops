from sqlalchemy.orm import Session

from app.modules.fraud.service import evaluate_transaction


def evaluate_transaction_example(db: Session, transaction_id: str) -> None:
    assessment = evaluate_transaction(db, transaction_id)
    print(
        {
            "transaction_id": assessment.transaction_id,
            "total_score": assessment.total_score,
            "rules_score": assessment.rules_score,
            "anomaly_score": assessment.anomaly_score,
            "confidence_score": assessment.confidence_score,
            "risk_level": assessment.risk_level,
            "severity_band": assessment.severity_band,
            "scoring_strategy": assessment.scoring_strategy,
            "triggered_rules": [rule.code for rule in assessment.triggered_rules],
            "score_breakdown": [
                {
                    "signal_code": contribution.signal_code,
                    "weighted_score": contribution.weighted_score,
                    "explanation": contribution.explanation,
                }
                for contribution in assessment.score_breakdown
            ],
            "alert_recommended": assessment.alert_recommended,
        }
    )

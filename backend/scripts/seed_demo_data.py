from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from sqlalchemy import func, select

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.db.base import Base
from app.db.bootstrap import bootstrap_database
from app.db.seed import get_demo_fraud_scenarios
from app.db.session import SessionLocal, engine
from app.modules.accounts.models import WalletAccount
from app.modules.alerts.models import Alert
from app.modules.audit.models import AuditLog
from app.modules.cases.models import Case
from app.modules.customers.models import Customer
from app.modules.devices.models import Device
from app.modules.notifications.models import NotificationEvent
from app.modules.transactions.models import Transaction
from app.modules.users.models import User


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Seed the Mobile Money Fraud Monitoring demo dataset.",
    )
    parser.add_argument(
        "--reset",
        action="store_true",
        help="Drop and recreate all tables before seeding. Recommended for demo refreshes.",
    )
    parser.add_argument(
        "--summary-only",
        action="store_true",
        help="Do not seed. Print the current dataset summary only.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Emit the dataset summary as JSON.",
    )
    return parser.parse_args()


def reset_database() -> None:
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as session:
        from app.db.seed import seed_database

        seed_database(session)


def build_summary() -> dict[str, object]:
    with SessionLocal() as session:
        counts = {
            "users": session.scalar(select(func.count()).select_from(User)) or 0,
            "customers": session.scalar(select(func.count()).select_from(Customer)) or 0,
            "wallet_accounts": session.scalar(select(func.count()).select_from(WalletAccount)) or 0,
            "devices": session.scalar(select(func.count()).select_from(Device)) or 0,
            "transactions": session.scalar(select(func.count()).select_from(Transaction)) or 0,
            "suspicious_transactions": session.scalar(
                select(func.count()).select_from(Transaction).where(Transaction.risk_score >= 70)
            )
            or 0,
            "alerts": session.scalar(select(func.count()).select_from(Alert)) or 0,
            "cases": session.scalar(select(func.count()).select_from(Case)) or 0,
            "audit_logs": session.scalar(select(func.count()).select_from(AuditLog)) or 0,
            "notification_events": session.scalar(select(func.count()).select_from(NotificationEvent)) or 0,
        }

        analysts = session.execute(
            select(
                User.full_name,
                User.email,
                User.role,
            ).order_by(User.role, User.full_name)
        ).all()
        case_highlights = session.execute(
            select(Case.case_number, Case.title, Case.status, Case.priority)
            .order_by(Case.created_at.desc())
            .limit(5)
        ).all()
        alert_highlights = session.execute(
            select(Alert.title, Alert.status, Alert.severity, Alert.score)
            .order_by(Alert.detected_at.desc())
            .limit(5)
        ).all()

    return {
        "counts": counts,
        "demo_users": [
            {"full_name": full_name, "email": email, "role": role}
            for full_name, email, role in analysts
        ],
        "fraud_scenarios": list(get_demo_fraud_scenarios()),
        "case_highlights": [
            {
                "case_number": case_number,
                "title": title,
                "status": status,
                "priority": priority,
            }
            for case_number, title, status, priority in case_highlights
        ],
        "alert_highlights": [
            {
                "title": title,
                "status": status,
                "severity": severity,
                "score": float(score),
            }
            for title, status, severity, score in alert_highlights
        ],
    }


def print_text_summary(summary: dict[str, object]) -> None:
    counts = summary["counts"]
    print("Demo dataset ready")
    print("------------------")
    print(f"Users: {counts['users']}")
    print(f"Customers: {counts['customers']}")
    print(f"Wallet accounts: {counts['wallet_accounts']}")
    print(f"Devices: {counts['devices']}")
    print(f"Transactions: {counts['transactions']}")
    print(f"Suspicious transactions: {counts['suspicious_transactions']}")
    print(f"Alerts: {counts['alerts']}")
    print(f"Cases: {counts['cases']}")
    print(f"Audit logs: {counts['audit_logs']}")
    print(f"Notification events: {counts['notification_events']}")
    print()
    print("Seeded fraud scenarios")
    print("----------------------")
    for scenario in summary["fraud_scenarios"]:
        print(f"- {scenario['title']}: {scenario['description']}")
    print()
    print("Case highlights")
    print("---------------")
    for case in summary["case_highlights"]:
        print(f"- {case['case_number']} [{case['status']}/{case['priority']}] {case['title']}")


def main() -> None:
    args = parse_args()

    if args.summary_only:
        summary = build_summary()
    else:
        if args.reset:
            reset_database()
        else:
            bootstrap_database()
        summary = build_summary()

    if args.json:
        print(json.dumps(summary, indent=2))
        return

    print_text_summary(summary)


if __name__ == "__main__":
    main()

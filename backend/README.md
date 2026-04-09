# Backend

The backend powers Helix FraudOps: transaction ingestion, fraud scoring, alerting, investigation workflows, analytics, admin controls, and audit logging.

## Technology Stack

- Python 3.12
- FastAPI
- SQLAlchemy 2.x
- PostgreSQL
- Redis
- Celery
- Alembic scaffold
- Pytest

## Design Principles

- modular monolith with bounded contexts
- explicit service layer and transport separation
- secure-by-default configuration
- append-only risk history and audit logging
- background processing for heavy or scheduled work
- future-ready service seams without early microservice complexity

## Module Overview

- `app/api/` versioned REST surface and dependency wiring
- `app/core/` settings, security, middleware, logging, and shared utilities
- `app/db/` base models, session management, bootstrap, and seed logic
- `app/modules/auth/` JWT login, refresh, logout, profile, and access context
- `app/modules/users/` internal identities, roles, permissions, and RBAC
- `app/modules/customers/` customer master profile and KYC context
- `app/modules/accounts/` wallet risk posture and account metadata
- `app/modules/transactions/` ingestion endpoints and transaction explorer data
- `app/modules/fraud/` rules engine, scoring, and risk history
- `app/modules/alerts/` alert lifecycle and event timelines
- `app/modules/cases/` investigation cases, notes, related transactions, and timelines
- `app/modules/reports/` dashboard analytics and generated reports
- `app/modules/audit/` immutable audit ledger and query API
- `app/modules/admin/` rules, thresholds, and system configuration
- `app/modules/notifications/` template rendering, provider abstraction, and delivery tracking
- `app/worker/` Celery app and background jobs

## Core API Domains

- authentication: `/api/v1/auth/*`
- transactions: `/api/v1/transactions/*`
- alerts: `/api/v1/alerts/*`
- cases: `/api/v1/cases/*`
- reports: `/api/v1/reports/*`
- audit logs: `/api/v1/audit-logs`
- admin settings and rules: `/api/v1/admin/*`

Interactive API docs are exposed at:

- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

## Local Development

1. Create and activate a virtual environment.
2. Install dependencies:
   `pip install -e .[dev]`
3. Copy the root environment file:
   `cp ../.env.example ../.env`
4. Bootstrap schema and seed data:
   `python -m app.db.bootstrap`
5. Refresh the richer demo dataset if needed:
   `python scripts/seed_demo_data.py --reset`
6. Run the API:
   `uvicorn app.main:app --reload`

## Celery Workers

Run the worker:

```bash
celery -A app.worker.celery_app.celery_app worker \
  --loglevel=INFO \
  -Q transactions,notifications,reports,risk,cases,default
```

Run beat:

```bash
celery -A app.worker.celery_app.celery_app beat --loglevel=INFO
```

Key background jobs:

- `transactions.evaluate`
- `transactions.evaluate_bulk`
- `notifications.dispatch`
- `notifications.dispatch_pending`
- `reports.generate_daily`
- `risk.recompute_recent`
- `cases.stale_case_reminders`

## Demo Data

The backend ships with a realistic demo dataset for product walkthroughs and analytics validation.

Dataset highlights:

- users across `admin`, `fraud_analyst`, `investigator`, and `viewer`
- customers, wallet accounts, and device profiles
- normal and suspicious transaction activity
- alerts with open, escalated, under-review, confirmed-fraud, and false-positive outcomes
- linked investigation cases with notes and timelines
- notification events, blacklist entries, refresh sessions, and audit logs

Useful commands:

- `python scripts/seed_demo_data.py --reset`
- `python scripts/seed_demo_data.py --summary-only`
- `python scripts/seed_demo_data.py --summary-only --json`

Seeded login accounts:

- `admin@helix.example.com` / `ChangeMe123!`
- `analyst@helix.example.com` / `ChangeMe123!`
- `investigator@helix.example.com` / `ChangeMe123!`
- `viewer@helix.example.com` / `ChangeMe123!`

## Testing

Run the backend suite:

```bash
pytest -q
```

Coverage areas include:

- auth flows and RBAC
- transaction ingestion and idempotency
- fraud rules and scoring
- alert lifecycle
- case management
- reporting APIs
- notifications
- audit logging

Testing strategy details: [tests/README.md](/home/hackloi/Videos/pentesting/mobile-money-fraud-monitoring-system/backend/tests/README.md)

## Configuration

Configuration is environment-driven through the root `.env` file. Important settings include:

- `DATABASE_URL`
- `REDIS_URL`
- `CELERY_BROKER_URL`
- `CELERY_RESULT_BACKEND`
- `JWT_ACCESS_SECRET`
- `JWT_REFRESH_SECRET`
- `DEFAULT_ALERT_THRESHOLD`
- `NOTIFICATION_EMAIL_PROVIDER`
- `NOTIFICATION_SMS_PROVIDER`

Never commit production secrets into the repository.

## Operational Notes

- Alembic is scaffolded for migration history, while local bootstrap remains the default initialization path
- audit logging and risk-score history are designed to be append-oriented
- notification providers are mock adapters by default and safe for local demos
- fraud rules can be configured from database-backed settings and rule records

## Further Reading

- architecture overview: [../docs/architecture.md](/home/hackloi/Videos/pentesting/mobile-money-fraud-monitoring-system/docs/architecture.md)
- fraud detection design: [../docs/fraud-detection-design.md](/home/hackloi/Videos/pentesting/mobile-money-fraud-monitoring-system/docs/fraud-detection-design.md)
- API examples: [../docs/api-usage-examples.md](/home/hackloi/Videos/pentesting/mobile-money-fraud-monitoring-system/docs/api-usage-examples.md)
- security considerations: [../docs/security-considerations.md](/home/hackloi/Videos/pentesting/mobile-money-fraud-monitoring-system/docs/security-considerations.md)

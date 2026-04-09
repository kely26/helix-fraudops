# Project Freeze

## Project
Mobile Money Fraud Monitoring System  
Freeze baseline: MVP demo candidate  
Date: 2026-04-09

## Finalized MVP Scope

The MVP is frozen around a credible end-to-end fraud operations workflow:

- JWT authentication with RBAC for `admin`, `fraud_analyst`, `investigator`, and `viewer`
- transaction ingestion for single and bulk events with validation and deduplication
- deterministic fraud rules engine with explainable scoring
- automatic alert creation, assignment, escalation, closure, and timeline history
- investigation case management with linked alerts, linked transactions, notes, and status workflow
- audit logging for security-sensitive and operational actions
- dashboard analytics, fraud trends, risky entities, and heatmap datasets
- mock notification dispatch via email and SMS provider abstractions
- analyst-facing frontend for dashboard, alerts, cases, transactions, analytics, admin, and Intelligence Lab
- demo seed data with realistic fraud scenarios

## Completed Modules

- `auth` and `users`
- `customers`, `accounts`, and `devices`
- `transactions` ingestion and explorer APIs
- `fraud` rules engine, scoring, simulation, and ring analysis
- `alerts` management and lifecycle
- `cases` investigation workflow
- `reports` and analytics APIs
- `audit` logging and admin query surface
- `notifications` with mock adapters
- `worker` background jobs with Celery and Redis
- `frontend` analyst/admin console
- `docker` and local development stack
- `docs` and demo walkthrough

## Deferred Modules

The following are intentionally out of MVP scope:

- real email/SMS provider integrations
- production ML model serving and model management
- full multi-tenant isolation and tenant-aware RBAC
- SSO, OIDC, SCIM, and enterprise identity federation
- evidence file management and document storage
- approval workflows for rule and threshold changes
- event bus / pub-sub architecture for horizontally scaled realtime delivery
- warehouse-backed analytics and historical reporting pipeline

## Demo-Critical Path

The MVP demo should be treated as successful if the following path works cleanly:

1. login as analyst
2. open dashboard and explain risk posture
3. open Intelligence Lab and show live alerts, fraud graph, and rule simulator
4. open a critical alert and explain why it fired
5. pivot into the linked investigation case
6. inspect supporting transactions and device/geolocation evidence
7. show admin rules, thresholds, and audit visibility

## Technical Debt

- recent model additions need formal Alembic migrations, not just runtime metadata sync
- login hardening is incomplete: lockout, adaptive throttling, and response normalization need tightening
- cookie-authenticated frontend routes need CSRF protection
- transaction explorer filtering is not fully server-side yet
- analytics queries will need read-model optimization at larger volumes
- frontend automated coverage is still light compared with backend coverage
- realtime alert streaming uses snapshot polling rather than a pub-sub backbone

## V2 Features

- real provider delivery integrations with delivery webhooks
- analyst rule simulator persistence and scenario library
- tenant-aware architecture with tenant scoping and isolation
- fraud ring investigation workspace with saved graphs and case export
- richer device fingerprint risk engine with behavioral trust decay
- executive PDF export and scheduled report distribution
- approval workflows, change control, and compliance attestations
- model feedback loop for analyst dispositions and supervised learning

## Release Blockers

The project should not be called production-ready until these are resolved:

- create and validate Alembic migrations for the current schema
- implement CSRF protection for frontend API routes
- add login throttling and account lockout controls
- separate dev and prod deployment profiles cleanly
- complete at least one end-to-end browser test for the primary analyst flow
- define backup, restore, and migration rollback procedures

## Freeze Decision

This repository is ready to present as a serious MVP and technical portfolio project.  
It is not yet ready for production release without the blockers above.

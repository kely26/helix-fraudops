# Architecture Overview

## System Summary

Helix FraudOps is a production-minded Mobile Money Fraud Monitoring System designed as a modular monolith with clear seams for future service extraction. It supports ingestion, fraud decisioning, alert triage, investigation, analytics, auditability, and administrative control.

The architecture intentionally favors:

- explicit domain boundaries
- clean transport-to-service layering
- secure defaults
- operational observability
- deterministic behavior for fraud decisions
- an easy path toward future microservice decomposition

## High-Level Architecture

```text
Users
  |
  v
Next.js Web Application
  |
  v
FastAPI Backend
  |
  +--------------------+--------------------+
  |                    |                    |
  v                    v                    v
PostgreSQL         Redis                Celery
system of record   cache/broker         async workers + schedules
```

## Runtime Components

### Frontend

- Next.js App Router UI
- protected routes and session-aware layouts
- browser and server service layers
- analyst workspaces for dashboard, alerts, cases, transactions, analytics, and admin

### Backend

- FastAPI versioned REST API
- module-oriented domain services
- shared security, logging, middleware, and exception handling
- background job producers and worker consumers

### Data Layer

- PostgreSQL stores transactions, risk scores, alerts, cases, notes, audit logs, settings, and user/security state
- Redis supports broker queues, result backend duties, and future cache/idempotency patterns

### Background Processing

- Celery workers evaluate fraud in bulk, dispatch notifications, generate reports, recompute risk, and issue stale-case reminders
- Celery Beat schedules periodic operational jobs

## Backend Module Map

- `auth`: login, refresh, logout, JWT handling, refresh sessions
- `users`: staff users, roles, permissions, RBAC seeding
- `customers`: customer master data and KYC posture
- `accounts`: wallet metadata and account-level context
- `devices`: device trust posture and activity context
- `transactions`: ingestion, deduplication, and transaction retrieval
- `fraud`: rules engine, scoring strategy, risk history, alert threshold decisions
- `alerts`: alert lifecycle, assignment, escalation, closure, and timeline
- `cases`: investigations, notes, related evidence, status workflow, timeline
- `reports`: dashboard analytics, trends, heatmaps, and generated reports
- `notifications`: template rendering, provider abstraction, and delivery tracking
- `audit`: immutable audit ledger and admin query surface
- `admin`: system settings, fraud rule management, health posture, and operational controls

## Frontend Module Map

- `src/app/`: route structure, layouts, loading states, error boundaries, and BFF endpoints
- `src/components/layout/`: shell, navigation, topbar, and workspace framing
- `src/components/dashboard/`: KPI cards, filters, charts, and widgets
- `src/components/alerts/`: queue, detail drawer, filters, timeline, actions
- `src/components/cases/`: case desk, detail workspace, notes, linked evidence
- `src/components/transactions/`: explorer table, filters, and detail panel
- `src/components/admin/`: settings forms, audit viewer, rules and health surfaces
- `src/services/`: authenticated backend access for server and browser contexts
- `src/hooks/`: reusable API data hooks

## Request Flow

1. A user signs in through the frontend login page.
2. The frontend session route exchanges credentials with `/api/v1/auth/login`.
3. The backend authenticates the user, issues access and refresh tokens, records audit activity, and returns token material.
4. The frontend stores session cookies and routes the user into the protected workspace.
5. Workspace pages call backend APIs through the server/browser service layer.
6. The backend authorizes each request with roles and permissions, applies validation, and executes module services.
7. Database writes and background job dispatch occur inside the service layer.

## Fraud Evaluation Flow

1. A transaction enters through single or bulk ingestion.
2. The backend validates, normalizes, and deduplicates the event by external transaction ID.
3. Fraud evaluation loads transaction, account, customer, device, and recent history context.
4. Built-in rules plus database-configured custom threshold rules are evaluated.
5. The scoring layer blends rule outcomes and anomaly heuristics into a deterministic `0..100` risk score.
6. Risk history is persisted.
7. If the alert threshold is crossed, an alert is created or updated.
8. Analysts and investigators continue the workflow through the alerts and cases modules.

## Data Model Overview

Core entities:

- users, roles, permissions
- customers and wallet accounts
- devices
- transactions and transaction locations
- fraud rules and risk scores
- alerts and alert events
- cases, case notes, case events, case-transaction links
- notification events
- blacklist entries
- audit logs
- system settings and refresh sessions

## Security Architecture

- JWT access and refresh tokens
- Argon2-backed password hashing with secure fallbacks
- RBAC and permission-based dependencies
- structured logging with request correlation
- audit logging for privileged and sensitive actions
- security headers and exception-safe middleware
- environment-driven secret injection

See [security-considerations.md](/home/hackloi/Videos/pentesting/mobile-money-fraud-monitoring-system/docs/security-considerations.md) for the security note.

## Deployment Shape

Local development uses Docker Compose with:

- `postgres`
- `redis`
- `backend`
- `celery-worker`
- `celery-beat`
- `frontend`
- optional `migrate`
- optional `bootstrap`

The runtime model is intentionally compatible with later Kubernetes or ECS deployment by separating the web UI, API, and worker roles.

## Why Modular Monolith First

Fraud systems benefit from consistency, traceability, and deterministic behavior. Starting as a modular monolith keeps transaction, scoring, alert, and case workflows easy to reason about while preserving the ability to split later into services such as:

- transaction ingestion
- fraud decisioning
- alert/case management
- reporting/analytics
- identity/access

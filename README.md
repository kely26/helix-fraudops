<p align="center">
  <img src="docs/media/helix-fraudops-logo.svg" alt="Helix FraudOps logo" width="96" />
</p>

<h1 align="center">Helix FraudOps</h1>

<p align="center">
  A premium fraud monitoring and investigation platform for mobile money operations.
</p>

<p align="center">
  FastAPI + PostgreSQL + Redis + Celery + Next.js + Desktop Launcher
</p>

Helix FraudOps is a production-minded Mobile Money Fraud Monitoring System built for fraud operations teams that need to ingest high-volume transaction activity, score suspicious behavior, triage alerts, investigate cases, and demonstrate clear operational control.

The platform is implemented as a modular monolith with clean service boundaries, enterprise-oriented security defaults, and a workflow-first frontend designed for analysts, investigators, and administrators.

## Screenshots

<p align="center">
  <img src="docs/media/analytics-dashboard.png" alt="Helix FraudOps analytics dashboard" width="900" />
</p>

<p align="center">
  <img src="docs/media/transaction-risk-panel.png" alt="Helix FraudOps transaction risk panel" width="900" />
</p>

<p align="center">
  <img src="docs/media/desktop-login.png" alt="Helix FraudOps desktop login" width="900" />
</p>

## Why This Project Exists

Mobile money platforms operate in a threat environment defined by account takeover, beneficiary concentration, mule-wallet behavior, rapid transfer bursts, SIM swap abuse, device compromise, and cross-border fraud patterns. Helix FraudOps is designed to make those signals visible, explainable, and actionable.

This repository packages the core operating model into one deployable stack:

- `FastAPI` backend with explicit bounded contexts
- `PostgreSQL` system of record
- `Redis` caching and Celery coordination
- `Celery` background processing for fraud operations workflows
- `Next.js` frontend for analyst and admin workspaces
- `Docker Compose` for local development
- seeded demo data for realistic walkthroughs

## Product Capabilities

- transaction ingestion for single-event and bulk fintech or telecom feeds
- deterministic fraud rules engine with ML-ready risk score blending
- alert generation, assignment, escalation, closure, and event timeline
- investigation case management with notes, related evidence, and status workflow
- analytics endpoints for dashboards, trends, heatmaps, risky entities, and response metrics
- audit logging for security-sensitive and operational actions
- admin controls for fraud rules, thresholds, notifications, and system posture
- Intelligence Lab with real-time alert streaming, fraud ring graph analysis, device posture analysis, and analyst rule simulation
- role-based access control across `admin`, `fraud_analyst`, `investigator`, and `viewer`

## Architecture At A Glance

```text
Analysts / Admins
        |
        v
 Next.js App Router UI
        |
        v
 FastAPI Modular Monolith
        |
   +----+---------------------------+
   |                                |
   v                                v
PostgreSQL                    Redis + Celery
system of record              async jobs / cache / coordination
```

Key domain modules:

- `auth`
- `users`
- `customers`
- `accounts`
- `transactions`
- `fraud`
- `alerts`
- `cases`
- `reports`
- `audit`
- `admin`
- `notifications`

See [docs/architecture.md](docs/architecture.md) for the full architecture narrative.

## Repository Layout

- `backend/` FastAPI application, worker jobs, migrations scaffold, tests, and seed scripts
- `frontend/` Next.js App Router application, analyst workspaces, admin screens, and typed service layer
- `infra/` Dockerfiles and local deployment configuration
- `docs/` architecture, fraud design notes, API examples, security guidance, and demo walkthroughs

## Standout Demo Features

- real-time alert pulse over WebSockets for live queue awareness
- fraud ring explorer that surfaces wallet, customer, device, transaction, and alert relationships
- analyst rule simulator with explainable scoring breakdowns
- device fingerprint posture panel for takeover and mule-device storytelling
- SOC-style dashboard, investigations, and admin surfaces designed for operational demos

## Installation

### Linux Desktop App

Helix ships with a Linux-friendly desktop launcher so it can open like a local application instead of a browser-only stack.

```bash
cd desktop
npm install
npm run install:linux
~/.local/bin/helix-fraudops
```

You can also launch it from your desktop application menu as `Helix FraudOps`.

### Linux / macOS / Windows Developer Setup

If you want to run the platform as a web stack instead of the desktop launcher:

```bash
cp .env.example .env
```

Backend:

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -e '.[dev]'
python -m app.db.bootstrap
python scripts/seed_demo_data.py --reset
uvicorn app.main:app --reload
```

Frontend:

```bash
cd frontend
npm install
npm run dev
```

Optional background jobs:

```bash
cd backend
source .venv/bin/activate
celery -A app.worker.celery_app.celery_app worker --loglevel=INFO -Q transactions,notifications,reports,risk,cases,default
celery -A app.worker.celery_app.celery_app beat --loglevel=INFO
```

Open:

- `http://localhost:3000/login`
- `http://localhost:8000/docs`

## Quick Start

### Option 1: Docker Compose

1. Copy the environment template:
   `cp .env.example .env`
2. Start infrastructure:
   `docker compose up -d postgres redis`
3. Run schema bootstrap:
   `docker compose --profile ops run --rm migrate`
   `docker compose --profile ops run --rm bootstrap`
4. Start the application stack:
   `docker compose up --build backend celery-worker celery-beat frontend`
5. Open:
   - frontend: `http://localhost:3000/login`
   - backend docs: `http://localhost:8000/docs`

### Option 2: Run Services Natively

- backend setup: [backend/README.md](backend/README.md)
- frontend setup: [frontend/README.md](frontend/README.md)
- local platform guide: [docs/local-development.md](docs/local-development.md)

### Option 3: Desktop Launcher

If you want Helix to open like a local application instead of a browser-first stack, use the Electron launcher in [desktop/README.md](desktop/README.md).

## Demo Credentials

Local seed data includes:

- `admin@helix.example.com` / `ChangeMe123!`
- `analyst@helix.example.com` / `ChangeMe123!`
- `investigator@helix.example.com` / `ChangeMe123!`
- `viewer@helix.example.com` / `ChangeMe123!`

These credentials are for local demo use only. Rotate or replace them immediately outside development.

## Demo Dataset

The seeded dataset is designed to make the product feel alive during demos and tests. It includes:

- 9 users across all supported roles
- 20 customers and 20 wallet accounts
- 28 devices with trusted, suspicious, and compromised profiles
- 50 transactions across normal and suspicious operating patterns
- 8 fraud alerts with mixed severities and statuses
- 7 linked investigation cases with notes and evidence timelines
- audit logs, notification events, blacklist entries, and refresh sessions

Seeded fraud scenarios include:

- cross-border wallet takeover and rapid fan-out
- first-time high-value cash-out after recent SIM replacement
- new-device high-value spike
- beneficiary concentration / mule aggregation pattern
- structured round-number burst that resolves as a false positive
- wallet fan-out laundering burst
- cross-border device handoff and transaction spike

Refresh or inspect the demo dataset with:

- `cd backend && python scripts/seed_demo_data.py --reset`
- `cd backend && python scripts/seed_demo_data.py --summary-only`
- `cd backend && python scripts/seed_demo_data.py --summary-only --json`

## Documentation Guide

- architecture overview: [docs/architecture.md](docs/architecture.md)
- fraud detection design: [docs/fraud-detection-design.md](docs/fraud-detection-design.md)
- API examples: [docs/api-usage-examples.md](docs/api-usage-examples.md)
- local development: [docs/local-development.md](docs/local-development.md)
- security considerations: [docs/security-considerations.md](docs/security-considerations.md)
- demo walkthrough: [docs/demo-walkthrough.md](docs/demo-walkthrough.md)

## Engineering Notes

- the backend favors explicit services and domain separation over framework shortcuts
- the frontend uses App Router, typed service modules, protected routes, and analyst-focused UX patterns
- the current architecture is intentionally ready for future service extraction without forcing premature microservices
- the repository includes strong test coverage for authentication, ingestion, fraud scoring, alerts, cases, reporting, notifications, and audit behavior

## Verification

Recent local verification:

- `cd backend && pytest -q`
- `cd frontend && npm test`
- `cd frontend && npm run build`

## License / Use

This repository is a reference implementation for enterprise fraud operations workflows. Review legal, compliance, privacy, and security obligations before adapting it for real production use.

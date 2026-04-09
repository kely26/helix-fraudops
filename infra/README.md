# Container & Compose Notes

## Local services

- `postgres`: primary relational store
- `redis`: cache and Celery broker/result backend
- `backend`: FastAPI API with reload enabled for local development
- `celery-worker`: async jobs for scoring, notifications, reports, risk recomputation, and reminders
- `celery-beat`: periodic scheduler for recurring jobs
- `frontend`: Next.js development server with live reload

## Local startup

1. Copy `.env.example` to `.env`.
2. Start the infrastructure and application stack:
   `docker compose up --build`

## Schema bootstrap and migrations

This repository currently includes Alembic scaffolding plus a bootstrap utility that creates tables and seed data for local development.

- Apply migrations when revision history exists:
  `docker compose --profile ops run --rm migrate`
- Initialize schema and local seed data:
  `docker compose --profile ops run --rm bootstrap`

Recommended local flow:

1. `docker compose up -d postgres redis`
2. `docker compose --profile ops run --rm migrate`
3. `docker compose --profile ops run --rm bootstrap`
4. `docker compose up backend celery-worker celery-beat frontend`

If no Alembic revisions exist yet, the `migrate` step is effectively a no-op and `bootstrap` remains the authoritative local initialization step.

## Volumes

- `postgres_data`: durable PostgreSQL state
- `redis_data`: durable Redis append-only data
- `frontend_node_modules`: isolates container dependencies from the host
- `frontend_next`: preserves Next.js build cache across restarts

## Notes

- Backend and frontend source trees are mounted into the containers for live local development.
- Runtime secrets and service addresses come from `.env`.
- The backend image supports both `development` and `production` targets, and the frontend image supports `development`, `builder`, and `production` stages.

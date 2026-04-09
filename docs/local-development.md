# Local Development Guide

## Prerequisites

- Python 3.12
- Node.js 20+
- Docker and Docker Compose
- PostgreSQL and Redis if running services natively

## Environment Setup

1. Copy the template:
   `cp .env.example .env`
2. Review and adjust secrets and connection details.

Important settings:

- `DATABASE_URL`
- `REDIS_URL`
- `CELERY_BROKER_URL`
- `CELERY_RESULT_BACKEND`
- `JWT_ACCESS_SECRET`
- `JWT_REFRESH_SECRET`
- `BACKEND_INTERNAL_URL`
- `NEXT_PUBLIC_API_BASE_URL`

## Recommended Local Flow

### Run With Docker Compose

1. Start infrastructure:
   `docker compose up -d postgres redis`
2. Apply migrations scaffold if present:
   `docker compose --profile ops run --rm migrate`
3. Bootstrap schema and seed data:
   `docker compose --profile ops run --rm bootstrap`
4. Start the app stack:
   `docker compose up --build backend celery-worker celery-beat frontend`

Endpoints:

- frontend: `http://localhost:3000/login`
- backend API docs: `http://localhost:8000/docs`

### Run Backend Natively

```bash
cd backend
python3 -m venv .venv
. .venv/bin/activate
pip install -e .[dev]
python -m app.db.bootstrap
python scripts/seed_demo_data.py --reset
uvicorn app.main:app --reload
```

In another terminal:

```bash
cd backend
. .venv/bin/activate
celery -A app.worker.celery_app.celery_app worker \
  --loglevel=INFO \
  -Q transactions,notifications,reports,risk,cases,default
```

Optional beat process:

```bash
cd backend
. .venv/bin/activate
celery -A app.worker.celery_app.celery_app beat --loglevel=INFO
```

### Run Frontend Natively

```bash
cd frontend
npm install
npm run dev
```

## Demo Data Workflow

Reset and reseed the platform:

```bash
cd backend
python scripts/seed_demo_data.py --reset
```

Inspect the seeded dataset:

```bash
python scripts/seed_demo_data.py --summary-only
python scripts/seed_demo_data.py --summary-only --json
```

## Test Commands

Backend:

```bash
cd backend
pytest -q
```

Frontend:

```bash
cd frontend
npm test
npm run build
```

## Troubleshooting

### The frontend loads but login fails

- verify the backend is reachable at `http://localhost:8000`
- confirm `BACKEND_INTERNAL_URL` and `NEXT_PUBLIC_API_BASE_URL`
- ensure JWT secrets are set in `.env`

### Seed script fails

- confirm the database is reachable
- verify `DATABASE_URL`
- use `python scripts/seed_demo_data.py --reset` after clearing stale local state

### Worker jobs are not running

- check Redis availability
- confirm queue names in `.env`
- verify the Celery worker is subscribed to `transactions,notifications,reports,risk,cases,default`

### API docs do not load

- verify the backend process is listening on port `8000`
- open `/api/v1/health`

## Recommended Development Rhythm

1. run the backend
2. run Redis and the Celery worker
3. run the frontend
4. refresh demo data when you need a clean product walkthrough
5. keep `pytest -q` and `npm run build` as your final local quality gates

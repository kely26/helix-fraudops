# Backend Scripts

Operational and developer convenience scripts live here.

Recommended initial scripts:

- `seed_demo_data.py` to reset, seed, and summarize the local demo dataset
- `create_admin.py` to provision a local admin user
- `run_worker.sh` to start Celery locally

`create_admin.py` reads defaults from environment-backed settings:

- `SEED_ADMIN_EMAIL`
- `SEED_ADMIN_FULL_NAME`
- `SEED_ADMIN_PASSWORD`

Demo seeding examples:

- `python scripts/seed_demo_data.py --reset`
- `python scripts/seed_demo_data.py --summary-only`
- `python scripts/seed_demo_data.py --summary-only --json`

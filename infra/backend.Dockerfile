FROM python:3.12-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

RUN apt-get update && \
    apt-get install -y --no-install-recommends build-essential curl && \
    rm -rf /var/lib/apt/lists/*

FROM base AS dependencies

COPY backend/pyproject.toml /app/pyproject.toml
COPY backend/alembic.ini /app/alembic.ini
COPY backend/README.md /app/README.md
COPY backend/app /app/app
COPY backend/migrations /app/migrations
COPY backend/scripts /app/scripts

RUN pip install --upgrade pip && \
    pip install -e .[dev]

EXPOSE 8000

FROM dependencies AS development

COPY backend/tests /app/tests

ENV PYTHONPATH=/app

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload", "--reload-dir", "/app/app"]

FROM base AS production

COPY backend/pyproject.toml /app/pyproject.toml
COPY backend/alembic.ini /app/alembic.ini
COPY backend/README.md /app/README.md
COPY backend/app /app/app
COPY backend/migrations /app/migrations
COPY backend/scripts /app/scripts

RUN pip install --upgrade pip && \
    pip install -e .

ENV PYTHONPATH=/app

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]

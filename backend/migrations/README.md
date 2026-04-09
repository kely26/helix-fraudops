# Alembic Migrations

This directory contains migration configuration and revision history.

## Intended workflow

1. Update SQLAlchemy models.
2. Generate a revision.
3. Review the migration before applying it.
4. Apply the migration in CI/CD before shifting traffic.

This scaffold intentionally includes only the baseline files and an empty
`versions/` directory so migration history can start cleanly.


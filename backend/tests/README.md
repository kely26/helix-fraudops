# Backend Testing Strategy

## Goals

- keep fraud decisioning deterministic and explainable
- protect critical operator workflows such as login, ingestion, alerting, and case handling
- make failures easy to localize by testing at the right layer
- keep fixtures realistic enough to reflect telecom and fintech operating conditions

## Test Pyramid

- `tests/domain`
  Domain-level fraud and scoring checks. These validate rules, scoring, and other business logic close to the model layer.
- `tests/unit`
  Service-level tests for focused orchestration such as ingestion idempotency and alert creation.
- `tests/api`
  FastAPI route tests using `TestClient` for auth, validation, authorization, and contract behavior.
- `tests/integration`
  Multi-step workflow tests that span several modules, such as ingesting a transaction and opening a case from the resulting alert.

## Fixture Strategy

- `tests/conftest.py`
  Resets the database per test, seeds realistic baseline data, and exposes shared fixtures such as `client`, `db_session`, and authenticated headers.
- `tests/fixtures/builders.py`
  Central place for seeded lookups and realistic builders so tests do not duplicate wallet lookups or risky transaction setup.
- Seed data should remain production-shaped:
  use real providers, currencies, MSISDN-style identifiers, cross-border geographies, and investigator roles.

## Coverage Priorities

- authentication and RBAC
- transaction ingestion validation and idempotency
- fraud rules and scoring explainability
- alert creation and lifecycle handling
- case management and audit logging
- background jobs and notifications
- analytics and reporting contracts

## Local Commands

- Run the full backend suite:
  `pytest -q`
- Run only domain and unit tests:
  `pytest tests/domain tests/unit -q`
- Run only API and workflow coverage:
  `pytest tests/api tests/integration -q`

## Maintenance Rules

- prefer fixtures and builders over inline setup when the same domain pattern appears in more than one test
- keep assertions focused on observable behavior and fraud outcomes, not internal implementation details
- use API tests for request/response contracts and service tests for orchestration rules
- when a new fraud rule is added, add at least one direct domain test and one workflow test that proves the rule can surface an alert

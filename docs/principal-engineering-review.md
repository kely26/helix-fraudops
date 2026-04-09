# Principal Engineering And Security Review

Date: 2026-04-09

## Scope

This review covers the current backend, frontend, container, and operational scaffolding for the Mobile Money Fraud Monitoring System. The goal is to evaluate the project as a production-bound enterprise platform rather than a demo-only prototype.

## Findings

### Critical

1. Authentication behavior leaks account state and does not enforce login lockout.
   Evidence:
   - [backend/app/modules/auth/service.py](/home/hackloi/Videos/pentesting/mobile-money-fraud-monitoring-system/backend/app/modules/auth/service.py#L90) returns `invalid_credentials` for unknown users but `user_inactive` for inactive accounts at [backend/app/modules/auth/service.py](/home/hackloi/Videos/pentesting/mobile-money-fraud-monitoring-system/backend/app/modules/auth/service.py#L106).
   - Failed login attempts are incremented at [backend/app/modules/auth/service.py](/home/hackloi/Videos/pentesting/mobile-money-fraud-monitoring-system/backend/app/modules/auth/service.py#L123) but no threshold check or temporary lockout is enforced afterward.
   Impact:
   - Enables account enumeration.
   - Leaves the platform vulnerable to password spraying and brute-force attempts against known users.

2. Cookie-authenticated frontend proxy routes accept mutating requests without explicit CSRF/origin protection.
   Evidence:
   - Session cookies are set with `SameSite=Lax` in [frontend/src/app/api/session/login/route.ts](/home/hackloi/Videos/pentesting/mobile-money-fraud-monitoring-system/frontend/src/app/api/session/login/route.ts#L27).
   - The generic proxy forwards `POST`, `PATCH`, `PUT`, and `DELETE` to the backend in [frontend/src/app/api/monitoring/[...path]/route.ts](/home/hackloi/Videos/pentesting/mobile-money-fraud-monitoring-system/frontend/src/app/api/monitoring/[...path]/route.ts#L122).
   - I did not find any `Origin`, `Referer`, or CSRF token validation in that route.
   Impact:
   - Any browser-authenticated workflow using the BFF proxy is exposed to CSRF-style abuse if a victim browser can be induced to call these endpoints.

### High

1. Production hardening is incomplete for both runtime and images.
   Evidence:
   - API docs are always enabled in [backend/app/main.py](/home/hackloi/Videos/pentesting/mobile-money-fraud-monitoring-system/backend/app/main.py#L13).
   - CORS is permissive with `allow_credentials=True`, `allow_methods=["*"]`, and `allow_headers=["*"]` in [backend/app/main.py](/home/hackloi/Videos/pentesting/mobile-money-fraud-monitoring-system/backend/app/main.py#L19).
   - The backend production image still installs dev dependencies and copies tests in [infra/backend.Dockerfile](/home/hackloi/Videos/pentesting/mobile-money-fraud-monitoring-system/infra/backend.Dockerfile#L14).
   - The shipped compose stack runs dev servers with reload mounted from the host in [docker-compose.yml](/home/hackloi/Videos/pentesting/mobile-money-fraud-monitoring-system/docker-compose.yml#L35) and [docker-compose.yml](/home/hackloi/Videos/pentesting/mobile-money-fraud-monitoring-system/docker-compose.yml#L117).
   Impact:
   - Larger attack surface, weaker production hygiene, and elevated risk of accidental dev-style deployment.

2. Bulk ingestion is not actually designed as a scalable batch path.
   Evidence:
   - `bulk_ingest_transactions` loops over each record and calls single-ingest per item in [backend/app/modules/transactions/service.py](/home/hackloi/Videos/pentesting/mobile-money-fraud-monitoring-system/backend/app/modules/transactions/service.py#L174).
   - Single-ingest commits immediately in [backend/app/modules/transactions/service.py](/home/hackloi/Videos/pentesting/mobile-money-fraud-monitoring-system/backend/app/modules/transactions/service.py#L152).
   Impact:
   - High write amplification.
   - Poor throughput.
   - Inconsistent partial-success semantics at larger batch sizes.
   - Harder recovery and retry behavior under sustained telecom-grade ingestion.

3. The transactions explorer gives analysts a partial view of the dataset.
   Evidence:
   - The page fetches only the first 100 rows in [frontend/src/components/transactions/transactions-workspace.tsx](/home/hackloi/Videos/pentesting/mobile-money-fraud-monitoring-system/frontend/src/components/transactions/transactions-workspace.tsx#L32).
   - Search, provider, channel, date, risk, and amount filters are applied client-side in [frontend/src/components/transactions/transactions-workspace.tsx](/home/hackloi/Videos/pentesting/mobile-money-fraud-monitoring-system/frontend/src/components/transactions/transactions-workspace.tsx#L63).
   Impact:
   - Investigators are not searching the full transaction corpus.
   - Results can be misleading during incident response and demos.

4. Frontend security headers are largely absent at the app layer.
   Evidence:
   - [frontend/next.config.mjs](/home/hackloi/Videos/pentesting/mobile-money-fraud-monitoring-system/frontend/next.config.mjs#L1) is effectively empty, so there is no Content Security Policy, HSTS, frame-ancestors policy, or related header posture from Next.js.
   Impact:
   - Weak browser-side defense-in-depth for an application that handles sensitive fraud operations data.

### Medium

1. Analytics queries will become a bottleneck on OLTP tables.
   Evidence:
   - The dashboard builds a scoped transaction subquery in [backend/app/modules/reports/service.py](/home/hackloi/Videos/pentesting/mobile-money-fraud-monitoring-system/backend/app/modules/reports/service.py#L103) and then executes many separate aggregate queries over it from [backend/app/modules/reports/service.py](/home/hackloi/Videos/pentesting/mobile-money-fraud-monitoring-system/backend/app/modules/reports/service.py#L140) through [backend/app/modules/reports/service.py](/home/hackloi/Videos/pentesting/mobile-money-fraud-monitoring-system/backend/app/modules/reports/service.py#L415).
   Impact:
   - Dashboard latency will rise sharply as transaction and alert volume grows.
   - The reporting API will compete with ingestion and triage workloads on the primary database.

2. Request hardening is still incomplete on the backend edge.
   Evidence:
   - Current middleware sets a few useful headers, but there is no Trusted Host enforcement, no request body size control, no explicit CSP, and no rate limiting in [backend/app/core/middleware.py](/home/hackloi/Videos/pentesting/mobile-money-fraud-monitoring-system/backend/app/core/middleware.py#L14).
   - The authentication middleware is still a placeholder in [backend/app/core/middleware.py](/home/hackloi/Videos/pentesting/mobile-money-fraud-monitoring-system/backend/app/core/middleware.py#L42).
   Impact:
   - Higher exposure to abuse, misrouting, and resource exhaustion.

3. Access tokens are only expiration-based and not revocation-aware.
   Evidence:
   - Current user resolution trusts any valid access JWT and only reloads the current database user in [backend/app/core/dependencies.py](/home/hackloi/Videos/pentesting/mobile-money-fraud-monitoring-system/backend/app/core/dependencies.py#L18).
   Impact:
   - A compromised access token remains usable until expiry.
   - Immediate incident-response revocation is limited to refresh sessions and user deactivation.

4. Admin configuration UX is brittle for dangerous changes.
   Evidence:
   - Fraud rule config and system settings are edited as raw JSON and parsed with `JSON.parse` in [frontend/src/components/admin/admin-workspace.tsx](/home/hackloi/Videos/pentesting/mobile-money-fraud-monitoring-system/frontend/src/components/admin/admin-workspace.tsx#L146) and [frontend/src/components/admin/admin-workspace.tsx](/home/hackloi/Videos/pentesting/mobile-money-fraud-monitoring-system/frontend/src/components/admin/admin-workspace.tsx#L178).
   Impact:
   - High chance of operator error.
   - No guardrails, schema help, diff preview, or approval workflow for high-risk configuration changes.

5. The frontend query/data layer is too thin for a large operations console.
   Evidence:
   - Custom query handling in [frontend/src/hooks/use-api-query.ts](/home/hackloi/Videos/pentesting/mobile-money-fraud-monitoring-system/frontend/src/hooks/use-api-query.ts#L11) lacks cancellation primitives beyond a flag, cache policy, deduplication, invalidation strategy, and retry/backoff behavior.
   Impact:
   - Harder to scale page complexity.
   - More room for stale data, race conditions, and duplicated state-management code.

6. Alert references are not operator-friendly.
   Evidence:
   - Search is driven by internal IDs in [frontend/src/components/alerts/alerts-workspace.tsx](/home/hackloi/Videos/pentesting/mobile-money-fraud-monitoring-system/frontend/src/components/alerts/alerts-workspace.tsx#L69).
   - The table displays truncated internal UUIDs instead of business identifiers in [frontend/src/components/alerts/alerts-workspace.tsx](/home/hackloi/Videos/pentesting/mobile-money-fraud-monitoring-system/frontend/src/components/alerts/alerts-workspace.tsx#L272).
   Impact:
   - Slower analyst workflow.
   - Lower trust and realism for a real fraud-operations environment.

### Low

1. Default secrets and connection strings are still present in code, even if gated for non-production.
   Evidence:
   - Defaults exist for database and Redis URLs in [backend/app/core/config.py](/home/hackloi/Videos/pentesting/mobile-money-fraud-monitoring-system/backend/app/core/config.py#L21).
   - Default JWT placeholders exist in [backend/app/core/config.py](/home/hackloi/Videos/pentesting/mobile-money-fraud-monitoring-system/backend/app/core/config.py#L56).
   Impact:
   - Acceptable for local development, but easy to misuse in shared environments if secret management discipline slips.

2. Test coverage is backend-heavy and frontend-light.
   Evidence:
   - The backend has a substantial pytest tree under [backend/tests](/home/hackloi/Videos/pentesting/mobile-money-fraud-monitoring-system/backend/tests).
   - The frontend appears to have only one unit test in [frontend/src/lib/format.test.ts](/home/hackloi/Videos/pentesting/mobile-money-fraud-monitoring-system/frontend/src/lib/format.test.ts).
   Impact:
   - UI regressions, auth-flow regressions, and BFF/proxy integration issues are unlikely to be caught early.

## Missing Enterprise Features

- SSO or OIDC federation, plus SCIM or automated user lifecycle support.
- Dual-control or approval workflow for fraud rule and threshold changes.
- Database-backed outbox or event bus integration for durable downstream notifications and external integrations.
- Read-model or warehouse strategy for analytics.
- Dead-letter queues, replay tooling, and queue observability for Celery.
- Configuration versioning, rollback, and change review for admin settings.
- Field-level or row-level access controls for sensitive customer and case data.
- Retention policies, legal-hold support, and signed export packages for compliance workflows.
- Centralized secrets manager and runtime certificate strategy.
- Performance budgets and capacity planning for ingestion and reporting.

## Priority Improvements

### Critical

1. Make login responses uniform and enforce lockout or adaptive throttling after repeated failures.
2. Add CSRF protection to all cookie-authenticated Next.js API routes.
3. Add rate limiting for login, refresh, and high-risk mutation endpoints.

### High

1. Split dev and production container definitions cleanly and produce hardened production images.
2. Disable or gate Swagger/Redoc outside trusted environments.
3. Replace the current batch ingestion loop with true batch validation, upsert, and asynchronous scoring orchestration.
4. Move transaction explorer filtering, search, and pagination server-side.
5. Add security headers at the frontend edge, including CSP and HSTS.

### Medium

1. Introduce a reporting read model, materialized aggregates, or cache-backed dashboard query layer.
2. Add TrustedHostMiddleware, request-size limits, and a fuller security middleware posture.
3. Replace raw JSON admin editors with typed forms, validation, previews, and approval controls.
4. Adopt a stronger frontend data-fetching layer such as TanStack Query for cache and mutation management.
5. Add token revocation strategy for high-risk response scenarios.

### Low

1. Remove hardcoded development defaults from application code and rely on env templates only.
2. Improve analyst identifiers in UI surfaces by prioritizing MSISDN, masked account numbers, external transaction IDs, and human names over internal UUIDs.
3. Expand frontend automated coverage with route, workflow, and BFF integration tests.

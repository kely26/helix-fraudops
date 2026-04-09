# Fraud Detection Design Note

## Purpose

This note explains how Helix FraudOps performs fraud detection today and how the design is prepared for future model-driven decisioning.

The current implementation is intentionally deterministic for demoability, explainability, testability, and analyst trust.

## Detection Philosophy

The system is built around three ideas:

1. deterministic fraud rules should be visible and configurable
2. scoring should be explainable to analysts and auditors
3. the architecture should allow future ML score blending without rewriting the operating model

## Detection Stages

### 1. Ingestion Normalization

Transactions are accepted from fintech or telecom systems with structured fields for:

- sender
- receiver / beneficiary
- amount
- currency
- timestamp
- device
- geolocation
- provider
- channel
- external transaction ID

The ingestion layer validates the payload, deduplicates by external transaction ID, and stores a normalized transaction record.

### 2. Rule Evaluation

The fraud engine evaluates built-in and database-configured custom rules against a `FraudRuleContext`.

Built-in rules currently include:

- rapid repeated transfers
- unusual transaction amount spike
- first-time high-value transfer
- new device with high-risk transaction
- wallet fan-out behavior
- round-number suspicious pattern
- impossible travel
- risky destination concentration
- SIM swap signal placeholder

Database-driven custom threshold rules support operator-managed controls such as:

- amount-based thresholds
- same-amount burst thresholds
- beneficiary concentration thresholds

Each rule produces:

- rule code and name
- severity
- confidence
- score contribution
- evidence payload
- analyst-readable explanation

### 3. Risk Scoring

The scoring strategy combines rule outputs into a single transaction risk score from `0` to `100`.

Current characteristics:

- deterministic behavior
- configurable weights and thresholds
- contribution breakdown per signal
- ML score placeholder built into the result model
- label assignment: `low`, `medium`, `high`, `critical`

The score is persisted into risk-score history so the system maintains an append-only evaluation trail.

### 4. Alert Decisioning

If the computed score crosses the configured alert threshold, the platform creates or updates an alert.

Alert output includes:

- severity
- status
- linked transaction
- rule hits
- explanation context
- timeline of alert actions

### 5. Investigation Feedback

Alerts can be:

- assigned
- reviewed
- escalated
- closed as false positive
- closed as confirmed fraud

Case outcomes and alert dispositions form the feedback trail needed for future supervised or semi-supervised tuning.

## Why Deterministic First

Fraud platforms fail when analysts cannot explain why the system acted. Deterministic scoring creates:

- easier onboarding for fraud teams
- stable test coverage
- safer admin threshold changes
- auditable alert generation
- confidence for future ML augmentation

## ML-Ready Design

The current schema and service layer already support future ML expansion through:

- `RiskScore.score_source`
- `RiskScore.model_version`
- `RiskScore.factor_summary`
- `FraudAssessment.ml_score`
- weighted blending in the scoring service

That means a future anomaly model can be introduced as an additional score producer without changing:

- ingestion contracts
- alert workflows
- case workflows
- frontend analyst experiences

## Seeded Demo Scenarios

The seeded dataset intentionally demonstrates several high-signal stories:

- cross-border takeover with repeated same-amount transfers
- first-time high-value cash-out after recent SIM replacement
- new-device high-value spike
- beneficiary concentration around a suspicious merchant wallet
- structured round-number burst that resolves as a false positive

These scenarios give the dashboard, alerts queue, and investigation workflows believable operational shape.

## Operational Guardrails

- rules can be enabled or disabled
- thresholds are stored in the database
- scoring history is retained
- audit logs capture security-sensitive changes
- notifications are triggered through background jobs
- background recomputation supports future recalibration workflows

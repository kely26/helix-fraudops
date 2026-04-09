# API Usage Examples

This document provides example backend API calls for local development and demos.

Base URL:

- local backend: `http://localhost:8000/api/v1`

## 1. Authenticate

```bash
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "email": "analyst@helix.example.com",
    "password": "ChangeMe123!"
  }'
```

Example response:

```json
{
  "access_token": "eyJ...",
  "refresh_token": "eyJ...",
  "token_type": "bearer",
  "access_token_expires_in_minutes": 15,
  "refresh_token_expires_in_minutes": 10080,
  "role": "fraud_analyst",
  "roles": ["fraud_analyst"],
  "permissions": ["alerts.read", "alerts.write", "transactions.read"],
  "full_name": "Daniel Okello"
}
```

Export the access token:

```bash
export ACCESS_TOKEN="paste-token-here"
```

## 2. Read Current User

```bash
curl http://localhost:8000/api/v1/auth/me \
  -H "Authorization: Bearer $ACCESS_TOKEN"
```

## 3. Ingest A Single Transaction

```bash
curl -X POST http://localhost:8000/api/v1/transactions/ingest \
  -H "Authorization: Bearer $ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -H "Idempotency-Key: demo-ingest-0001" \
  -d '{
    "external_transaction_id": "DEMO-INGEST-0001",
    "transaction_type": "p2p_transfer",
    "status": "completed",
    "currency": "UGX",
    "amount": 1250000,
    "fee_amount": 500,
    "timestamp": "2026-04-09T09:15:00Z",
    "channel": "mobile_app",
    "telecom_provider": "MTN Mobile Money",
    "sender": {
      "msisdn": "+256700000101"
    },
    "receiver": {
      "msisdn": "+256700000102"
    },
    "device_id": "demo-device-9001",
    "geolocation": {
      "country_code": "UG",
      "city": "Kampala",
      "region": "Central",
      "latitude": 0.347596,
      "longitude": 32.582520,
      "source_type": "gps"
    }
  }'
```

## 4. Bulk Ingest Transactions

```bash
curl -X POST http://localhost:8000/api/v1/transactions/ingest/bulk \
  -H "Authorization: Bearer $ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "transactions": [
      {
        "external_transaction_id": "DEMO-BULK-0001",
        "transaction_type": "merchant_payment",
        "status": "completed",
        "currency": "UGX",
        "amount": 87000,
        "fee_amount": 0,
        "timestamp": "2026-04-09T09:20:00Z",
        "channel": "ussd",
        "telecom_provider": "Airtel Money",
        "sender": {"msisdn": "+256700000102"},
        "receiver": {"msisdn": "+256700000110"}
      }
    ]
  }'
```

## 5. List Transactions

```bash
curl "http://localhost:8000/api/v1/transactions?page=1&page_size=20&status=completed&min_risk_score=70" \
  -H "Authorization: Bearer $ACCESS_TOKEN"
```

## 6. Trigger Fraud Assessment

```bash
curl -X POST http://localhost:8000/api/v1/transactions/<transaction-id>/assess \
  -H "Authorization: Bearer $ACCESS_TOKEN"
```

## 7. List Alerts

```bash
curl "http://localhost:8000/api/v1/alerts?page=1&page_size=20&status=open&severity=critical" \
  -H "Authorization: Bearer $ACCESS_TOKEN"
```

## 8. Inspect Alert Detail And Timeline

```bash
curl http://localhost:8000/api/v1/alerts/<alert-id> \
  -H "Authorization: Bearer $ACCESS_TOKEN"

curl http://localhost:8000/api/v1/alerts/<alert-id>/timeline \
  -H "Authorization: Bearer $ACCESS_TOKEN"
```

## 9. Assign, Escalate, And Close An Alert

```bash
curl -X POST http://localhost:8000/api/v1/alerts/<alert-id>/assign \
  -H "Authorization: Bearer $ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "assigned_to_user_id": "investigator-user-id",
    "note": "Escalating to investigations due to cross-border activity."
  }'
```

```bash
curl -X POST http://localhost:8000/api/v1/alerts/<alert-id>/escalate \
  -H "Authorization: Bearer $ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "reason": "Device and impossible-travel signals align with account takeover.",
    "assigned_to_user_id": "investigator-user-id"
  }'
```

```bash
curl -X POST http://localhost:8000/api/v1/alerts/<alert-id>/close \
  -H "Authorization: Bearer $ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "resolution_status": "confirmed_fraud",
    "resolution_reason": "Confirmed account takeover and prevented cash-out."
  }'
```

## 10. Create A Case From An Alert

```bash
curl -X POST http://localhost:8000/api/v1/cases/from-alerts/<alert-id> \
  -H "Authorization: Bearer $ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "assigned_to_user_id": "investigator-user-id",
    "summary": "Escalated for deeper review after cross-border anomaly correlation."
  }'
```

## 11. Add A Case Note

```bash
curl -X POST http://localhost:8000/api/v1/cases/<case-id>/notes \
  -H "Authorization: Bearer $ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "note_text": "Subscriber unreachable through registered channel; wallet remains frozen.",
    "is_internal": true
  }'
```

## 12. Update Case Status

```bash
curl -X POST http://localhost:8000/api/v1/cases/<case-id>/status \
  -H "Authorization: Bearer $ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "status": "closed",
    "resolution_notes": "Case resolved after preventative controls blocked the withdrawal.",
    "note": "Closing the case after final verification."
  }'
```

## 13. Dashboard Analytics

```bash
curl "http://localhost:8000/api/v1/reports/dashboard?date_from=2026-04-01T00:00:00Z&top_n=5" \
  -H "Authorization: Bearer $ACCESS_TOKEN"
```

Additional analytics endpoints:

- `GET /reports/overview`
- `GET /reports/dashboard/trend`
- `GET /reports/dashboard/heatmap`
- `POST /reports/daily/generate`
- `GET /reports/generated/{report_id}`

## 14. Audit Log Query

```bash
curl "http://localhost:8000/api/v1/audit-logs?action=auth.login&outcome=success" \
  -H "Authorization: Bearer $ACCESS_TOKEN"
```

## Notes

- some routes require elevated roles and permissions
- refresh and logout are supported through `/auth/refresh` and `/auth/logout`
- the frontend typically talks to these APIs through its session and monitoring proxy routes rather than direct browser calls

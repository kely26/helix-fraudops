# Demo Walkthrough

This walkthrough is designed to help you present Helix FraudOps like a real enterprise fraud operations platform.

## Before The Demo

1. Seed a fresh dataset:
   `cd backend && python scripts/seed_demo_data.py --reset`
2. Start the full stack.
3. Log in as:
   - `analyst@helix.example.com` / `ChangeMe123!`
4. Keep these views ready:
   - dashboard
   - intelligence lab
   - alerts
   - case investigation page
   - transactions explorer
   - admin settings

## Storyline

The strongest demo frame is:

"Helix FraudOps ingests mobile money transactions from multiple channels, scores suspicious behavior in near real time, escalates high-risk events into analyst queues, and gives investigators the context they need to resolve cases with a clean audit trail."

## Step 1: Open The Dashboard

Start on the dashboard and explain:

- total transaction volume
- alert distribution by severity
- fraud trend line
- risky wallets and risky devices
- latest investigations

Point out that the dataset contains both normal transaction traffic and seeded fraud scenarios, so the workspace looks operational rather than synthetic.

## Step 2: Open The Intelligence Lab

Move into the Intelligence Lab before the alert queue if you want the strongest technical reveal.

Highlight:

- real-time alert pulse over WebSockets
- fraud ring graph clusters
- device posture and suspicious device concentration
- analyst rule simulator with explainable signal contribution

Suggested talk track:

"This is where the platform becomes more than a case tracker. Analysts can watch the queue move live, visualize fraud rings, and simulate how a scenario would score before changing rules in production."

## Step 3: Show A High-Signal Alert

Go to the alerts workspace and open the cross-border takeover alert tied to Sarah Nabukenya.

Call out:

- critical severity
- impossible-travel evidence
- same-amount repeated transfers
- SIM swap indicator
- compromised device fingerprint
- alert timeline showing assignment and escalation

Suggested talk track:

"This is the kind of multi-signal event we want investigators to trust immediately. The platform does not just say 'high risk'; it explains why."

## Step 4: Move Into The Investigation Case

Open the linked case for the cross-border takeover.

Highlight:

- linked transactions
- investigator notes
- case timeline
- risk summary widget
- case ownership and status

Explain that alerts and cases are separated deliberately:

- alerts are queue items
- cases are investigation containers

## Step 5: Show A Different Fraud Pattern

Open the beneficiary concentration case or the Lydia new-device spike case.

Use this moment to show that the platform handles more than one fraud archetype:

- mule aggregation / beneficiary concentration
- new-device high-value spike
- first-time high-value cash-out after SIM replacement
- structured round-number burst that resolves as a false positive

The false-positive case is especially useful because it shows the system supports disciplined operational review, not just aggressive blocking.

## Step 6: Open The Transactions Explorer

Move to the transactions page and filter by:

- high risk
- suspicious channels
- recent date window

Show:

- sender and beneficiary context
- device metadata
- geolocation data
- suspicious indicator callouts

Suggested line:

"Analysts can pivot from alerts into raw transaction evidence without leaving the workflow."

## Step 7: Show The Admin Console

End with the admin settings interface.

Call out:

- fraud rule visibility
- threshold tuning
- audit log viewer
- system health summary
- notification posture

This is where the platform feels enterprise-grade because it shows operational control, not just analyst UI.

## Best Demo Scenarios Included In Seed Data

- `Cross-border wallet takeover and rapid fan-out`
- `Dormant wallet first-time high-value cash-out`
- `New-device high-value spike`
- `Beneficiary concentration mule network`
- `Structured round-number burst`

## Recommended Flow For A 5-Minute Demo

1. dashboard overview
2. intelligence lab live pulse and graph
3. critical alert detail
4. linked case investigation
5. transaction explorer pivot
6. admin audit/rules view

## Recommended Flow For A 10-Minute Demo

1. architecture and positioning
2. dashboard KPIs and analytics
3. intelligence lab realtime and simulation
4. Sarah takeover alert
5. Lydia device-spike case
6. Samuel false-positive case
7. transactions explorer filters
8. admin rules and audit log viewer

## Demo Tips

- keep the dashboard open first because it establishes credibility fast
- use the seeded scenarios by name so the storyline feels intentional
- emphasize explainability and auditability, not just scoring
- use the Intelligence Lab to show technical depth before you show workflow depth
- mention that the current scoring is deterministic and ML-ready
- show both a confirmed fraud case and a false-positive resolution

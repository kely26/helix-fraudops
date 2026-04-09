# End-to-End Smoke Test

This smoke test validates the primary demo path for the Mobile Money Fraud Monitoring System using one seeded fraud scenario from ingestion outcome through analyst resolution.

## Scenario

Use the seeded cross-border takeover scenario for `Sarah Nabukenya`.

- Fraud rule theme: cross-border wallet takeover and rapid fan-out
- Alert title: `Cross-border wallet takeover and rapid fan-out`
- Case title: `Cross-border takeover and fan-out pattern`
- Case number: `CASE-20260408-DEMO01`

This is the most reliable demo scenario because it already includes:

- suspicious mobile money transactions
- explainable fraud signals
- an alert and alert timeline
- a linked investigation case
- linked transactions and notes
- realistic device and geolocation evidence

## Preconditions

1. Reset and seed the backend:
   ```bash
   cd backend
   python scripts/seed_demo_data.py --reset
   ```
2. Start the full stack.
3. Open the frontend at `http://localhost:3000`.
4. Log in as:
   - Email: `analyst@helix.example.com`
   - Password: `ChangeMe123!`

## Smoke Test Steps

### 1. Log in and confirm the system is healthy

Action:
- Sign in as the analyst user.

Expected system behavior:
- Authentication succeeds.
- Session cookies are issued.
- The analyst workspace loads without redirect loops or unauthorized errors.

Expected UI changes:
- The command center dashboard renders.
- The top bar shows the logged-in analyst profile.
- Sidebar navigation is visible.

Expected result:
- You land on the main dashboard in an authenticated session.

### 2. Validate fraud posture on the dashboard

Action:
- Stay on the dashboard and review the KPI cards and widgets.

Expected system behavior:
- Dashboard APIs return seeded analytics successfully.
- At least one critical or high-severity fraud signal is present in the seeded dataset.

Expected UI changes:
- KPI cards show transaction and alert activity.
- Fraud trend chart is populated.
- Recent alerts table is populated.
- Risky wallet and latest investigations widgets are populated.

Expected result:
- The system looks operational, not empty.
- `Sarah Nabukenya` or the Sarah takeover case should be visible in at least one high-signal widget.

### 3. Open the suspicious alert

Action:
- Go to `Alerts`.
- Search for `Sarah Nabukenya` or `cross-border`.
- Open the alert titled `Cross-border wallet takeover and rapid fan-out`.

Expected system behavior:
- The alert detail endpoint returns the alert, rule hits, and event timeline.
- The alert is linked to the Sarah transaction chain and linked case.

Expected UI changes:
- The alerts table filters down to the Sarah alert.
- The detail drawer or page shows:
  - severity `critical`
  - status `escalated`
  - suspicious indicators such as impossible travel, repeated transfers, and SIM swap context
  - alert timeline entries for assignment and escalation

Expected result:
- You can clearly explain why the system flagged the activity.

### 4. Validate the underlying fraud evidence

Action:
- From the alert detail, inspect transaction and entity context.

Expected system behavior:
- Transaction detail data loads successfully.
- Related customer, wallet, device, and geolocation context is available.

Expected UI changes:
- You should see evidence consistent with takeover behavior:
  - customer: `Sarah Nabukenya`
  - suspicious cross-border activity
  - high-risk or newly suspicious device context
  - repeated same-amount transfer pattern

Expected result:
- The alert feels explainable and evidence-backed, not opaque.

### 5. Open the linked investigation case

Action:
- From the alert, open the linked case `CASE-20260408-DEMO01`.

Expected system behavior:
- The case detail endpoint returns the case summary, notes, linked alerts, linked transactions, and timeline.

Expected UI changes:
- Case header shows:
  - case number `CASE-20260408-DEMO01`
  - title `Cross-border takeover and fan-out pattern`
  - status `active`
- The case view shows:
  - linked alert
  - linked transactions
  - investigator notes
  - evidence timeline
  - risk summary widget

Expected result:
- The system demonstrates a believable handoff from alert triage into investigation workflow.

### 6. Add an analyst note

Action:
- Add a note such as:
  `Validated impossible-travel pattern and suspicious device posture. Escalating to confirmed fraud pending closure.`

Expected system behavior:
- A new case note is persisted.
- An audit trail entry is recorded for the case update.

Expected UI changes:
- The note appears immediately in the investigator notes panel.
- The evidence timeline or case activity updates after refresh if timeline entries are shown separately.

Expected result:
- The case shows a fresh analyst action during the demo, not only seed data.

### 7. Move the case to confirmed fraud

Action:
- Use the case status workflow controls to set the case status to `confirmed_fraud`.

Expected system behavior:
- Case status is updated successfully.
- A case event is appended to the timeline.
- Audit logging captures the status change.

Expected UI changes:
- The case status badge changes from `active` to `confirmed_fraud`.
- The timeline includes a new status transition event.

Expected result:
- The investigation workflow proves that the system supports analyst decisioning, not just viewing data.

### 8. Close the case

Action:
- Set the case status to `closed`.
- If the UI supports notes during closure, use:
  `Confirmed account takeover. Case closed after fraud determination and containment review.`

Expected system behavior:
- Case closes successfully.
- Status transition is recorded.
- Audit trail is updated.

Expected UI changes:
- Case status badge changes to `closed`.
- The case remains viewable, but no longer represents an active investigation.

Expected result:
- The full lifecycle is complete: suspicious activity -> fraud detected -> alert created -> case investigated -> case resolved.

### 9. Confirm post-resolution state

Action:
- Return to `Cases`, `Alerts`, and optionally the dashboard.

Expected system behavior:
- The updated case status is reflected in list endpoints.
- Analytics and widgets may reflect changes after refresh, depending on page caching and query timing.

Expected UI changes:
- The Sarah case appears as `closed` in the case list.
- The alert remains visible historically with its linked case context.
- Active case views should no longer treat this case as in-progress.

Expected result:
- The platform shows durable investigation history and a believable closed-loop fraud workflow.

## Pass Criteria

The smoke test passes if all of the following are true:

- login works
- dashboard loads with seeded analytics
- the Sarah alert is searchable and viewable
- the alert explains the fraud signals clearly
- the linked case opens successfully
- a new note can be added
- the case can move to `confirmed_fraud`
- the case can move to `closed`
- the updated status is visible in the UI

## Demo Notes

- If you want the cleanest story, reseed immediately before the demo.
- If you want to avoid mutating the Sarah case before presenting, run this smoke test once, reseed again, and then start the live demo.
- If any step fails, do not continue presenting. Fix the specific failure and reseed so the workflow stays deterministic.

# Frontend

The frontend is the Helix FraudOps analyst workspace. It provides a dark, operations-focused interface for fraud triage, investigations, transaction review, analytics, and admin control.

## Technology Stack

- Next.js 14 App Router
- TypeScript
- Tailwind CSS
- React 18
- Vitest

## User Experience Goals

- premium enterprise fraud-operations feel
- clear information density without visual clutter
- fast scanning for analysts and investigators
- protected workspace routing backed by JWT session cookies
- reusable tables, panels, filters, cards, and charts

## Application Areas

- login and session handling
- command-center dashboard
- alerts management interface
- case investigation interface
- transactions explorer
- analytics workspace
- admin settings console

## Project Structure

- `src/app/` App Router routes, layouts, loading states, and error boundaries
- `src/components/` reusable workspace and UI components
- `src/services/` browser and server API integration layers
- `src/hooks/` reusable data hooks for alerts, cases, analytics, and transactions
- `src/lib/` session helpers, HTTP utilities, and formatting helpers
- `src/types/` frontend domain contracts

## Local Development

1. Install dependencies:
   `npm install`
2. Ensure the backend is reachable.
3. Copy the root environment template if you have not already:
   `cp ../.env.example ../.env`
4. Start the frontend:
   `npm run dev`
5. Open `http://localhost:3000/login`

The frontend expects the backend BFF and session routes to be configured through:

- `BACKEND_INTERNAL_URL`
- `NEXT_PUBLIC_API_BASE_URL`
- `SESSION_COOKIE_NAME`
- `REFRESH_COOKIE_NAME`

## Build & Test

Run the unit tests:

```bash
npm test
```

Create a production build:

```bash
npm run build
```

## Integration Model

The UI talks to the backend through:

- App Router route handlers under `src/app/api/`
- server-side service modules for authenticated page loads
- browser-side service modules for mutations and live refreshes
- JWT access and refresh token cookies managed via session endpoints

The current integration covers:

- live dashboard analytics
- real alert queues and timelines
- live case details and notes
- transaction explorer data
- admin health, settings, fraud rules, and audit views

## Screens Included

- `/(auth)/login`
- `/(workspace)` dashboard
- `/(workspace)/alerts`
- `/(workspace)/cases`
- `/(workspace)/cases/[caseId]`
- `/(workspace)/transactions`
- `/(workspace)/analytics`
- `/(workspace)/admin`

## Demo Experience

When the seeded demo dataset is loaded, the frontend shows:

- risky wallets and devices in the dashboard
- believable alert severity/status distributions
- linked fraud cases with investigator notes
- suspicious transfer patterns in the transaction explorer
- audit and admin activity in the control plane

## Further Reading

- architecture overview: [../docs/architecture.md](/home/hackloi/Videos/pentesting/mobile-money-fraud-monitoring-system/docs/architecture.md)
- local development guide: [../docs/local-development.md](/home/hackloi/Videos/pentesting/mobile-money-fraud-monitoring-system/docs/local-development.md)
- demo walkthrough: [../docs/demo-walkthrough.md](/home/hackloi/Videos/pentesting/mobile-money-fraud-monitoring-system/docs/demo-walkthrough.md)

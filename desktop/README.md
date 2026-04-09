# Helix FraudOps Desktop

This folder adds a Linux-friendly desktop launcher so Helix FraudOps can be opened like a local application instead of being used as a manually managed browser stack.

## What it does

- starts the backend on `127.0.0.1:8410`
- starts the frontend on `127.0.0.1:3410`
- uses a local SQLite database under `.desktop-runtime/`
- runs with `ASYNC_TASKS_EAGER=true` so demo flows work without Docker, Postgres, or Celery
- opens the login screen automatically in an app-style Chromium window when available

## First-time setup

1. Install backend dependencies:
   `cd ../backend && python3 -m venv .venv && source .venv/bin/activate && pip install -e '.[dev]'`
2. Install frontend dependencies:
   `cd ../frontend && npm install`
3. Install desktop dependencies if you still want the Electron dev shell:
   `cd ../desktop && npm install`

## Run

```bash
~/.local/bin/helix-fraudops
```

Running the launcher or the app menu entry starts Helix in the background, so closing the terminal will not close the app.

## Install As A Linux App

This installs a desktop launcher into your local application menu so you can open Helix like a normal app.

```bash
cd /home/hackloi/Videos/pentesting/mobile-money-fraud-monitoring-system/desktop
npm install
npm run install:linux
```

After that, search for `Helix FraudOps` in your app launcher.

You can also start it directly from the shell:

```bash
~/.local/bin/helix-fraudops
```

Logs are written to:

```bash
~/.local/state/helix-fraudops/desktop.log
```

To remove the launcher later:

```bash
cd /home/hackloi/Videos/pentesting/mobile-money-fraud-monitoring-system/desktop
npm run uninstall:linux
```

## macOS And Windows

The current desktop launcher is Linux-first. On macOS and Windows, the recommended way to use Helix today is to run the backend and frontend locally and open the web interface in a browser.

See the root [README.md](../README.md) for the native web-stack install steps.

## Notes

- This launcher intentionally avoids port `3000` because other local tools may already be using it.
- It currently installs a native Linux desktop entry and launcher rather than building a fully bundled AppImage. That keeps the setup reliable with the existing Python backend and Next.js frontend.
- The installed launcher prefers Chromium or Google Chrome app mode. If those are unavailable, it falls back to Firefox in a dedicated window.
- Demo credentials remain:
  - `admin@helix.example.com` / `ChangeMe123!`
  - `analyst@helix.example.com` / `ChangeMe123!`
  - `investigator@helix.example.com` / `ChangeMe123!`
  - `viewer@helix.example.com` / `ChangeMe123!`

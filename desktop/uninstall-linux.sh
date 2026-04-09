#!/usr/bin/env bash
set -euo pipefail

DESKTOP_ENTRY_DIR="${HOME}/.local/share/applications"
BIN_DIR="${HOME}/.local/bin"
APP_NAME="helix-fraudops"
DESKTOP_FILE="${DESKTOP_ENTRY_DIR}/${APP_NAME}.desktop"
LAUNCHER_FILE="${BIN_DIR}/${APP_NAME}"

rm -f "${DESKTOP_FILE}" "${LAUNCHER_FILE}"

if command -v update-desktop-database >/dev/null 2>&1; then
  update-desktop-database "${DESKTOP_ENTRY_DIR}" >/dev/null 2>&1 || true
fi

echo "Removed Helix FraudOps desktop launcher."

#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
DESKTOP_ENTRY_DIR="${HOME}/.local/share/applications"
BIN_DIR="${HOME}/.local/bin"
APP_NAME="helix-fraudops"
DESKTOP_FILE="${DESKTOP_ENTRY_DIR}/${APP_NAME}.desktop"
LAUNCHER_FILE="${BIN_DIR}/${APP_NAME}"
ICON_FILE="${SCRIPT_DIR}/assets/helix-fraudops.svg"
RUN_SCRIPT="${SCRIPT_DIR}/run-desktop.sh"

mkdir -p "${DESKTOP_ENTRY_DIR}" "${BIN_DIR}"

chmod +x "${RUN_SCRIPT}"

cat > "${LAUNCHER_FILE}" <<EOF
#!/usr/bin/env bash
exec "${RUN_SCRIPT}" "\$@"
EOF

chmod +x "${LAUNCHER_FILE}"

cat > "${DESKTOP_FILE}" <<EOF
[Desktop Entry]
Version=1.0
Type=Application
Name=Helix FraudOps
Comment=Enterprise mobile money fraud monitoring platform
Exec=${LAUNCHER_FILE}
Icon=${ICON_FILE}
Terminal=false
Categories=Security;Office;Development;
StartupNotify=true
EOF

if command -v update-desktop-database >/dev/null 2>&1; then
  update-desktop-database "${DESKTOP_ENTRY_DIR}" >/dev/null 2>&1 || true
fi

echo "Installed Helix FraudOps desktop launcher."
echo "App menu entry: Helix FraudOps"
echo "Shell launcher: ${LAUNCHER_FILE}"

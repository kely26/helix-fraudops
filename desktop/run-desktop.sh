#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
BACKEND_DIR="${REPO_ROOT}/backend"
FRONTEND_DIR="${REPO_ROOT}/frontend"
STATE_DIR="${HOME}/.local/state/helix-fraudops"
LOG_DIR="${STATE_DIR}/logs"
PID_DIR="${STATE_DIR}/pids"
RUNTIME_DIR="${REPO_ROOT}/.desktop-runtime"
DATABASE_PATH="${RUNTIME_DIR}/helix_desktop.db"
ENV_FILE="${STATE_DIR}/desktop.env"
LOCK_DIR="${STATE_DIR}/startup.lockdir"
BACKEND_PORT=8410
FRONTEND_PORT=3410
BACKEND_URL="http://127.0.0.1:${BACKEND_PORT}/api/v1"
FRONTEND_URL="http://127.0.0.1:${FRONTEND_PORT}/login"
FRONTEND_BUILD_DIR="${FRONTEND_DIR}/.next-desktop"
BACKEND_LOG="${LOG_DIR}/backend.log"
FRONTEND_LOG="${LOG_DIR}/frontend.log"
LAUNCHER_LOG="${STATE_DIR}/desktop.log"
BACKEND_PID_FILE="${PID_DIR}/backend.pid"
FRONTEND_PID_FILE="${PID_DIR}/frontend.pid"

mkdir -p "${STATE_DIR}" "${LOG_DIR}" "${PID_DIR}" "${RUNTIME_DIR}"

log() {
  echo "[helix-desktop] $*" | tee -a "${LAUNCHER_LOG}"
}

require_command() {
  local command_name="$1"
  local install_hint="$2"
  if ! command -v "${command_name}" >/dev/null 2>&1; then
    echo "${command_name} is required. ${install_hint}" >&2
    exit 1
  fi
}

http_ok() {
  local url="$1"
  local status
  status="$(curl -s -o /dev/null -w '%{http_code}' --max-time 2 "${url}" || true)"
  [[ "${status}" =~ ^([23][0-9][0-9])$ ]]
}

wait_for_url() {
  local url="$1"
  local timeout_seconds="${2:-120}"
  local started_at
  started_at="$(date +%s)"

  until http_ok "${url}"; do
    if (( "$(date +%s)" - started_at > timeout_seconds )); then
      echo "Timed out waiting for ${url}" >&2
      return 1
    fi
    sleep 1
  done
}

write_env_file() {
  cat > "${ENV_FILE}" <<EOF_ENV
export HELIX_DESKTOP_MODE=true
export ENVIRONMENT=development
export PROJECT_NAME='Helix FraudOps Desktop'
export API_BASE_URL='http://127.0.0.1:${BACKEND_PORT}'
export FRONTEND_BASE_URL='http://127.0.0.1:${FRONTEND_PORT}'
export DATABASE_URL='sqlite:///${DATABASE_PATH}'
export ASYNC_TASKS_EAGER=true
export REDIS_URL='redis://localhost:6379/0'
export CELERY_BROKER_URL='redis://localhost:6379/1'
export CELERY_RESULT_BACKEND='redis://localhost:6379/2'
export BACKEND_INTERNAL_URL='${BACKEND_URL}'
export NEXT_PUBLIC_API_BASE_URL='${BACKEND_URL}'
export NEXT_PUBLIC_BACKEND_WS_URL='ws://127.0.0.1:${BACKEND_PORT}/api/v1/realtime/alerts/ws'
export TRUSTED_HOSTS='127.0.0.1,localhost,testserver'
export WATCHFILES_FORCE_POLLING=true
export CHOKIDAR_USEPOLLING=true
export NEXT_TELEMETRY_DISABLED=1
EOF_ENV
}

run_with_desktop_env() {
  local working_dir="$1"
  shift
  (
    cd "${working_dir}"
    set -a
    source "${ENV_FILE}"
    set +a
    "$@"
  )
}

kill_pattern() {
  local pattern="$1"
  pkill -f "${pattern}" 2>/dev/null || true
}

launch_detached() {
  if command -v setsid >/dev/null 2>&1; then
    setsid "$@" </dev/null &
  else
    nohup "$@" </dev/null >/dev/null 2>&1 &
  fi
}

free_local_port() {
  local port="$1"
  if command -v lsof >/dev/null 2>&1; then
    local pids
    pids="$(lsof -tiTCP:${port} -sTCP:LISTEN 2>/dev/null || true)"
    if [[ -n "${pids}" ]]; then
      log "Releasing stale listener(s) on port ${port}: ${pids}"
      kill ${pids} 2>/dev/null || true
      sleep 1
      pids="$(lsof -tiTCP:${port} -sTCP:LISTEN 2>/dev/null || true)"
      if [[ -n "${pids}" ]]; then
        kill -9 ${pids} 2>/dev/null || true
      fi
    fi
  fi
}

ensure_backend_prerequisites() {
  require_command python3 "Install Python 3."
  if [[ ! -x "${BACKEND_DIR}/.venv/bin/python" ]]; then
    echo "Backend virtualenv not found. Run:" >&2
    echo "  cd ${BACKEND_DIR} && python3 -m venv .venv && source .venv/bin/activate && pip install -e '.[dev]'" >&2
    exit 1
  fi
}

ensure_frontend_prerequisites() {
  require_command npm "Install Node.js and npm."
  if [[ ! -d "${FRONTEND_DIR}/node_modules" ]]; then
    echo "Frontend dependencies not found. Run:" >&2
    echo "  cd ${FRONTEND_DIR} && npm install" >&2
    exit 1
  fi
}

ensure_browser() {
  if command -v chromium >/dev/null 2>&1; then
    echo "chromium"
    return
  fi
  if command -v google-chrome >/dev/null 2>&1; then
    echo "google-chrome"
    return
  fi
  if command -v firefox >/dev/null 2>&1; then
    echo "firefox"
    return
  fi
  echo ""
}

start_backend() {
  if http_ok "${BACKEND_URL}/health"; then
    log "Backend already healthy on port ${BACKEND_PORT}."
    return
  fi

  free_local_port "${BACKEND_PORT}"
  kill_pattern "uvicorn app.main:app --host 127.0.0.1 --port ${BACKEND_PORT}"

  : > "${BACKEND_LOG}"
  run_with_desktop_env "${BACKEND_DIR}" "${BACKEND_DIR}/.venv/bin/python" -m app.db.bootstrap >>"${BACKEND_LOG}" 2>&1
  if [[ ! -f "${RUNTIME_DIR}/.seeded" ]]; then
    run_with_desktop_env "${BACKEND_DIR}" "${BACKEND_DIR}/.venv/bin/python" scripts/seed_demo_data.py --reset >>"${BACKEND_LOG}" 2>&1
    echo "ok" > "${RUNTIME_DIR}/.seeded"
  fi

  setsid bash -lc "cd '${BACKEND_DIR}' && source '${ENV_FILE}' && exec '${BACKEND_DIR}/.venv/bin/python' -m uvicorn app.main:app --host 127.0.0.1 --port ${BACKEND_PORT}" >>"${BACKEND_LOG}" 2>&1 < /dev/null &
  echo $! > "${BACKEND_PID_FILE}"
  wait_for_url "${BACKEND_URL}/health" 90
  log "Backend started on ${BACKEND_URL}."
}

prepare_frontend_runtime() {
  log "Preparing desktop frontend runtime..."
  rm -rf "${FRONTEND_BUILD_DIR}"
  : > "${FRONTEND_LOG}"
}

start_frontend() {
  if http_ok "${FRONTEND_URL}"; then
    log "Frontend already healthy on port ${FRONTEND_PORT}."
    return
  fi

  free_local_port "${FRONTEND_PORT}"
  kill_pattern "frontend/node_modules/.bin/next dev --hostname 127.0.0.1 --port ${FRONTEND_PORT}"
  kill_pattern "frontend/node_modules/.bin/next start --hostname 127.0.0.1 --port ${FRONTEND_PORT}"
  prepare_frontend_runtime

  setsid bash -lc "cd '${FRONTEND_DIR}' && source '${ENV_FILE}' && exec npm run dev -- --hostname 127.0.0.1 --port ${FRONTEND_PORT}" >>"${FRONTEND_LOG}" 2>&1 < /dev/null &
  echo $! > "${FRONTEND_PID_FILE}"
  wait_for_url "${FRONTEND_URL}" 120
  log "Frontend started on ${FRONTEND_URL}."
}

open_window() {
  local browser
  browser="$(ensure_browser)"
  if [[ -z "${browser}" ]]; then
    echo "No supported browser found. Install chromium, google-chrome, or firefox." >&2
    exit 1
  fi

  case "${browser}" in
    chromium|google-chrome)
      launch_detached "${browser}" \
        --app="${FRONTEND_URL}" \
        --user-data-dir="${STATE_DIR}/browser-profile" \
        --class=helix-fraudops
      ;;
    firefox)
      launch_detached "${browser}" --new-window "${FRONTEND_URL}"
      ;;
  esac
}

if [[ "${1:-}" != "--foreground" ]]; then
  setsid "${BASH_SOURCE[0]}" --foreground >>"${LAUNCHER_LOG}" 2>&1 < /dev/null &
  echo "Helix FraudOps is starting in the background."
  echo "Log file: ${LAUNCHER_LOG}"
  exit 0
fi

if ! mkdir "${LOCK_DIR}" 2>/dev/null; then
  echo "Helix FraudOps is already starting. Please wait a few seconds and try again."
  exit 0
fi
trap 'rmdir "${LOCK_DIR}" 2>/dev/null || true' EXIT

write_env_file
ensure_backend_prerequisites
ensure_frontend_prerequisites
start_backend
start_frontend
open_window
log "Helix FraudOps desktop window launched."

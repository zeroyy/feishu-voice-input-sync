#!/usr/bin/env zsh

set -euo pipefail

SCRIPT_DIR=${0:A:h}
PROJECT_ROOT=${SCRIPT_DIR:h}
APP_SUPPORT_DIR="${HOME}/Library/Application Support/FeishuVoiceInputSync"
LOG_DIR="${HOME}/Library/Logs/FeishuVoiceInputSync"
PID_FILE="${APP_SUPPORT_DIR}/feishu_voice_input_sync.pid"
STDOUT_LOG="${LOG_DIR}/background.stdout.log"
STDERR_LOG="${LOG_DIR}/background.stderr.log"

mkdir -p "${APP_SUPPORT_DIR}" "${LOG_DIR}"

if [[ -f "${PID_FILE}" ]]; then
  EXISTING_PID="$(<"${PID_FILE}")"
  if kill -0 "${EXISTING_PID}" 2>/dev/null; then
    echo "Feishu Voice Input Sync is already running with PID ${EXISTING_PID}."
    echo "Logs:"
    echo "  ${STDOUT_LOG}"
    echo "  ${STDERR_LOG}"
    exit 0
  fi
  rm -f "${PID_FILE}"
fi

cd "${PROJECT_ROOT}"
"${PROJECT_ROOT}/.venv/bin/python" -m feishu_voice_input >> "${STDOUT_LOG}" 2>> "${STDERR_LOG}" &!
NEW_PID=$!
echo "${NEW_PID}" > "${PID_FILE}"

echo "Started Feishu Voice Input Sync in background."
echo "PID: ${NEW_PID}"
echo "Logs:"
echo "  ${STDOUT_LOG}"
echo "  ${STDERR_LOG}"

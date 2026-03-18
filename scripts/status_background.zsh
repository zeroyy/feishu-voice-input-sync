#!/usr/bin/env zsh

set -euo pipefail

APP_SUPPORT_DIR="${HOME}/Library/Application Support/FeishuVoiceInputSync"
LOG_DIR="${HOME}/Library/Logs/FeishuVoiceInputSync"
PID_FILE="${APP_SUPPORT_DIR}/feishu_voice_input_sync.pid"

if [[ -f "${PID_FILE}" ]]; then
  PID="$(<"${PID_FILE}")"
  if kill -0 "${PID}" 2>/dev/null; then
    echo "Feishu Voice Input Sync is running."
    echo "PID: ${PID}"
  else
    echo "PID file exists but process is not running."
  fi
else
  echo "Feishu Voice Input Sync is not running."
fi

echo "Logs:"
echo "  ${LOG_DIR}/background.stdout.log"
echo "  ${LOG_DIR}/background.stderr.log"


#!/usr/bin/env zsh

set -euo pipefail

APP_SUPPORT_DIR="${HOME}/Library/Application Support/FeishuVoiceInputSync"
PID_FILE="${APP_SUPPORT_DIR}/feishu_voice_input_sync.pid"

if [[ ! -f "${PID_FILE}" ]]; then
  echo "Feishu Voice Input Sync is not running."
  exit 0
fi

PID="$(<"${PID_FILE}")"
if kill -0 "${PID}" 2>/dev/null; then
  kill "${PID}"
  echo "Stopped Feishu Voice Input Sync (PID ${PID})."
else
  echo "PID file existed, but process ${PID} was not running."
fi

rm -f "${PID_FILE}"


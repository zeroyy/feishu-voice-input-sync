#!/usr/bin/env bash

set -euo pipefail

LABEL="com.feishu.voice-input-sync"
PLIST_PATH="${HOME}/Library/LaunchAgents/${LABEL}.plist"

if [[ -f "${PLIST_PATH}" ]]; then
    launchctl unload "${PLIST_PATH}" >/dev/null 2>&1 || true
    rm -f "${PLIST_PATH}"
    echo "Removed launch agent: ${LABEL}"
else
    echo "Launch agent not found: ${PLIST_PATH}"
fi


#!/usr/bin/env bash

set -euo pipefail

LABEL="com.feishu.voice-input-sync"

echo "launchctl list | grep ${LABEL}"
launchctl list | grep "${LABEL}" || true

echo
echo "Plist path: ${HOME}/Library/LaunchAgents/${LABEL}.plist"


#!/usr/bin/env bash
set -euo pipefail

# Usage:
# ./im_test_framework/scripts/run_channel_test_suite.sh <channel_id> <sender_user_id> <sender_token> [receiver_user_id] [receiver_token]

CHANNEL_ID="${1:-}"
SENDER_USER_ID="${2:-}"
SENDER_TOKEN="${3:-}"
RECEIVER_USER_ID="${4:-0}"
RECEIVER_TOKEN="${5:-}"

if [[ -z "$CHANNEL_ID" || -z "$SENDER_USER_ID" || -z "$SENDER_TOKEN" ]]; then
  echo "Usage: $0 <channel_id> <sender_user_id> <sender_token> [receiver_user_id] [receiver_token]"
  exit 2
fi

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
FRAMEWORK_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
PROJECT_ROOT="$(cd "${FRAMEWORK_ROOT}/.." && pwd)"
RUNNER="${FRAMEWORK_ROOT}/run_all_test_suite.py"

if [[ -x "${PROJECT_ROOT}/.venv/bin/python" ]]; then
  PY_BIN="${PROJECT_ROOT}/.venv/bin/python"
else
  PY_BIN="python3"
fi

exec "$PY_BIN" "$RUNNER" \
  --tests-path tests/channel \
  --pytest-args \
  --channel-id "$CHANNEL_ID" \
  --sender-user-id "$SENDER_USER_ID" \
  --sender-token "$SENDER_TOKEN" \
  --receiver-user-id "$RECEIVER_USER_ID" \
  --receiver-token "$RECEIVER_TOKEN"

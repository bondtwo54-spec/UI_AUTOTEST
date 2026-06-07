#!/usr/bin/env bash
set -euo pipefail

# Usage:
# ./im_test_framework/scripts/run_all_test_suite.sh [profile_file]

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
FRAMEWORK_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
PROJECT_ROOT="$(cd "${FRAMEWORK_ROOT}/.." && pwd)"
PROFILE_FILE="${1:-${FRAMEWORK_ROOT}/data/runtime_profile.json}"
RUNNER="${FRAMEWORK_ROOT}/run_all_test_suite.py"

if [[ -x "${PROJECT_ROOT}/.venv/bin/python" ]]; then
  PY_BIN="${PROJECT_ROOT}/.venv/bin/python"
else
  PY_BIN="python3"
fi

exec "$PY_BIN" "$RUNNER" --profile-file "$PROFILE_FILE"

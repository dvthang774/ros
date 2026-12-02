#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CONTROL_STACK="${ROOT_DIR}/control_stack.sh"
CONFIG_FILE="${SESSION_CONFIG_FILE:-${ROOT_DIR}/session.env}"

if [[ ! -x "${CONTROL_STACK}" ]]; then
  echo "Missing executable control stack: ${CONTROL_STACK}" >&2
  exit 1
fi

ACTION="${1:-start}"
CLI_START_OLLAMA="${START_OLLAMA-}"

if [[ -f "${CONFIG_FILE}" ]]; then
  set -a
  # shellcheck disable=SC1090
  source "${CONFIG_FILE}"
  set +a
fi

if [[ -n "${CLI_START_OLLAMA}" ]]; then
  START_OLLAMA="${CLI_START_OLLAMA}"
fi

START_OLLAMA="${START_OLLAMA:-1}" \
START_BACKEND=1 \
START_ROS_STACK=0 \
START_CAMERA=0 \
START_DEPTH_SCAN=0 \
START_MISSION_STACK=0 \
START_MAPPING=0 \
"${CONTROL_STACK}" "${ACTION}"

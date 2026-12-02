#!/usr/bin/env bash
set -euo pipefail

ACTION="${1:-start}"
ROBOT_ROOT="${ROBOT_ROOT:-${HOME}/robot}"
LOG_DIR="${LOG_DIR:-${ROBOT_ROOT}/logs/gesture}"
PID_DIR="${PID_DIR:-${ROBOT_ROOT}/run/gesture}"
PYTHON_BIN="${PYTHON_BIN:-python3}"
SCRIPT_PATH="${SCRIPT_PATH:-${ROBOT_ROOT}/scripts/gesture/gesture_camera2_controller.py}"

ROSBRIDGE_HOST="${ROSBRIDGE_HOST:-127.0.0.1}"
ROSBRIDGE_PORT="${ROSBRIDGE_PORT:-9090}"
GESTURE_CAMERA_URL="${GESTURE_CAMERA_URL:-}"
GESTURE_CAMERA_TOPIC="${GESTURE_CAMERA_TOPIC:-/camera_02/rgb/image_raw/compressed}"
GESTURE_CMD_VEL_TOPIC="${GESTURE_CMD_VEL_TOPIC:-/cmd_vel_mux/input/teleop}"
GESTURE_STATUS_TOPIC="${GESTURE_STATUS_TOPIC:-/gesture/status}"
GESTURE_DEBUG_IMAGE_TOPIC="${GESTURE_DEBUG_IMAGE_TOPIC:-}"
GESTURE_MODEL_PATH="${GESTURE_MODEL_PATH:-${ROBOT_ROOT}/models/gesture_cnn/best.onnx}"
GESTURE_LABELS_PATH="${GESTURE_LABELS_PATH:-${ROBOT_ROOT}/models/gesture_cnn/labels.json}"
GESTURE_MAX_FPS="${GESTURE_MAX_FPS:-8}"
GESTURE_CAMERA_THROTTLE_MS="${GESTURE_CAMERA_THROTTLE_MS:-0}"
GESTURE_CONFIDENCE="${GESTURE_CONFIDENCE:-0.55}"
GESTURE_TURN_CONFIDENCE="${GESTURE_TURN_CONFIDENCE:-0.65}"
GESTURE_NO_FRAME_TIMEOUT_MS="${GESTURE_NO_FRAME_TIMEOUT_MS:-1000}"
GESTURE_COMMAND_PERIOD_MS="${GESTURE_COMMAND_PERIOD_MS:-100}"
GESTURE_COMMAND_HOLD_TIMEOUT_MS="${GESTURE_COMMAND_HOLD_TIMEOUT_MS:-600}"
GESTURE_VELOCITY_SMOOTHING_ALPHA="${GESTURE_VELOCITY_SMOOTHING_ALPHA:-0.45}"
GESTURE_LINEAR_ACCEL_LIMIT="${GESTURE_LINEAR_ACCEL_LIMIT:-0.20}"
GESTURE_ANGULAR_ACCEL_LIMIT="${GESTURE_ANGULAR_ACCEL_LIMIT:-0.90}"
GESTURE_VELOCITY_EPSILON="${GESTURE_VELOCITY_EPSILON:-0.005}"
GESTURE_STOP_ON_DISCRETE="${GESTURE_STOP_ON_DISCRETE:-0}"
GESTURE_ENABLE_CONTROL="${GESTURE_ENABLE_CONTROL:-0}"
GESTURE_MIRROR_INPUT="${GESTURE_MIRROR_INPUT:-1}"
GESTURE_DEBUG_WINDOW="${GESTURE_DEBUG_WINDOW:-0}"
GESTURE_DEBUG_WINDOW_WIDTH="${GESTURE_DEBUG_WINDOW_WIDTH:-960}"
GESTURE_DEBUG_WINDOW_HEIGHT="${GESTURE_DEBUG_WINDOW_HEIGHT:-720}"
GESTURE_DEBUG_ROI_RATIO="${GESTURE_DEBUG_ROI_RATIO:-0.72}"
GESTURE_DEBUG_IMAGE_WIDTH="${GESTURE_DEBUG_IMAGE_WIDTH:-480}"
GESTURE_DEBUG_STREAM_HOST="${GESTURE_DEBUG_STREAM_HOST:-0.0.0.0}"
GESTURE_DEBUG_STREAM_PORT="${GESTURE_DEBUG_STREAM_PORT:-0}"
GESTURE_DEBUG_STREAM_WIDTH="${GESTURE_DEBUG_STREAM_WIDTH:-640}"
GESTURE_DEBUG_PAGE_CAMERA_URL="${GESTURE_DEBUG_PAGE_CAMERA_URL:-}"
GESTURE_DEBUG_JPEG_QUALITY="${GESTURE_DEBUG_JPEG_QUALITY:-80}"

start_controller() {
  mkdir -p "${LOG_DIR}" "${PID_DIR}"
  local pid_file="${PID_DIR}/gesture_camera2_controller.pid"
  local log_file="${LOG_DIR}/gesture_camera2_controller.log"

  if [[ -f "${pid_file}" ]]; then
    local pid
    pid="$(cat "${pid_file}")"
    if kill -0 "${pid}" 2>/dev/null; then
      echo "gesture_camera2_controller already running with PID ${pid}"
      return 0
    fi
    rm -f "${pid_file}"
  fi

  local command=(
    "${PYTHON_BIN}" "${SCRIPT_PATH}"
    --rosbridge-host "${ROSBRIDGE_HOST}" \
    --rosbridge-port "${ROSBRIDGE_PORT}" \
    --camera-url "${GESTURE_CAMERA_URL}" \
    --camera-topic "${GESTURE_CAMERA_TOPIC}" \
    --cmd-vel-topic "${GESTURE_CMD_VEL_TOPIC}" \
    --status-topic "${GESTURE_STATUS_TOPIC}" \
    --debug-image-topic "${GESTURE_DEBUG_IMAGE_TOPIC}" \
    --debug-image-width "${GESTURE_DEBUG_IMAGE_WIDTH}" \
    --model "${GESTURE_MODEL_PATH}" \
    --labels "${GESTURE_LABELS_PATH}" \
    --max-fps "${GESTURE_MAX_FPS}" \
    --camera-throttle-ms "${GESTURE_CAMERA_THROTTLE_MS}" \
    --confidence "${GESTURE_CONFIDENCE}" \
    --turn-confidence "${GESTURE_TURN_CONFIDENCE}" \
    --no-frame-timeout-ms "${GESTURE_NO_FRAME_TIMEOUT_MS}" \
    --command-period-ms "${GESTURE_COMMAND_PERIOD_MS}" \
    --command-hold-timeout-ms "${GESTURE_COMMAND_HOLD_TIMEOUT_MS}" \
    --velocity-smoothing-alpha "${GESTURE_VELOCITY_SMOOTHING_ALPHA}" \
    --linear-accel-limit "${GESTURE_LINEAR_ACCEL_LIMIT}" \
    --angular-accel-limit "${GESTURE_ANGULAR_ACCEL_LIMIT}" \
    --velocity-epsilon "${GESTURE_VELOCITY_EPSILON}" \
    --debug-window-width "${GESTURE_DEBUG_WINDOW_WIDTH}" \
    --debug-window-height "${GESTURE_DEBUG_WINDOW_HEIGHT}" \
    --debug-roi-ratio "${GESTURE_DEBUG_ROI_RATIO}" \
    --debug-stream-host "${GESTURE_DEBUG_STREAM_HOST}" \
    --debug-stream-port "${GESTURE_DEBUG_STREAM_PORT}" \
    --debug-stream-width "${GESTURE_DEBUG_STREAM_WIDTH}" \
    --debug-page-camera-url "${GESTURE_DEBUG_PAGE_CAMERA_URL}" \
    --debug-jpeg-quality "${GESTURE_DEBUG_JPEG_QUALITY}"
  )
  if [[ "${GESTURE_DEBUG_WINDOW}" == "1" ]]; then
    command+=(--debug-window)
  fi
  if [[ "${GESTURE_MIRROR_INPUT}" != "1" ]]; then
    command+=(--no-mirror-input)
  fi
  if [[ "${GESTURE_ENABLE_CONTROL}" == "1" ]]; then
    command+=(--enable-control)
  fi
  if [[ "${GESTURE_STOP_ON_DISCRETE}" == "1" ]]; then
    command+=(--stop-on-discrete)
  fi

  nohup "${command[@]}" >"${log_file}" 2>&1 &

  echo "$!" > "${pid_file}"
  echo "Started gesture_camera2_controller PID $(cat "${pid_file}")"
  echo "Log: ${log_file}"
}

stop_controller() {
  local pid_file="${PID_DIR}/gesture_camera2_controller.pid"
  if [[ ! -f "${pid_file}" ]]; then
    echo "gesture_camera2_controller is not running"
    return 0
  fi
  local pid
  pid="$(cat "${pid_file}")"
  kill "${pid}" 2>/dev/null || true
  sleep 1
  kill -9 "${pid}" 2>/dev/null || true
  rm -f "${pid_file}"
  echo "Stopped gesture_camera2_controller"
}

status_controller() {
  local pid_file="${PID_DIR}/gesture_camera2_controller.pid"
  if [[ -f "${pid_file}" ]] && kill -0 "$(cat "${pid_file}")" 2>/dev/null; then
    echo "gesture_camera2_controller: running PID $(cat "${pid_file}")"
  else
    echo "gesture_camera2_controller: stopped"
  fi
}

case "${ACTION}" in
  start) start_controller ;;
  stop) stop_controller ;;
  restart) stop_controller; start_controller ;;
  status) status_controller ;;
  *) echo "Usage: $0 {start|stop|restart|status}" >&2; exit 2 ;;
esac

#!/usr/bin/env bash
set -euo pipefail

ACTION="${1:-start}"
HOME_DIR="${HOME}"

ROS_RUNTIME_SCRIPT="${ROS_RUNTIME_SCRIPT:-${HOME_DIR}/start_ubuntu_ros.sh}"
FOLLOW_STACK_SCRIPT="${FOLLOW_STACK_SCRIPT:-${HOME_DIR}/robot/scripts/operations/run_follow_stack.sh}"

SESSION_PROFILE="${SESSION_PROFILE:-yellow_box}"
FOLLOW_CAMERA_TOPIC="${FOLLOW_CAMERA_TOPIC:-/camera_02/rgb/image_raw/compressed}"
FOLLOW_MIN_CONTOUR_AREA_PX="${FOLLOW_MIN_CONTOUR_AREA_PX:-40}"
FOLLOW_ASSUMED_TARGET_WIDTH_M="${FOLLOW_ASSUMED_TARGET_WIDTH_M:-0.10}"
FOLLOW_CAMERA_HORIZONTAL_FOV_DEG="${FOLLOW_CAMERA_HORIZONTAL_FOV_DEG:-60.0}"
FOLLOW_TARGET_HOLD_TIMEOUT_SEC="${FOLLOW_TARGET_HOLD_TIMEOUT_SEC:-0.8}"
FOLLOW_REQUIRE_TARGET_IN_ROI="${FOLLOW_REQUIRE_TARGET_IN_ROI:-true}"
FOLLOW_SHOW_DEBUG_WINDOW="${FOLLOW_SHOW_DEBUG_WINDOW:-true}"
FOLLOW_DEBUG_WINDOW_NAME="${FOLLOW_DEBUG_WINDOW_NAME:-follow_camera}"
FOLLOW_ROI_CENTER_X_RATIO="${FOLLOW_ROI_CENTER_X_RATIO:-0.5}"
FOLLOW_ROI_CENTER_Y_RATIO="${FOLLOW_ROI_CENTER_Y_RATIO:-0.5}"
FOLLOW_ROI_WIDTH_RATIO="${FOLLOW_ROI_WIDTH_RATIO:-0.30}"
FOLLOW_ROI_HEIGHT_RATIO="${FOLLOW_ROI_HEIGHT_RATIO:-0.30}"

START_CAMERA="${START_CAMERA:-1}"
START_DEPTH_SCAN="${START_DEPTH_SCAN:-0}"
START_MISSION_STACK="${START_MISSION_STACK:-0}"
START_MAPPING="${START_MAPPING:-1}"
KOBUKI_START_MODE="${KOBUKI_START_MODE:-background}"

usage() {
  cat <<'EOF'
Usage:
  ./start_ubuntu_follow_session.sh start
  ./start_ubuntu_follow_session.sh stop
  ./start_ubuntu_follow_session.sh restart
  ./start_ubuntu_follow_session.sh status

Env:
  SESSION_PROFILE=yellow_box|red_flag
  FOLLOW_CAMERA_TOPIC=/camera_02/rgb/image_raw/compressed
  FOLLOW_MIN_CONTOUR_AREA_PX=40
  FOLLOW_ASSUMED_TARGET_WIDTH_M=0.10
  FOLLOW_REQUIRE_TARGET_IN_ROI=true
  FOLLOW_SHOW_DEBUG_WINDOW=true
EOF
}

profile_target_object() {
  case "${SESSION_PROFILE}" in
    yellow_box)
      echo "yellow_box"
      ;;
    red_flag)
      echo "red_flag"
      ;;
    *)
      echo "Unsupported SESSION_PROFILE: ${SESSION_PROFILE}" >&2
      exit 1
      ;;
  esac
}

start_session() {
  if [[ ! -x "${ROS_RUNTIME_SCRIPT}" ]]; then
    echo "ROS runtime script not found or not executable: ${ROS_RUNTIME_SCRIPT}" >&2
    exit 1
  fi
  if [[ ! -x "${FOLLOW_STACK_SCRIPT}" ]]; then
    echo "Follow stack script not found or not executable: ${FOLLOW_STACK_SCRIPT}" >&2
    exit 1
  fi

  START_CAMERA="${START_CAMERA}" \
  START_DEPTH_SCAN="${START_DEPTH_SCAN}" \
  START_MISSION_STACK="${START_MISSION_STACK}" \
  START_MAPPING="${START_MAPPING}" \
  KOBUKI_START_MODE="${KOBUKI_START_MODE}" \
  "${ROS_RUNTIME_SCRIPT}" start

  OBJECT_LOCALIZER_MOCK_ENABLED=false \
  OBJECT_LOCALIZER_CAMERA_TOPIC="${FOLLOW_CAMERA_TOPIC}" \
  OBJECT_LOCALIZER_MIN_CONTOUR_AREA_PX="${FOLLOW_MIN_CONTOUR_AREA_PX}" \
  OBJECT_LOCALIZER_ASSUMED_TARGET_WIDTH_M="${FOLLOW_ASSUMED_TARGET_WIDTH_M}" \
  OBJECT_LOCALIZER_CAMERA_HORIZONTAL_FOV_DEG="${FOLLOW_CAMERA_HORIZONTAL_FOV_DEG}" \
  OBJECT_LOCALIZER_TARGET_HOLD_TIMEOUT_SEC="${FOLLOW_TARGET_HOLD_TIMEOUT_SEC}" \
  OBJECT_LOCALIZER_REQUIRE_TARGET_IN_ROI="${FOLLOW_REQUIRE_TARGET_IN_ROI}" \
  OBJECT_LOCALIZER_SHOW_DEBUG_WINDOW="${FOLLOW_SHOW_DEBUG_WINDOW}" \
  OBJECT_LOCALIZER_DEBUG_WINDOW_NAME="${FOLLOW_DEBUG_WINDOW_NAME}" \
  OBJECT_LOCALIZER_ROI_CENTER_X_RATIO="${FOLLOW_ROI_CENTER_X_RATIO}" \
  OBJECT_LOCALIZER_ROI_CENTER_Y_RATIO="${FOLLOW_ROI_CENTER_Y_RATIO}" \
  OBJECT_LOCALIZER_ROI_WIDTH_RATIO="${FOLLOW_ROI_WIDTH_RATIO}" \
  OBJECT_LOCALIZER_ROI_HEIGHT_RATIO="${FOLLOW_ROI_HEIGHT_RATIO}" \
  "${FOLLOW_STACK_SCRIPT}" restart

  echo
  echo "Ubuntu follow session ready"
  echo "  profile: ${SESSION_PROFILE}"
  echo "  target_object: $(profile_target_object)"
  echo "  camera_topic: ${FOLLOW_CAMERA_TOPIC}"
  echo "  require_target_in_roi: ${FOLLOW_REQUIRE_TARGET_IN_ROI}"
  echo "  show_debug_window: ${FOLLOW_SHOW_DEBUG_WINDOW}"
}

stop_session() {
  if [[ -x "${FOLLOW_STACK_SCRIPT}" ]]; then
    "${FOLLOW_STACK_SCRIPT}" stop || true
  fi
  if [[ -x "${ROS_RUNTIME_SCRIPT}" ]]; then
    "${ROS_RUNTIME_SCRIPT}" stop || true
  fi
}

show_status() {
  if [[ -x "${ROS_RUNTIME_SCRIPT}" ]]; then
    "${ROS_RUNTIME_SCRIPT}" status || true
  fi
  echo
  if [[ -x "${FOLLOW_STACK_SCRIPT}" ]]; then
    "${FOLLOW_STACK_SCRIPT}" status || true
  fi
  echo
  echo "Follow profile"
  echo "  profile: ${SESSION_PROFILE}"
  echo "  target_object: $(profile_target_object)"
  echo "  camera_topic: ${FOLLOW_CAMERA_TOPIC}"
  echo "  contour_area_px: ${FOLLOW_MIN_CONTOUR_AREA_PX}"
  echo "  assumed_target_width_m: ${FOLLOW_ASSUMED_TARGET_WIDTH_M}"
  echo "  target_hold_timeout_sec: ${FOLLOW_TARGET_HOLD_TIMEOUT_SEC}"
  echo "  require_target_in_roi: ${FOLLOW_REQUIRE_TARGET_IN_ROI}"
  echo "  show_debug_window: ${FOLLOW_SHOW_DEBUG_WINDOW}"
  echo "  roi_center: (${FOLLOW_ROI_CENTER_X_RATIO}, ${FOLLOW_ROI_CENTER_Y_RATIO})"
  echo "  roi_size: (${FOLLOW_ROI_WIDTH_RATIO}, ${FOLLOW_ROI_HEIGHT_RATIO})"
}

case "${ACTION}" in
  start)
    start_session
    ;;
  stop)
    stop_session
    ;;
  restart)
    stop_session
    start_session
    ;;
  status)
    show_status
    ;;
  help|-h|--help)
    usage
    ;;
  *)
    usage >&2
    exit 1
    ;;
esac

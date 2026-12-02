#!/usr/bin/env bash
set -euo pipefail

ACTION="${1:-start}"
ROBOT_ROOT="${HOME}/robot"
LOG_DIR="${ROBOT_ROOT}/logs/follow_stack"
PID_DIR="${ROBOT_ROOT}/run/follow_stack"

ROS_SETUP="${ROS_SETUP:-/opt/ros/kinetic/setup.bash}"
CATKIN_SETUP="${CATKIN_SETUP:-${HOME}/catkin_ws/devel/setup.bash}"
PYTHON_BIN="${PYTHON_BIN:-/usr/bin/python}"

MISSION_PARAMS_FILE="${MISSION_PARAMS_FILE:-${ROBOT_ROOT}/config/mission/mission_params.yaml}"
WAYPOINTS_FILE="${WAYPOINTS_FILE:-${ROBOT_ROOT}/config/navigation/waypoints.yaml}"
OBJECT_LOCALIZER_MOCK_ENABLED="${OBJECT_LOCALIZER_MOCK_ENABLED:-false}"
OBJECT_LOCALIZER_CAMERA_TOPIC="${OBJECT_LOCALIZER_CAMERA_TOPIC:-/camera_02/rgb/image_raw/compressed}"
OBJECT_LOCALIZER_DEFAULT_TARGET_OBJECT="${OBJECT_LOCALIZER_DEFAULT_TARGET_OBJECT:-ball}"
OBJECT_LOCALIZER_ASSUMED_TARGET_WIDTH_M="${OBJECT_LOCALIZER_ASSUMED_TARGET_WIDTH_M:-0.20}"
OBJECT_LOCALIZER_MIN_CONTOUR_AREA_PX="${OBJECT_LOCALIZER_MIN_CONTOUR_AREA_PX:-1200}"
OBJECT_LOCALIZER_CAMERA_HORIZONTAL_FOV_DEG="${OBJECT_LOCALIZER_CAMERA_HORIZONTAL_FOV_DEG:-60.0}"
OBJECT_LOCALIZER_TARGET_HOLD_TIMEOUT_SEC="${OBJECT_LOCALIZER_TARGET_HOLD_TIMEOUT_SEC:-0.8}"
OBJECT_LOCALIZER_REQUIRE_TARGET_IN_ROI="${OBJECT_LOCALIZER_REQUIRE_TARGET_IN_ROI:-false}"
OBJECT_LOCALIZER_SHOW_DEBUG_WINDOW="${OBJECT_LOCALIZER_SHOW_DEBUG_WINDOW:-false}"
OBJECT_LOCALIZER_DEBUG_WINDOW_NAME="${OBJECT_LOCALIZER_DEBUG_WINDOW_NAME:-object_localizer}"
OBJECT_LOCALIZER_ROI_CENTER_X_RATIO="${OBJECT_LOCALIZER_ROI_CENTER_X_RATIO:-0.5}"
OBJECT_LOCALIZER_ROI_CENTER_Y_RATIO="${OBJECT_LOCALIZER_ROI_CENTER_Y_RATIO:-0.5}"
OBJECT_LOCALIZER_ROI_WIDTH_RATIO="${OBJECT_LOCALIZER_ROI_WIDTH_RATIO:-0.30}"
OBJECT_LOCALIZER_ROI_HEIGHT_RATIO="${OBJECT_LOCALIZER_ROI_HEIGHT_RATIO:-0.30}"
START_FOLLOW_MANIPULATION="${START_FOLLOW_MANIPULATION:-0}"

start_node() {
  local name="$1"
  local script_path="$2"
  shift 2
  local log_file="${LOG_DIR}/${name}.log"
  local pid_file="${PID_DIR}/${name}.pid"
  local display_value="${DISPLAY-}"
  local xauthority_value="${XAUTHORITY-}"

  if [[ -f "${pid_file}" ]]; then
    local existing_pid
    existing_pid="$(cat "${pid_file}")"
    if kill -0 "${existing_pid}" 2>/dev/null; then
      echo "${name} is already running with PID ${existing_pid}"
      return 0
    fi
    rm -f "${pid_file}"
  fi

  nohup bash -lc "
    set -euo pipefail
    if [[ -n '${display_value}' ]]; then
      export DISPLAY='${display_value}'
    fi
    if [[ -n '${xauthority_value}' ]]; then
      export XAUTHORITY='${xauthority_value}'
    fi
    source '${ROS_SETUP}'
    if [[ -f '${CATKIN_SETUP}' ]]; then
      source '${CATKIN_SETUP}'
    fi
    exec '${PYTHON_BIN}' '${script_path}' $*
  " >"${log_file}" 2>&1 &

  local pid=$!
  echo "${pid}" > "${pid_file}"
  echo "Started ${name} with PID ${pid}"
}

stop_node() {
  local name="$1"
  local pid_file="${PID_DIR}/${name}.pid"

  if [[ ! -f "${pid_file}" ]]; then
    echo "${name} is not running"
    return 0
  fi

  local pid
  pid="$(cat "${pid_file}")"
  if kill -0 "${pid}" 2>/dev/null; then
    kill "${pid}" 2>/dev/null || true
    sleep 1
    kill -9 "${pid}" 2>/dev/null || true
    echo "Stopped ${name} (PID ${pid})"
  else
    echo "${name} PID ${pid} was already stopped"
  fi
  rm -f "${pid_file}"
}

status_node() {
  local name="$1"
  local pid_file="${PID_DIR}/${name}.pid"

  if [[ ! -f "${pid_file}" ]]; then
    echo "${name}: stopped"
    return 0
  fi

  local pid
  pid="$(cat "${pid_file}")"
  if kill -0 "${pid}" 2>/dev/null; then
    echo "${name}: running (PID ${pid})"
  else
    echo "${name}: stale pid file (PID ${pid})"
  fi
}

load_params() {
  if [[ ! -f "${MISSION_PARAMS_FILE}" ]]; then
    echo "Mission params file not found: ${MISSION_PARAMS_FILE}" >&2
    exit 1
  fi

  bash -lc "
    set -euo pipefail
    source '${ROS_SETUP}'
    if [[ -f '${CATKIN_SETUP}' ]]; then
      source '${CATKIN_SETUP}'
    fi
    rosparam load '${MISSION_PARAMS_FILE}'
  "
}

start_stack() {
  mkdir -p "${LOG_DIR}" "${PID_DIR}"

  if [[ ! -f "${WAYPOINTS_FILE}" ]]; then
    echo "Waypoints file not found: ${WAYPOINTS_FILE}" >&2
    exit 1
  fi

  load_params

  start_node \
    "target_follower" \
    "${ROBOT_ROOT}/scripts/navigation/target_follower.py" \
    _command_topic:=/follow_cmd \
    _status_topic:=/follow_status \
    _target_pose_topic:=/vision/target_pose \
    _cmd_vel_topic:=/cmd_vel_mux/input/navi \
    _publish_rate_hz:=15.0 \
    _desired_distance_m:=0.8 \
    _max_linear_speed:=0.15 \
    _max_angular_speed:=0.8 \
    _lost_timeout_sec:=2.0 \
    _min_safe_distance_m:=0.35

  start_node \
    "navigator_adapter" \
    "${ROBOT_ROOT}/scripts/navigation/navigator_adapter.py" \
    _command_topic:=/navigation_cmd \
    _status_topic:=/navigation_status \
    _goal_topic:=/navigation/goal_pose \
    _current_waypoint_topic:=/navigation/current_waypoint \
    _waypoints_file:="${WAYPOINTS_FILE}"

  start_node \
    "object_localizer" \
    "${ROBOT_ROOT}/scripts/perception/object_localizer.py" \
    _command_topic:=/vision_cmd \
    _status_topic:=/vision_status \
    _target_pose_topic:=/vision/target_pose \
    _camera_topic:="${OBJECT_LOCALIZER_CAMERA_TOPIC}" \
    _default_target_object:="${OBJECT_LOCALIZER_DEFAULT_TARGET_OBJECT}" \
    _mock_enabled:="${OBJECT_LOCALIZER_MOCK_ENABLED}" \
    _mock_response_delay_sec:=1.0 \
    _default_frame_id:=base_link \
    _mock_follow_publish_rate_hz:=5.0 \
    _assumed_target_width_m:="${OBJECT_LOCALIZER_ASSUMED_TARGET_WIDTH_M}" \
    _min_contour_area_px:="${OBJECT_LOCALIZER_MIN_CONTOUR_AREA_PX}" \
    _camera_horizontal_fov_deg:="${OBJECT_LOCALIZER_CAMERA_HORIZONTAL_FOV_DEG}" \
    _target_hold_timeout_sec:="${OBJECT_LOCALIZER_TARGET_HOLD_TIMEOUT_SEC}" \
    _require_target_in_roi:="${OBJECT_LOCALIZER_REQUIRE_TARGET_IN_ROI}" \
    _show_debug_window:="${OBJECT_LOCALIZER_SHOW_DEBUG_WINDOW}" \
    _debug_window_name:="${OBJECT_LOCALIZER_DEBUG_WINDOW_NAME}" \
    _roi_center_x_ratio:="${OBJECT_LOCALIZER_ROI_CENTER_X_RATIO}" \
    _roi_center_y_ratio:="${OBJECT_LOCALIZER_ROI_CENTER_Y_RATIO}" \
    _roi_width_ratio:="${OBJECT_LOCALIZER_ROI_WIDTH_RATIO}" \
    _roi_height_ratio:="${OBJECT_LOCALIZER_ROI_HEIGHT_RATIO}"

  if [[ "${START_FOLLOW_MANIPULATION}" == "1" ]]; then
    start_node \
      "manipulation_adapter" \
      "${ROBOT_ROOT}/scripts/manipulation/manipulation_adapter.py" \
      _command_topic:=/manipulation_cmd \
      _status_topic:=/manipulation_status \
      _mock_enabled:=true \
      _mock_action_delay_sec:=1.0 \
      _stow_pose_name:=stow \
      _ready_pose_name:=ready
  fi

  start_node \
    "mission_orchestrator" \
    "${ROBOT_ROOT}/scripts/mission/mission_orchestrator.py" \
    _command_topic:=/mission_cmd \
    _status_topic:=/mission_status \
    _navigation_command_topic:=/navigation_cmd \
    _navigation_status_topic:=/navigation_status \
    _vision_command_topic:=/vision_cmd \
    _vision_status_topic:=/vision_status \
    _vision_target_pose_topic:=/vision/target_pose \
    _manipulation_command_topic:=/manipulation_cmd \
    _manipulation_status_topic:=/manipulation_status \
    _navigation_timeout_sec:=120.0 \
    _vision_timeout_sec:=15.0 \
    _manipulation_timeout_sec:=30.0

  echo
  echo "Follow stack started."
  echo "Logs: ${LOG_DIR}"
}

stop_stack() {
  stop_node "mission_orchestrator"
  if [[ "${START_FOLLOW_MANIPULATION}" == "1" ]]; then
    stop_node "manipulation_adapter"
  fi
  stop_node "object_localizer"
  stop_node "navigator_adapter"
  stop_node "target_follower"
}

status_stack() {
  status_node "target_follower"
  status_node "navigator_adapter"
  status_node "object_localizer"
  if [[ "${START_FOLLOW_MANIPULATION}" == "1" ]]; then
    status_node "manipulation_adapter"
  fi
  status_node "mission_orchestrator"
  echo
  echo "Logs: ${LOG_DIR}"
}

case "${ACTION}" in
  start)
    start_stack
    ;;
  stop)
    stop_stack
    ;;
  restart)
    stop_stack || true
    start_stack
    ;;
  status)
    status_stack
    ;;
  *)
    echo "Usage: $0 {start|stop|restart|status}" >&2
    exit 1
    ;;
esac

#!/usr/bin/env bash
set -euo pipefail

ACTION="${1:-start}"
ROBOT_ROOT="${HOME}/robot"
ROS_SETUP="${ROS_SETUP:-/opt/ros/kinetic/setup.bash}"
CATKIN_SETUP="${CATKIN_SETUP:-${HOME}/catkin_ws/devel/setup.bash}"
MAP_FILE="${NAVIGATION_MAP_FILE:-${ROBOT_ROOT}/saved_maps/lab.yaml}"
LAUNCH_FILE="${ROBOT_ROOT}/launch/navigation/map_navigation.launch"
NAVIGATOR="${ROBOT_ROOT}/scripts/navigation/navigator_adapter.py"
LOG_DIR="${ROBOT_ROOT}/logs/navigation_stack"
PID_DIR="${ROBOT_ROOT}/run/navigation_stack"

start_process() {
  local name="$1"
  local command="$2"
  local pid_file="${PID_DIR}/${name}.pid"
  local log_file="${LOG_DIR}/${name}.log"
  if [[ -f "${pid_file}" ]] && kill -0 "$(<"${pid_file}")" 2>/dev/null; then
    echo "${name} is already running"
    return 0
  fi
  nohup setsid bash -lc "set -e; source '${ROS_SETUP}'; source '${CATKIN_SETUP}'; ${command}" >"${log_file}" 2>&1 &
  echo "$!" >"${pid_file}"
  echo "Started ${name}"
}

stop_process() {
  local name="$1"
  local pid_file="${PID_DIR}/${name}.pid"
  [[ -f "${pid_file}" ]] || return 0
  local pid
  pid="$(<"${pid_file}")"
  kill -- "-${pid}" 2>/dev/null || kill "${pid}" 2>/dev/null || true
  sleep 1
  kill -9 -- "-${pid}" 2>/dev/null || kill -9 "${pid}" 2>/dev/null || true
  rm -f "${pid_file}"
}

case "${ACTION}" in
  start)
    [[ -f "${MAP_FILE}" ]] || { echo "Navigation map not found: ${MAP_FILE}" >&2; exit 1; }
    [[ -f "${LAUNCH_FILE}" ]] || { echo "Navigation launch not found: ${LAUNCH_FILE}" >&2; exit 1; }
    [[ -f "${NAVIGATOR}" ]] || { echo "Navigator adapter not found: ${NAVIGATOR}" >&2; exit 1; }
    mkdir -p "${LOG_DIR}" "${PID_DIR}"
    start_process "navigation" "NAVIGATION_MAP_FILE='${MAP_FILE}' roslaunch '${LAUNCH_FILE}' map_file:='${MAP_FILE}'"
    sleep 3
    start_process "navigator_adapter" "exec /usr/bin/python '${NAVIGATOR}' _command_topic:=/navigation_cmd _status_topic:=/navigation_status _goal_topic:=/navigation/goal_pose"
    ;;
  stop)
    stop_process "navigator_adapter"
    stop_process "navigation"
    ;;
  restart)
    "$0" stop
    "$0" start
    ;;
  status)
    for name in navigation navigator_adapter; do
      pid_file="${PID_DIR}/${name}.pid"
      if [[ -f "${pid_file}" ]] && kill -0 "$(<"${pid_file}")" 2>/dev/null; then echo "${name}: running"; else echo "${name}: stopped"; fi
    done
    ;;
  *) echo "Usage: $0 {start|stop|restart|status}" >&2; exit 1 ;;
esac

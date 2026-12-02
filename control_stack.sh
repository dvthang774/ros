#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CONFIG_FILE="${SESSION_CONFIG_FILE:-${ROOT_DIR}/session.env}"
ROBOT_DIR="${ROOT_DIR}/robot"
ROBOT_SCRIPT_DIR="${ROBOT_DIR}/scripts"
START_KOBUKI_SCRIPT="${ROBOT_SCRIPT_DIR}/start_kobuki_control.sh"
STOP_KOBUKI_SCRIPT="${ROBOT_SCRIPT_DIR}/stop_kobuki_control.sh"
OLLAMA_COMPOSE_FILE="${ROOT_DIR}/docker/compose.ollama.yml"
BACKEND_COMPOSE_FILE="${ROOT_DIR}/docker/compose.backend.yml"
LOG_DIR="${ROOT_DIR}/logs"

CLI_START_OLLAMA="${START_OLLAMA-}"
START_OLLAMA="${START_OLLAMA:-1}"
START_BACKEND="${START_BACKEND:-1}"
START_ROS_STACK="${START_ROS_STACK:-1}"
START_CAMERA="${START_CAMERA:-0}"
START_DEPTH_SCAN="${START_DEPTH_SCAN:-0}"
START_MISSION_STACK="${START_MISSION_STACK:-0}"
START_MAPPING="${START_MAPPING:-0}"
MAPPING_LAUNCH_FILE="${MAPPING_LAUNCH_FILE:-${ROBOT_DIR}/launch/camera_02_mapping.launch}"
CAMERA_LAUNCH_CMD="${CAMERA_LAUNCH_CMD:-roslaunch astra_camera multi_astra2.launch}"
TMUX_CAMERA_SESSION="${TMUX_CAMERA_SESSION:-kobuki_camera}"
TMUX_MAPPING_SESSION="${TMUX_MAPPING_SESSION:-kobuki_mapping}"
KOBUKI_START_MODE="${KOBUKI_START_MODE:-tmux}"

if [[ -f "${CONFIG_FILE}" ]]; then
  set -a
  # shellcheck disable=SC1090
  source "${CONFIG_FILE}"
  set +a
fi

if [[ -n "${CLI_START_OLLAMA}" ]]; then
  START_OLLAMA="${CLI_START_OLLAMA}"
fi

usage() {
  cat <<'EOF'
Usage:
  ./control_stack.sh start
  ./control_stack.sh stop
  ./control_stack.sh restart
  ./control_stack.sh status

Useful env vars:
  START_OLLAMA=1|0
  START_BACKEND=1|0
  START_ROS_STACK=1|0
  START_CAMERA=1|0
  START_DEPTH_SCAN=1|0
  START_MISSION_STACK=1|0
  START_MAPPING=1|0
  MAPPING_LAUNCH_FILE=/absolute/path/to/launchfile.launch
  CAMERA_LAUNCH_CMD='roslaunch astra_camera multi_astra2.launch'
  KOBUKI_START_MODE=tmux|background|terminal|auto
  SESSION_CONFIG_FILE=/absolute/path/to/session.env
EOF
}

need_cmd() {
  local cmd="$1"
  if ! command -v "${cmd}" >/dev/null 2>&1; then
    echo "Missing required command: ${cmd}" >&2
    exit 1
  fi
}

ensure_log_dir() {
  mkdir -p "${LOG_DIR}"
}

tmux_has_session() {
  local session_name="$1"
  tmux has-session -t "${session_name}" 2>/dev/null
}

start_tmux_session() {
  local session_name="$1"
  local workdir="$2"
  local command_body="$3"

  need_cmd tmux
  ensure_log_dir

  if tmux_has_session "${session_name}"; then
    echo "tmux session already running: ${session_name}"
    return 0
  fi

  tmux new-session -d -s "${session_name}" "cd '${workdir}' && bash -lc '${command_body}'"
  echo "Started tmux session: ${session_name}"
}

stop_tmux_session() {
  local session_name="$1"

  if ! command -v tmux >/dev/null 2>&1; then
    return 0
  fi

  if tmux_has_session "${session_name}"; then
    tmux kill-session -t "${session_name}"
    echo "Stopped tmux session: ${session_name}"
  fi
}

start_ollama() {
  if [[ "${START_OLLAMA}" != "1" ]]; then
    return 0
  fi
  need_cmd docker
  docker compose -f "${OLLAMA_COMPOSE_FILE}" up -d
}

stop_ollama() {
  if [[ "${START_OLLAMA}" != "1" ]]; then
    return 0
  fi
  if command -v docker >/dev/null 2>&1; then
    docker compose -f "${OLLAMA_COMPOSE_FILE}" down || true
  fi
}

start_backend() {
  if [[ "${START_BACKEND}" != "1" ]]; then
    return 0
  fi
  need_cmd docker
  docker compose -f "${BACKEND_COMPOSE_FILE}" up -d --build
}

stop_backend() {
  if [[ "${START_BACKEND}" != "1" ]]; then
    return 0
  fi
  if command -v docker >/dev/null 2>&1; then
    docker compose -f "${BACKEND_COMPOSE_FILE}" down || true
  fi
}

start_ros_stack() {
  if [[ "${START_ROS_STACK}" != "1" ]]; then
    return 0
  fi
  if [[ ! -x "${START_KOBUKI_SCRIPT}" ]]; then
    echo "ROS start script is not executable: ${START_KOBUKI_SCRIPT}" >&2
    exit 1
  fi
  if [[ "${START_MAPPING}" == "1" ]]; then
    START_DEPTH_SCAN=0
  fi
  START_DEPTH_SCAN="${START_DEPTH_SCAN}" \
  START_MISSION_STACK="${START_MISSION_STACK}" \
  KOBUKI_START_MODE="${KOBUKI_START_MODE}" \
  "${START_KOBUKI_SCRIPT}"
}

stop_ros_stack() {
  if [[ "${START_ROS_STACK}" != "1" ]]; then
    return 0
  fi
  if [[ -x "${STOP_KOBUKI_SCRIPT}" ]]; then
    "${STOP_KOBUKI_SCRIPT}" || true
  fi
}

start_camera() {
  if [[ "${START_CAMERA}" != "1" ]]; then
    return 0
  fi
  start_tmux_session "${TMUX_CAMERA_SESSION}" "${ROOT_DIR}" "${CAMERA_LAUNCH_CMD}"
}

stop_camera() {
  stop_tmux_session "${TMUX_CAMERA_SESSION}"
  pkill -f "roslaunch astra_camera astra.launch" 2>/dev/null || true
  pkill -f "roslaunch astra_camera multi_astra2.launch" 2>/dev/null || true
}

start_mapping() {
  if [[ "${START_MAPPING}" != "1" ]]; then
    return 0
  fi
  if [[ ! -f "${MAPPING_LAUNCH_FILE}" ]]; then
    echo "Mapping launch file not found: ${MAPPING_LAUNCH_FILE}" >&2
    exit 1
  fi
  start_tmux_session "${TMUX_MAPPING_SESSION}" "${ROOT_DIR}" "roslaunch '${MAPPING_LAUNCH_FILE}'"
}

stop_mapping() {
  stop_tmux_session "${TMUX_MAPPING_SESSION}"
  pkill -f "slam_gmapping" 2>/dev/null || true
  pkill -f "roslaunch ${MAPPING_LAUNCH_FILE}" 2>/dev/null || true
}

show_status() {
  echo "Control stack status"
  echo "Date: 2026-07-25"
  echo

  if command -v docker >/dev/null 2>&1; then
    echo "Docker containers:"
    docker ps --format 'table {{.Names}}\t{{.Status}}' | grep -E 'ros-ollama|ros-backend' || true
    echo
  fi

  if command -v tmux >/dev/null 2>&1; then
    echo "tmux sessions:"
    tmux ls 2>/dev/null | grep -E 'kobuki_|'"${TMUX_CAMERA_SESSION}"'|'"${TMUX_MAPPING_SESSION}"'' || true
    echo
  fi

  echo "ROS nodes:"
  bash -lc "
    set +u
    source '/opt/ros/kinetic/setup.bash' >/dev/null 2>&1 || exit 0
    if [[ -f '${ROOT_DIR}/devel/setup.bash' ]]; then
      source '${ROOT_DIR}/devel/setup.bash' >/dev/null 2>&1 || true
    fi
    if command -v rosnode >/dev/null 2>&1; then
      rosnode list 2>/dev/null | grep -E 'mobile_base|rosbridge|task_dispatcher|slam_gmapping|depthimage_to_laserscan' || true
    else
      echo 'rosnode not found in PATH'
    fi
  "
}

start_all() {
  start_ollama
  start_backend
  start_ros_stack
  start_camera
  start_mapping
  show_status
}

stop_all() {
  stop_mapping
  stop_camera
  stop_ros_stack
  stop_backend
  stop_ollama
}

main() {
  local action="${1:-start}"

  case "${action}" in
    start)
      start_all
      ;;
    stop)
      stop_all
      ;;
    restart)
      stop_all
      start_all
      ;;
    status)
      show_status
      ;;
    help|-h|--help)
      usage
      ;;
    *)
      echo "Unknown action: ${action}" >&2
      usage >&2
      exit 1
      ;;
  esac
}

main "$@"

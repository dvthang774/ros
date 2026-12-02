#!/usr/bin/env bash
set -euo pipefail

ACTION="${1:-start}"
HOME_DIR="${HOME}"
UBUNTU_RUNTIME_ENV="${UBUNTU_RUNTIME_ENV:-${HOME_DIR}/turtlebot/runtime.env}"

# Keep a persistent robot-side runtime profile for direct Ubuntu starts. Values
# already supplied by the Mac operator launcher remain authoritative.
if [[ -f "${UBUNTU_RUNTIME_ENV}" ]]; then
  set -a
  # shellcheck disable=SC1090
  source "${UBUNTU_RUNTIME_ENV}"
  set +a
fi

ROS_SETUP="${ROS_SETUP:-/opt/ros/kinetic/setup.bash}"
CATKIN_SETUP="${CATKIN_SETUP:-${HOME_DIR}/catkin_ws/devel/setup.bash}"
ROS_STACK_SCRIPT="${ROS_STACK_SCRIPT:-${HOME_DIR}/turtlebot/start_kobuki_control.sh}"
ROS_STOP_SCRIPT="${ROS_STOP_SCRIPT:-${HOME_DIR}/turtlebot/stop_kobuki_control.sh}"
CAMERA_LAUNCH_CMD="${CAMERA_LAUNCH_CMD:-source /opt/ros/kinetic/setup.bash && source ${HOME_DIR}/catkin_ws/devel/setup.bash && roslaunch ${HOME_DIR}/robot/launch/camera_with_mount.launch}"
MAPPING_LAUNCH_CMD="${MAPPING_LAUNCH_CMD:-source /opt/ros/kinetic/setup.bash && source ${HOME_DIR}/catkin_ws/devel/setup.bash && roslaunch ${HOME_DIR}/robot/launch/camera_02_mapping.launch}"
LOG_DIR="${LOG_DIR:-${HOME_DIR}/turtlebot/logs}"
START_CAMERA="${START_CAMERA:-1}"
START_CAMERA_MJPEG="${START_CAMERA_MJPEG:-0}"
START_CAMERA_GATEWAY="${START_CAMERA_GATEWAY:-0}"
START_GESTURE_CAMERA2="${START_GESTURE_CAMERA2:-0}"
START_DEPTH_SCAN="${START_DEPTH_SCAN:-1}"
START_MISSION_STACK="${START_MISSION_STACK:-0}"
START_ARM="${START_ARM:-0}"
ARM_MOCK_ENABLED="${ARM_MOCK_ENABLED:-1}"
ARM_SERIAL_PORT="${ARM_SERIAL_PORT:-/dev/serial/by-id/usb-FTDI_USB__-__Serial_Converter_FT3WHSXA-if00-port0}"
START_MAPPING="${START_MAPPING:-1}"
KOBUKI_START_MODE="${KOBUKI_START_MODE:-background}"
CAMERA_MOUNT_Z="${CAMERA_MOUNT_Z:-0.60}"
TMUX_CAMERA_SESSION="${TMUX_CAMERA_SESSION:-kobuki_camera}"
TMUX_CAMERA_MJPEG_SESSION="${TMUX_CAMERA_MJPEG_SESSION:-kobuki_camera_mjpeg}"
TMUX_CAMERA_GATEWAY_SESSION="${TMUX_CAMERA_GATEWAY_SESSION:-kobuki_camera_gateway}"
TMUX_CAMERA_GATEWAY_PUBLISHER_SESSION="${TMUX_CAMERA_GATEWAY_PUBLISHER_SESSION:-kobuki_camera_gateway_publisher}"
TMUX_MAPPING_SESSION="${TMUX_MAPPING_SESSION:-kobuki_mapping}"
CAMERA_LOG_FILE="${CAMERA_LOG_FILE:-${LOG_DIR}/camera.log}"
CAMERA_MJPEG_SCRIPT="${CAMERA_MJPEG_SCRIPT:-${HOME_DIR}/robot/scripts/operations/start_camera_mjpeg_stream.sh}"
CAMERA_MJPEG_LOG_FILE="${CAMERA_MJPEG_LOG_FILE:-${LOG_DIR}/camera_mjpeg.log}"
CAMERA_GATEWAY_SCRIPT="${CAMERA_GATEWAY_SCRIPT:-${HOME_DIR}/robot/scripts/operations/start_mediamtx_gateway.sh}"
CAMERA_GATEWAY_PUBLISHER_SCRIPT="${CAMERA_GATEWAY_PUBLISHER_SCRIPT:-${HOME_DIR}/robot/scripts/operations/start_camera_gateway_publisher.sh}"
GESTURE_CAMERA2_SCRIPT="${GESTURE_CAMERA2_SCRIPT:-${HOME_DIR}/robot/scripts/operations/run_gesture_camera2_controller.sh}"
CAMERA_GATEWAY_LOG_FILE="${CAMERA_GATEWAY_LOG_FILE:-${LOG_DIR}/camera_gateway.log}"
CAMERA_GATEWAY_PUBLISHER_LOG_FILE="${CAMERA_GATEWAY_PUBLISHER_LOG_FILE:-${LOG_DIR}/camera_gateway_publisher.log}"
MAPPING_LOG_FILE="${MAPPING_LOG_FILE:-${LOG_DIR}/mapping.log}"
PID_DIR="${PID_DIR:-${LOG_DIR}/pids}"
CAMERA_GATEWAY_ROS_COMPRESSED_TOPIC="${CAMERA_GATEWAY_ROS_COMPRESSED_TOPIC:-/camera_01/rgb/image_raw/compressed}"
ROS_PYTHON_BIN="${ROS_PYTHON_BIN:-/usr/bin/python}"
export CAMERA_GATEWAY_ROS_COMPRESSED_TOPIC ROS_PYTHON_BIN

need_cmd() {
  local cmd="$1"
  if ! command -v "${cmd}" >/dev/null 2>&1; then
    echo "Missing required command: ${cmd}" >&2
    exit 1
  fi
}

tmux_has_session() {
  local session_name="$1"
  tmux has-session -t "${session_name}" 2>/dev/null
}

start_tmux_session() {
  local session_name="$1"
  local command_body="$2"

  need_cmd tmux
  if tmux_has_session "${session_name}"; then
    echo "tmux session already running: ${session_name}"
    return 0
  fi

  tmux new-session -d -s "${session_name}" "bash -lc 'set +u; ${command_body}'"
  echo "Started tmux session: ${session_name}"
}

start_background_process() {
  local process_name="$1"
  local log_file="$2"
  local command_body="$3"
  local pid_file="${PID_DIR}/${process_name}.pid"

  mkdir -p "${LOG_DIR}" "${PID_DIR}"
  if [[ -f "${pid_file}" ]]; then
    local existing_pid
    existing_pid="$(<"${pid_file}")"
    if kill -0 "${existing_pid}" 2>/dev/null; then
      echo "Background process already running: ${process_name} (pid ${existing_pid})"
      return 0
    fi
    rm -f "${pid_file}"
  fi

  nohup bash -lc "set +u; ${command_body}" > "${log_file}" 2>&1 &
  echo "$!" > "${pid_file}"
  echo "Started background process. Log: ${log_file}"
}

clear_pid_files() {
  rm -f \
    "${PID_DIR}/camera.pid" \
    "${PID_DIR}/camera-mjpeg.pid" \
    "${PID_DIR}/camera-gateway.pid" \
    "${PID_DIR}/camera-gateway-publisher.pid" \
    "${PID_DIR}/mapping.pid"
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

start_ros_stack() {
  if [[ ! -x "${ROS_STACK_SCRIPT}" ]]; then
    echo "ROS stack script not found or not executable: ${ROS_STACK_SCRIPT}" >&2
    exit 1
  fi

  if [[ "${START_MAPPING}" == "1" ]]; then
    START_DEPTH_SCAN=0
  fi

  START_DEPTH_SCAN="${START_DEPTH_SCAN}" \
  START_MISSION_STACK="${START_MISSION_STACK}" \
  START_ARM="${START_ARM}" \
  ARM_MOCK_ENABLED="${ARM_MOCK_ENABLED}" \
  ARM_SERIAL_PORT="${ARM_SERIAL_PORT}" \
  KOBUKI_START_MODE="${KOBUKI_START_MODE}" \
  "${ROS_STACK_SCRIPT}"
}

stop_ros_stack() {
  if [[ -x "${ROS_STOP_SCRIPT}" ]]; then
    "${ROS_STOP_SCRIPT}" || true
  fi
}

start_camera() {
  if [[ "${START_CAMERA}" != "1" ]]; then
    return 0
  fi
  if command -v tmux >/dev/null 2>&1; then
    start_tmux_session "${TMUX_CAMERA_SESSION}" "${CAMERA_LAUNCH_CMD}"
    return 0
  fi
  start_background_process "camera" "${CAMERA_LOG_FILE}" "${CAMERA_LAUNCH_CMD}"
}

stop_camera() {
  stop_tmux_session "${TMUX_CAMERA_SESSION}"
  pkill -f "roslaunch astra_camera astra.launch" 2>/dev/null || true
  pkill -f "roslaunch astra_camera multi_astra2.launch" 2>/dev/null || true
  pkill -f "roslaunch .*robot/launch/camera_with_mount.launch" 2>/dev/null || true
  rm -f "${PID_DIR}/camera.pid"
}

start_camera_mjpeg() {
  if [[ "${START_CAMERA_MJPEG}" != "1" ]]; then
    return 0
  fi
  if [[ ! -x "${CAMERA_MJPEG_SCRIPT}" ]]; then
    echo "Camera MJPEG script not found or not executable: ${CAMERA_MJPEG_SCRIPT}" >&2
    exit 1
  fi

  local mjpeg_command="${CAMERA_MJPEG_SCRIPT}"
  if command -v tmux >/dev/null 2>&1; then
    start_tmux_session "${TMUX_CAMERA_MJPEG_SESSION}" "${mjpeg_command}"
    return 0
  fi
  start_background_process "camera-mjpeg" "${CAMERA_MJPEG_LOG_FILE}" "${mjpeg_command}"
}

stop_camera_mjpeg() {
  stop_tmux_session "${TMUX_CAMERA_MJPEG_SESSION}"
  pkill -f "${CAMERA_MJPEG_SCRIPT}" 2>/dev/null || true
  pkill -f "ffmpeg.*mpjpeg.*camera_1.mjpg" 2>/dev/null || true
  rm -f "${PID_DIR}/camera-mjpeg.pid"
}

start_camera_gateway() {
  if [[ "${START_CAMERA_GATEWAY}" != "1" ]]; then
    return 0
  fi
  if [[ ! -x "${CAMERA_GATEWAY_SCRIPT}" ]]; then
    echo "Camera gateway script not found or not executable: ${CAMERA_GATEWAY_SCRIPT}" >&2
    exit 1
  fi
  if [[ ! -x "${CAMERA_GATEWAY_PUBLISHER_SCRIPT}" ]]; then
    echo "Camera gateway publisher script not found or not executable: ${CAMERA_GATEWAY_PUBLISHER_SCRIPT}" >&2
    exit 1
  fi

  local publisher_command
  publisher_command="source '${ROS_SETUP}'; if [[ -f '${CATKIN_SETUP}' ]]; then source '${CATKIN_SETUP}'; fi; export ROS_PYTHON_BIN='${ROS_PYTHON_BIN}'; exec '${CAMERA_GATEWAY_PUBLISHER_SCRIPT}'"

  if command -v tmux >/dev/null 2>&1; then
    start_tmux_session "${TMUX_CAMERA_GATEWAY_SESSION}" "${CAMERA_GATEWAY_SCRIPT}"
    sleep 2
    start_tmux_session "${TMUX_CAMERA_GATEWAY_PUBLISHER_SESSION}" "${publisher_command}"
    return 0
  fi

  start_background_process "camera-gateway" "${CAMERA_GATEWAY_LOG_FILE}" "${CAMERA_GATEWAY_SCRIPT}"
  sleep 2
  start_background_process "camera-gateway-publisher" "${CAMERA_GATEWAY_PUBLISHER_LOG_FILE}" "${publisher_command}"
}

stop_camera_gateway() {
  stop_tmux_session "${TMUX_CAMERA_GATEWAY_SESSION}"
  stop_tmux_session "${TMUX_CAMERA_GATEWAY_PUBLISHER_SESSION}"
  pkill -f "${CAMERA_GATEWAY_SCRIPT}" 2>/dev/null || true
  pkill -f "${CAMERA_GATEWAY_PUBLISHER_SCRIPT}" 2>/dev/null || true
  pkill -f "mediamtx" 2>/dev/null || true
  pkill -f "ffmpeg.*rtsp://127.0.0.1:8554/" 2>/dev/null || true
  rm -f "${PID_DIR}/camera-gateway.pid" "${PID_DIR}/camera-gateway-publisher.pid"
}

start_gesture_camera2() {
  if [[ "${START_GESTURE_CAMERA2}" != "1" ]]; then
    return 0
  fi
  if [[ ! -x "${GESTURE_CAMERA2_SCRIPT}" ]]; then
    echo "Gesture camera2 script not found or not executable: ${GESTURE_CAMERA2_SCRIPT}" >&2
    exit 1
  fi
  "${GESTURE_CAMERA2_SCRIPT}" start
}

stop_gesture_camera2() {
  if [[ -x "${GESTURE_CAMERA2_SCRIPT}" ]]; then
    "${GESTURE_CAMERA2_SCRIPT}" stop || true
  fi
}

start_mapping() {
  if [[ "${START_MAPPING}" != "1" ]]; then
    return 0
  fi
  local mapping_command="${MAPPING_LAUNCH_CMD}"
  if [[ "${mapping_command}" == *"camera_02_mapping.launch"* && "${mapping_command}" != *"camera_mount_z:="* ]]; then
    mapping_command="${mapping_command} camera_mount_z:=${CAMERA_MOUNT_Z}"
  fi
  if command -v tmux >/dev/null 2>&1; then
    start_tmux_session "${TMUX_MAPPING_SESSION}" "${mapping_command}"
    return 0
  fi
  start_background_process "mapping" "${MAPPING_LOG_FILE}" "${mapping_command}"
}

stop_mapping() {
  stop_tmux_session "${TMUX_MAPPING_SESSION}"
  pkill -f "camera_02_mapping.launch" 2>/dev/null || true
  pkill -f "lidar_mapping.launch" 2>/dev/null || true
  pkill -f "slam_gmapping" 2>/dev/null || true
  rm -f "${PID_DIR}/mapping.pid"
}

show_status() {
  echo "Ubuntu ROS stack status"
  echo

  if command -v tmux >/dev/null 2>&1; then
    echo "tmux sessions:"
    tmux ls 2>/dev/null | grep -E 'kobuki_|'"${TMUX_CAMERA_SESSION}"'|'"${TMUX_MAPPING_SESSION}"'' || true
    echo
  fi

  echo "ROS nodes:"
  bash -lc "
    set +u
    source '${ROS_SETUP}' >/dev/null 2>&1 || exit 0
    source '${CATKIN_SETUP}' >/dev/null 2>&1 || true
    if command -v rosnode >/dev/null 2>&1; then
      rosnode list 2>/dev/null | grep -E 'mobile_base|cmd_vel_mux|dynamixel_manager|manipulation_adapter|target_follower|rosbridge|task_dispatcher|astra|slam_gmapping|depthimage_to_laserscan' || true
    else
      echo 'rosnode not found in PATH'
    fi
  "

  echo
  echo "Control topics:"
  bash -lc "
    set +u
    source '${ROS_SETUP}' >/dev/null 2>&1 || exit 0
    source '${CATKIN_SETUP}' >/dev/null 2>&1 || true
    if command -v rostopic >/dev/null 2>&1; then
      for topic in /cmd_vel_mux/input/teleop /cmd_vel_mux/input/navi /mobile_base/commands/velocity /manipulation_cmd; do
        if rostopic list 2>/dev/null | grep -qx \"\${topic}\"; then
          echo \"[available] \${topic}\"
        else
          echo \"[missing]   \${topic}\"
        fi
      done
    fi
  "

  if [[ "${START_CAMERA_MJPEG}" == "1" ]]; then
    echo
    echo "Camera MJPEG:"
    bash -lc "
      if command -v ss >/dev/null 2>&1; then
        ss -ltn 2>/dev/null | grep ':${CAMERA_MJPEG_PORT:-8091} ' || true
      fi
    "
  fi

  if [[ "${START_CAMERA_GATEWAY}" == "1" ]]; then
    echo
    echo "Camera WebRTC gateway:"
    bash -lc "
      if command -v ss >/dev/null 2>&1; then
        ss -ltn 2>/dev/null | grep -E ':(8554|8889|8189) ' || true
      fi
    "
  fi

  if [[ "${START_GESTURE_CAMERA2}" == "1" ]]; then
    echo
    echo "Gesture camera2 controller:"
    if [[ -x "${GESTURE_CAMERA2_SCRIPT}" ]]; then
      "${GESTURE_CAMERA2_SCRIPT}" status || true
    fi
  fi
}

case "${ACTION}" in
  start)
    start_ros_stack
    start_camera
    start_camera_mjpeg
    start_camera_gateway
    start_gesture_camera2
    start_mapping
    show_status
    ;;
  stop)
  stop_mapping
  stop_gesture_camera2
  stop_camera_gateway
  stop_camera_mjpeg
  stop_camera
  stop_ros_stack
  clear_pid_files
    ;;
  restart)
    stop_mapping
    stop_camera_gateway
    stop_camera_mjpeg
    stop_camera
    stop_ros_stack
    start_ros_stack
    start_camera
    start_camera_mjpeg
    start_camera_gateway
    start_mapping
    show_status
    ;;
  status)
    show_status
    ;;
  *)
    echo "Usage: ./start_ubuntu_ros.sh {start|stop|restart|status}" >&2
    exit 1
    ;;
esac

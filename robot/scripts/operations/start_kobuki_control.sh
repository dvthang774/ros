#!/usr/bin/env bash
set -euo pipefail

ROS_SETUP="/opt/ros/kinetic/setup.bash"
CATKIN_SETUP="${HOME}/catkin_ws/devel/setup.bash"
TURTLEBOT_DIR="${HOME}/turtlebot"
DISPATCHER_SCRIPT="${TURTLEBOT_DIR}/task_dispatcher.py"
LOG_DIR="${TURTLEBOT_DIR}/logs"
BRINGUP_LAUNCH="turtlebot_bringup minimal.launch"
MISSION_STACK_LAUNCH="turtlebot mission_stack.launch"
ARM_LAUNCH="rchomeedu_arm arm.launch"
MANIPULATION_ADAPTER_SCRIPT="${HOME}/robot/scripts/manipulation/manipulation_adapter.py"
RUNTIME_MANAGER_SCRIPT="${HOME}/robot/scripts/operations/runtime_manager.py"
DEPTH_SCAN_LAUNCH="${HOME}/robot/launch/mapping/depth_scan.launch"
SYSTEM_PYTHON="/usr/bin/python"
START_MISSION_STACK="${START_MISSION_STACK:-0}"
START_ARM="${START_ARM:-0}"
ARM_MOCK_ENABLED="${ARM_MOCK_ENABLED:-1}"
START_DEPTH_SCAN="${START_DEPTH_SCAN:-0}"
START_WEB_VIDEO_SERVER="${START_WEB_VIDEO_SERVER:-0}"
WEB_VIDEO_SERVER_PORT="${WEB_VIDEO_SERVER_PORT:-8080}"
KOBUKI_START_MODE="${KOBUKI_START_MODE:-auto}"
MANIPULATION_ADAPTER_LOG="${LOG_DIR}/manipulation_adapter.log"
ARM_MOTION_SPEED_RAD_SEC="${ARM_MOTION_SPEED_RAD_SEC:-0.25}"
ARM_MOTION_PUBLISH_RATE_HZ="${ARM_MOTION_PUBLISH_RATE_HZ:-20.0}"
ARM_SERIAL_PORT="${ARM_SERIAL_PORT:-/dev/serial/by-id/usb-FTDI_USB__-__Serial_Converter_FT3WHSXA-if00-port0}"

if [[ ! -f "${ROS_SETUP}" ]]; then
  echo "ROS setup file not found: ${ROS_SETUP}" >&2
  exit 1
fi

if [[ ! -f "${CATKIN_SETUP}" ]]; then
  echo "Catkin setup file not found: ${CATKIN_SETUP}" >&2
  exit 1
fi

if [[ ! -f "${DISPATCHER_SCRIPT}" ]]; then
  echo "Dispatcher script not found: ${DISPATCHER_SCRIPT}" >&2
  exit 1
fi

if [[ "${START_ARM}" == "1" && ! -f "${MANIPULATION_ADAPTER_SCRIPT}" ]]; then
  echo "Manipulation adapter not found: ${MANIPULATION_ADAPTER_SCRIPT}" >&2
  exit 1
fi

if [[ ! -f "${RUNTIME_MANAGER_SCRIPT}" ]]; then
  echo "Runtime manager not found: ${RUNTIME_MANAGER_SCRIPT}" >&2
  exit 1
fi

if [[ ! -x "${SYSTEM_PYTHON}" ]]; then
  echo "System python not found: ${SYSTEM_PYTHON}" >&2
  exit 1
fi

mkdir -p "${LOG_DIR}"

build_env_command() {
  local body="$1"
  printf "set +u && unset CONDA_PREFIX CONDA_DEFAULT_ENV CONDA_EXE CONDA_PROMPT_MODIFIER PYTHONHOME PYTHONPATH && export PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin && source '%s' && source '%s' && %s" "${ROS_SETUP}" "${CATKIN_SETUP}" "${body}"
}

arm_launch_command() {
  printf "arm_port='%s'; if [[ ! -e \"\${arm_port}\" ]]; then echo \"Arm serial alias not found: \${arm_port}; falling back to /dev/ttyUSB0\"; arm_port=/dev/ttyUSB0; fi; if rosnode list 2>/dev/null | grep -qx '/dynamixel_manager'; then echo 'Dynamixel arm already running'; else roslaunch %s pan_tilt_port/port_name:=\"\${arm_port}\"; fi" "${ARM_SERIAL_PORT}" "${ARM_LAUNCH}"
}

manipulation_adapter_command() {
  printf "if rosnode list 2>/dev/null | grep -qx '/manipulation_adapter'; then echo 'Manipulation adapter already running'; else exec '%s' '%s' _command_topic:=/manipulation_cmd _status_topic:=/manipulation_status _mock_enabled:=%s _motion_speed_rad_sec:=%s _motion_publish_rate_hz:=%s; fi" "${SYSTEM_PYTHON}" "${MANIPULATION_ADAPTER_SCRIPT}" "${ARM_MOCK_ENABLED}" "${ARM_MOTION_SPEED_RAD_SEC}" "${ARM_MOTION_PUBLISH_RATE_HZ}"
}

start_arm_terminals() {
  if [[ "${START_ARM}" != "1" ]]; then
    return 0
  fi

  open_terminal \
    "Dynamixel Arm" \
    "$(build_env_command "$(arm_launch_command)")" || true
  sleep 2
  open_terminal \
    "Arm Adapter" \
    "$(build_env_command "$(manipulation_adapter_command)")" || true
}

open_terminal() {
  local title="$1"
  local command="$2"

  if [[ -z "${DISPLAY:-}" ]]; then
    return 1
  fi

  if command -v gnome-terminal >/dev/null 2>&1; then
    gnome-terminal -- bash -lc "printf '\033]0;%s\007' '${title}'; ${command}; exec bash"
    return
  fi

  if command -v x-terminal-emulator >/dev/null 2>&1; then
    x-terminal-emulator -T "${title}" -e bash -lc "${command}; exec bash"
    return
  fi

  return 1
}

start_with_tmux() {
  if ! command -v tmux >/dev/null 2>&1; then
    return 1
  fi

  tmux new-session -d -s kobuki_bringup "bash -lc \"$(build_env_command "roslaunch ${BRINGUP_LAUNCH}")\""
  sleep 2
  tmux new-session -d -s kobuki_rosbridge "bash -lc \"$(build_env_command "roslaunch rosbridge_server rosbridge_websocket.launch")\""
  sleep 1
  tmux new-session -d -s kobuki_dispatcher "bash -lc \"$(build_env_command "cd '${TURTLEBOT_DIR}' && '${SYSTEM_PYTHON}' task_dispatcher.py _cmd_vel_topic:=/cmd_vel_mux/input/navi")\""
  tmux new-session -d -s kobuki_runtime_manager "bash -lc \"$(build_env_command "exec '${SYSTEM_PYTHON}' '${RUNTIME_MANAGER_SCRIPT}'")\""
  if [[ "${START_WEB_VIDEO_SERVER}" == "1" ]]; then
    sleep 1
    tmux new-session -d -s kobuki_web_video_server "bash -lc \"$(build_env_command "rosrun web_video_server web_video_server _port:=${WEB_VIDEO_SERVER_PORT}")\""
  fi
  if [[ "${START_DEPTH_SCAN}" == "1" ]]; then
    sleep 1
    tmux new-session -d -s kobuki_depth_scan "bash -lc \"$(build_env_command "roslaunch '${DEPTH_SCAN_LAUNCH}'")\""
  fi
  if [[ "${START_ARM}" == "1" ]]; then
    sleep 1
    tmux new-session -d -s kobuki_arm "bash -lc \"$(build_env_command "$(arm_launch_command)")\""
    sleep 2
    tmux new-session -d -s kobuki_arm_adapter "bash -lc \"$(build_env_command "$(manipulation_adapter_command)")\""
  fi
  if [[ "${START_MISSION_STACK}" == "1" ]]; then
    sleep 1
    tmux new-session -d -s kobuki_mission "bash -lc \"$(build_env_command "roslaunch ${MISSION_STACK_LAUNCH} arm_mock_enabled:=${ARM_MOCK_ENABLED} start_manipulation:=false")\""
  fi
  echo "Started tmux sessions: kobuki_bringup, kobuki_rosbridge, kobuki_dispatcher, kobuki_runtime_manager"
  if [[ "${START_WEB_VIDEO_SERVER}" == "1" ]]; then
    echo "Started tmux session: kobuki_web_video_server"
  fi
  if [[ "${START_DEPTH_SCAN}" == "1" ]]; then
    echo "Started tmux session: kobuki_depth_scan"
  fi
  if [[ "${START_ARM}" == "1" ]]; then
    echo "Started tmux session: kobuki_arm"
    echo "Started tmux session: kobuki_arm_adapter"
  fi
  if [[ "${START_MISSION_STACK}" == "1" ]]; then
    echo "Started tmux session: kobuki_mission"
  fi
  echo "Attach with: tmux attach -t kobuki_bringup"
  echo "Attach with: tmux attach -t kobuki_rosbridge"
  echo "Attach with: tmux attach -t kobuki_dispatcher"
  echo "Attach with: tmux attach -t kobuki_runtime_manager"
  if [[ "${START_WEB_VIDEO_SERVER}" == "1" ]]; then
    echo "Attach with: tmux attach -t kobuki_web_video_server"
  fi
  if [[ "${START_DEPTH_SCAN}" == "1" ]]; then
    echo "Attach with: tmux attach -t kobuki_depth_scan"
  fi
  if [[ "${START_ARM}" == "1" ]]; then
    echo "Attach with: tmux attach -t kobuki_arm"
    echo "Attach with: tmux attach -t kobuki_arm_adapter"
  fi
  if [[ "${START_MISSION_STACK}" == "1" ]]; then
    echo "Attach with: tmux attach -t kobuki_mission"
  fi
  return 0
}

start_in_background() {
  nohup bash -lc "$(build_env_command "roslaunch ${BRINGUP_LAUNCH}")" \
    > "${LOG_DIR}/turtlebot_bringup.log" 2>&1 &
  sleep 2
  nohup bash -lc "$(build_env_command "roslaunch rosbridge_server rosbridge_websocket.launch")" \
    > "${LOG_DIR}/rosbridge.log" 2>&1 &
  sleep 1
  nohup bash -lc "$(build_env_command "cd '${TURTLEBOT_DIR}' && '${SYSTEM_PYTHON}' task_dispatcher.py _cmd_vel_topic:=/cmd_vel_mux/input/navi")" \
    > "${LOG_DIR}/task_dispatcher.log" 2>&1 &
  nohup bash -lc "$(build_env_command "exec '${SYSTEM_PYTHON}' '${RUNTIME_MANAGER_SCRIPT}'")" \
    > "${LOG_DIR}/runtime_manager.log" 2>&1 &
  if [[ "${START_ARM}" == "1" ]]; then
    sleep 1
    nohup bash -lc "$(build_env_command "$(arm_launch_command)")" \
      > "${LOG_DIR}/arm.log" 2>&1 &
    sleep 2
    nohup bash -lc "$(build_env_command "$(manipulation_adapter_command)")" \
      > "${MANIPULATION_ADAPTER_LOG}" 2>&1 &
  fi
  if [[ "${START_WEB_VIDEO_SERVER}" == "1" ]]; then
    sleep 1
    nohup bash -lc "$(build_env_command "rosrun web_video_server web_video_server _port:=${WEB_VIDEO_SERVER_PORT}")" \
      > "${LOG_DIR}/web_video_server.log" 2>&1 &
  fi
  if [[ "${START_DEPTH_SCAN}" == "1" ]]; then
    sleep 1
    nohup bash -lc "$(build_env_command "roslaunch '${DEPTH_SCAN_LAUNCH}'")" \
      > "${LOG_DIR}/depth_scan.log" 2>&1 &
  fi
  if [[ "${START_MISSION_STACK}" == "1" ]]; then
    sleep 1
    nohup bash -lc "$(build_env_command "roslaunch ${MISSION_STACK_LAUNCH} arm_mock_enabled:=${ARM_MOCK_ENABLED} start_manipulation:=false")" \
      > "${LOG_DIR}/mission_stack.log" 2>&1 &
  fi

  echo "Started background processes."
  echo "Logs:"
  echo "  ${LOG_DIR}/turtlebot_bringup.log"
  echo "  ${LOG_DIR}/task_dispatcher.log"
  echo "  ${LOG_DIR}/rosbridge.log"
  echo "  ${LOG_DIR}/runtime_manager.log"
  if [[ "${START_WEB_VIDEO_SERVER}" == "1" ]]; then
    echo "  ${LOG_DIR}/web_video_server.log"
  fi
  if [[ "${START_DEPTH_SCAN}" == "1" ]]; then
    echo "  ${LOG_DIR}/depth_scan.log"
  fi
  if [[ "${START_MISSION_STACK}" == "1" ]]; then
    echo "  ${LOG_DIR}/mission_stack.log"
  fi
  if [[ "${START_ARM}" == "1" ]]; then
    echo "  ${LOG_DIR}/arm.log"
    echo "  ${MANIPULATION_ADAPTER_LOG}"
  fi
}

case "${KOBUKI_START_MODE}" in
  terminal)
    if open_terminal \
      "TurtleBot Bringup" \
      "$(build_env_command "roslaunch ${BRINGUP_LAUNCH}")"; then
      sleep 2
      if open_terminal \
        "ROSBridge WebSocket" \
        "$(build_env_command "roslaunch rosbridge_server rosbridge_websocket.launch")"; then
        sleep 1
        if open_terminal \
          "Kobuki Dispatcher" \
          "$(build_env_command "cd '${TURTLEBOT_DIR}' && '${SYSTEM_PYTHON}' task_dispatcher.py _cmd_vel_topic:=/cmd_vel_mux/input/navi")"; then
          start_arm_terminals
          if [[ "${START_WEB_VIDEO_SERVER}" == "1" ]]; then
            sleep 1
            open_terminal \
              "Web Video Server" \
              "$(build_env_command "rosrun web_video_server web_video_server _port:=${WEB_VIDEO_SERVER_PORT}")" || true
          fi
          if [[ "${START_DEPTH_SCAN}" == "1" ]]; then
            sleep 1
            open_terminal \
              "Depth Scan" \
              "$(build_env_command "roslaunch '${DEPTH_SCAN_LAUNCH}'")" || true
          fi
          if [[ "${START_MISSION_STACK}" == "1" ]]; then
            sleep 1
            open_terminal \
              "Mission Stack" \
              "$(build_env_command "roslaunch ${MISSION_STACK_LAUNCH} arm_mock_enabled:=${ARM_MOCK_ENABLED} start_manipulation:=false")" || true
          fi
          exit 0
        fi
      fi
    fi
    echo "Unable to open terminal windows for Kobuki stack." >&2
    exit 1
    ;;
  tmux)
    if start_with_tmux; then
      exit 0
    fi
    echo "tmux is not available." >&2
    exit 1
    ;;
  background)
    start_in_background
    ;;
  auto)
    if open_terminal \
      "TurtleBot Bringup" \
      "$(build_env_command "roslaunch ${BRINGUP_LAUNCH}")"; then
      sleep 2
      if open_terminal \
        "ROSBridge WebSocket" \
        "$(build_env_command "roslaunch rosbridge_server rosbridge_websocket.launch")"; then
        sleep 1
        if open_terminal \
          "Kobuki Dispatcher" \
          "$(build_env_command "cd '${TURTLEBOT_DIR}' && '${SYSTEM_PYTHON}' task_dispatcher.py _cmd_vel_topic:=/cmd_vel_mux/input/navi")"; then
          start_arm_terminals
          if [[ "${START_WEB_VIDEO_SERVER}" == "1" ]]; then
            sleep 1
            open_terminal \
              "Web Video Server" \
              "$(build_env_command "rosrun web_video_server web_video_server _port:=${WEB_VIDEO_SERVER_PORT}")" || true
          fi
          if [[ "${START_DEPTH_SCAN}" == "1" ]]; then
            sleep 1
            open_terminal \
              "Depth Scan" \
              "$(build_env_command "roslaunch '${DEPTH_SCAN_LAUNCH}'")" || true
          fi
          if [[ "${START_MISSION_STACK}" == "1" ]]; then
            sleep 1
            open_terminal \
              "Mission Stack" \
              "$(build_env_command "roslaunch ${MISSION_STACK_LAUNCH} arm_mock_enabled:=${ARM_MOCK_ENABLED} start_manipulation:=false")" || true
          fi
          exit 0
        fi
      fi
    fi

    if start_with_tmux; then
      exit 0
    fi

    start_in_background
    ;;
  *)
    echo "Unsupported KOBUKI_START_MODE: ${KOBUKI_START_MODE}" >&2
    echo "Supported values: auto, terminal, tmux, background" >&2
    exit 1
    ;;
esac

#!/usr/bin/env bash
set -euo pipefail

TURTLEBOT_DIR="${HOME}/turtlebot"
LOG_DIR="${TURTLEBOT_DIR}/logs"
TMUX_SESSIONS=(
  "kobuki_bringup"
  "kobuki_rosbridge"
  "kobuki_dispatcher"
  "kobuki_runtime_manager"
  "kobuki_web_video_server"
  "kobuki_depth_scan"
  "kobuki_mission"
  "kobuki_arm"
  "kobuki_arm_adapter"
  "kobuki_camera"
  "kobuki_camera_mjpeg"
  "kobuki_camera_gateway"
  "kobuki_camera_gateway_publisher"
  "kobuki_mapping"
)

stop_tmux_sessions() {
  if ! command -v tmux >/dev/null 2>&1; then
    return 0
  fi

  local session
  for session in "${TMUX_SESSIONS[@]}"; do
    tmux has-session -t "${session}" 2>/dev/null && tmux kill-session -t "${session}"
  done
}

stop_processes() {
  # Kill both roslaunch's Python parent and the shell wrapper. Killing only the
  # nodelet leaves the roslaunch parent alive, so the next start creates a
  # second manager with the same node names.
  pkill -TERM -f "/opt/ros/kinetic/bin/roslaunch turtlebot_bringup minimal.launch" 2>/dev/null || true
  pkill -TERM -f "bash -lc.*roslaunch turtlebot_bringup minimal.launch" 2>/dev/null || true
  sleep 1
  pkill -KILL -f "/opt/ros/kinetic/bin/roslaunch turtlebot_bringup minimal.launch" 2>/dev/null || true
  pkill -KILL -f "bash -lc.*roslaunch turtlebot_bringup minimal.launch" 2>/dev/null || true
  pkill -f "roslaunch turtlebot_bringup minimal.launch" 2>/dev/null || true
  pkill -f "roslaunch rosbridge_server rosbridge_websocket.launch" 2>/dev/null || true
  pkill -f "rosrun web_video_server web_video_server" 2>/dev/null || true
  pkill -f "roslaunch ${HOME}/robot/launch/mapping/depth_scan.launch" 2>/dev/null || true
  pkill -f "roslaunch astra_camera astra.launch" 2>/dev/null || true
  pkill -f "roslaunch astra_camera multi_astra2.launch" 2>/dev/null || true
  pkill -f "roslaunch .*robot/launch/camera_with_mount.launch" 2>/dev/null || true
  pkill -f "start_camera_mjpeg_stream.sh" 2>/dev/null || true
  pkill -f "start_mediamtx_gateway.sh" 2>/dev/null || true
  pkill -f "start_camera_gateway_publisher.sh" 2>/dev/null || true
  pkill -f "mediamtx" 2>/dev/null || true
  pkill -f "ffmpeg.*mpjpeg.*camera_1.mjpg" 2>/dev/null || true
  pkill -f "ffmpeg.*rtsp://127.0.0.1:8554/" 2>/dev/null || true
  pkill -f "roslaunch ${HOME}/robot/launch/mapping/camera_02_mapping.launch" 2>/dev/null || true
  pkill -f "roslaunch ${HOME}/robot/launch/mapping/lidar_mapping.launch" 2>/dev/null || true
  pkill -f "roslaunch turtlebot mission_stack.launch" 2>/dev/null || true
  pkill -f "roslaunch rchomeedu_arm arm.launch" 2>/dev/null || true
  pkill -f "robot/scripts/manipulation/manipulation_adapter.py" 2>/dev/null || true
  pkill -f "dynamixel_controllers/controller_manager.py" 2>/dev/null || true
  pkill -f "task_dispatcher.py" 2>/dev/null || true
  pkill -f "robot/scripts/operations/runtime_manager.py" 2>/dev/null || true
  pkill -f "depthimage_to_laserscan" 2>/dev/null || true
  pkill -f "slam_gmapping" 2>/dev/null || true
  pkill -f "navigator_adapter.py" 2>/dev/null || true
  pkill -f "mission_orchestrator.py" 2>/dev/null || true
  pkill -f "object_localizer.py" 2>/dev/null || true
  pkill -f "mobile_base_nodelet_manager" 2>/dev/null || true
  pkill -f "camera_01_nodelet_manager" 2>/dev/null || true
  pkill -f "camera_02_nodelet_manager" 2>/dev/null || true
  pkill -f "kobuki_node/KobukiNodelet" 2>/dev/null || true
  pkill -f "rosmaster" 2>/dev/null || true
  pkill -f "rosout" 2>/dev/null || true
}

show_summary() {
  echo "Stopped Kobuki control stack."
  if [[ -d "${LOG_DIR}" ]]; then
    echo "Logs preserved in: ${LOG_DIR}"
  fi
}

stop_tmux_sessions
stop_processes
show_summary

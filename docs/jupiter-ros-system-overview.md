# Jupiter ROS System Overview

## Scope and Evidence

This overview was collected read-only from Jupiter `MU020044` on 2026-11-12. The source workspace is `~/catkin_ws/src`; the deployed operator runtime is under `~/robot` and `~/start_ubuntu_ros.sh`.

At inspection time, the ROS master was not running, so the live node graph and topic connections could not be verified. The runtime description below is based on launch files, startup scripts, manifests, and deployed node parameters.

## System Layers

### 1. Hardware and ROS 1 base

- ROS distribution: ROS Kinetic.
- Mobile base: Kobuki/TurtleBot bringup through `turtlebot_bringup minimal.launch`.
- Base command arbitration: `cmd_vel_mux`.
- Odometry and base sensors: published by the Kobuki driver.
- Base command priorities in the original mux configuration:
  - safety controller: priority `10`, timeout `0.2s`;
  - teleoperation: priority `7`, timeout `1.0s`;
  - switch: priority `6`, timeout `1.0s`;
  - navigation: priority `5`, timeout `1.0s`.

### 2. Cameras and depth mapping

`ros_astra_camera/launch/multi_astra2.launch` starts two Astra devices:

- device `#1` -> `camera_01`;
- device `#2` -> `camera_02`;
- both use separate nodelet managers and prefixes;
- depth processing is enabled by default;
- RGB/IR processing defaults are disabled in this legacy launch and should be set explicitly for WebUI or perception use.

The deployed runtime wraps this with `~/robot/launch/camera_with_mount.launch`, which adds a static transform:

```text
base_link -> camera_02_link
```

The deployed Camera 02 mapping launch uses:

```text
/camera_02/depth/image_rect_raw
/camera_02/depth/camera_info
        -> depthimage_to_laserscan
/scan (frame camera_02_link)
        -> gmapping
```

The WebUI/video pipeline uses the compressed RGB topic, normally:

```text
/camera_02/rgb/image_raw/compressed
```

The WebUI also exposes a guarded **ROS Runtime** panel for `camera`,
`depth_scan`, and `mapping`. The browser never runs SSH or shell commands: it
publishes JSON on `/robot_runtime_cmd`, while Jupiter's `runtime_manager.py`
validates the allowlisted feature/action and publishes latched state on
`/robot_runtime_status`.

Camera 02 mapping now includes the deployed files under
`~/robot/launch/mapping/` directly. This avoids the previous
`ResourceNotFound: turtlebot` error because this installation has
`turtlebot_bringup` but no registered `turtlebot` package.

### 3. Arm

The original arm package is `rc-home-edu-learn-ros/rchomeedu_arm`:

- controller: `dynamixel_controllers`;
- serial port in the original launch: `/dev/ttyUSB0`;
- baud rate: `1000000`;
- motor IDs: `1..5`;
- model observed in runtime: AX-12;
- joints: waist, shoulder, elbow, wrist, hand;
- command topics: `/waist_controller/command` through `/hand_controller/command`;
- feedback topics: `/waist_controller/state` through `/hand_controller/state`.

The deployed adapter receives structured commands on `/manipulation_cmd` and converts them into the five `std_msgs/Float64` joint command topics. It also publishes `/manipulation_status` and reads the five Dynamixel state topics.

Important: `arm.launch` is a legacy hardware launch and hardcodes `/dev/ttyUSB0`. The operator runtime should prefer the stable `/dev/serial/by-id/...FTDI...` path and must not start a second Dynamixel manager.

### 4. Gesture recognition

The legacy package `ros_hand_gesture_recognition` contains:

- `hand_sign_recognition.py` using a TFLite keypoint classifier;
- `sign_to_controller.py` converting labels into `Twist`;
- `hand_sign.launch` subscribing to `/image_raw` and publishing `/gesture/hand_sign`.

The legacy `sign_control.launch` is not the current WebUI gesture path. It includes the missing/old `my_cam` package and publishes to the obsolete `/robot_diff_drive_controller/cmd_vel`. It must not be used together with the current Kobuki `cmd_vel_mux` runtime without remapping and review.

The deployed runtime instead uses `~/robot/scripts/gesture/gesture_camera2_controller.py` with Camera 02 and defaults to:

```text
camera: /camera_02/rgb/image_raw/compressed
base output: /cmd_vel_mux/input/teleop
status: /gesture/status
```

This is a high-risk path because it shares the teleop input with keyboard control and therefore needs one control arbiter/lease.

### 5. Navigation, follow, and missions

The deployed follow stack starts:

- `target_follower` subscribing to `/follow_cmd` and `/vision/target_pose`;
- `object_localizer` subscribing to Camera 02 and publishing `/vision/target_pose`;
- `navigator_adapter` for `/navigation_cmd`;
- `mission_orchestrator` for multi-stage mission execution.

The intended follow path is:

```text
/follow_cmd
  -> object_localizer
  -> /vision/target_pose
  -> target_follower
  -> /cmd_vel_mux/input/navi
  -> cmd_vel_mux
  -> Kobuki
```

The deployed `run_follow_stack.sh` explicitly sets `target_follower` to `/cmd_vel_mux/input/navi`, which is correct. This must be preserved; follow must never publish to `/cmd_vel_mux/input/teleop`.

## Startup Composition

`~/start_ubuntu_ros.sh` composes the system in separate processes or tmux sessions:

1. Kobuki bringup, rosbridge, and `task_dispatcher` via `start_kobuki_control.sh`.
2. Camera pair via `camera_with_mount.launch`.
3. Mapping via `camera_02_mapping.launch`, or depth scan separately when mapping is disabled.
4. Optional MediaMTX/WebRTC gateway and ROS compressed-image publisher.
5. Optional gesture Camera 02 controller.
6. Optional arm launch/adapter.
7. Optional follow/mission stack.

The startup flags determine whether camera, mapping, depth scan, arm, gesture, mission, and gateway processes run. Operators must avoid starting the same launch twice because duplicate node names and duplicate hardware managers cause shutdowns or controller conflicts.

## Critical Findings

### A. Legacy and deployed paths are mixed

The catkin workspace contains many tutorial, simulator, TurtleBot, TurtleBot3, RPLidar, Astra, and old gesture packages. They are not one coherent launch stack. The deployed `~/robot` scripts are the current integration layer and should be treated as the source of operational truth.

### B. Task dispatcher default is unsafe for autonomous routing

`robot/scripts/bridge/task_dispatcher.py` defaults its output to `/cmd_vel_mux/input/teleop`. The current runtime must pass `_cmd_vel_topic:=/cmd_vel_mux/input/navi` for autonomous task execution, or this node can compete with WebUI teleop.

### C. Gesture and teleop share a base input

The deployed gesture controller defaults to `/cmd_vel_mux/input/teleop`. This is acceptable only with a single lease/arbiter and a heartbeat timeout. Keyboard, gesture, and task dispatcher must not publish independently without ownership rules.

### D. Arm transport is fragile in the original launch

The original arm launch uses `/dev/ttyUSB0`; USB enumeration can change. Use the stable by-id path and one Dynamixel manager. A second `arm.launch` causes “controller already started” or motor discovery failures.

### E. Current runtime was offline during inspection

Because ROS master was unavailable, the following must be verified after startup:

```bash
rosnode list
rostopic info /cmd_vel_mux/input/teleop
rostopic info /cmd_vel_mux/input/navi
rostopic info /manipulation_cmd
rosnode info /task_dispatcher
rosnode info /target_follower
```

## Recommended Operational Contract

```text
Emergency stop > manual teleop > gesture teleop > autonomous follow > mission/navigation
```

- Base teleop: `/cmd_vel_mux/input/teleop`.
- Autonomous base: `/cmd_vel_mux/input/navi`.
- Arm: `/manipulation_cmd` only.
- Camera 02 perception: `/camera_02/rgb/image_raw/compressed`.
- Mapping scan: `/scan` from Camera 02 depth or a dedicated lidar, never both without an explicit multiplexer.
- LLM: high-level intent only; never direct real-time `Twist` publishing.

## Next Verification Order

1. Start one clean ROS master and base bringup.
2. Verify `cmd_vel_mux` ownership and task dispatcher output topic.
3. Start camera pair and verify Camera 01/02 topic rates and TF.
4. Start arm once and verify all five state topics.
5. Start rosbridge and WebUI.
6. Test teleop with the arm disabled.
7. Test arm with teleop heartbeat idle.
8. Start follow with Camera 02 and confirm `/cmd_vel_mux/input/navi` only.
9. Test gesture under the same control lease.


# Change History

## 2026-11-12

### WebUI visual system

- Installed `.agents/skills/design-taste-frontend` from `Leonxlnx/taste-skill` for frontend review and finish-gate guidance.
- Restyled the operator console as a graphite industrial control surface with amber actions, mint live-state indicators, sharper spacing, readable camera controls, responsive runtime rows, reduced-motion support, and a single hero entrance.
- Preserved the existing ROS topic ownership and WebUI command flows while fixing the previous inconsistent light/pink camera overrides.
- Hardened `start_operator_session.sh --p/--password` so password sessions do not fall back to macOS `ssh-askpass` or public-key authentication during repeated `scp`/`ssh` calls.

### WebUI runtime feature controls

- Added a WebUI ROS Runtime panel to start, restart, stop, and inspect the camera, depth scan, and Camera 02 SLAM features.
- Added the Ubuntu-side `runtime_manager.py` allowlist node using `/robot_runtime_cmd` and `/robot_runtime_status`; it does not execute arbitrary browser shell commands.
- Fixed Camera 02 mapping launch includes to use `~/robot/launch/mapping/` directly instead of the unavailable `turtlebot` package.
- Updated operator-session sync and Ubuntu startup/stop scripts to deploy and manage the runtime manager.

## 2026-11-11

### Arm runtime documentation alignment

- Added `docs/arm-control.md` as the current hardware runbook for the 5-axis Dynamixel AX-12 arm.
- Documented the real Python 2 adapter path, joint/state topics, servo IDs, named poses, safe software envelope, smooth interpolation, gripper open/close values, and hardware preflight checks.
- Corrected the command contract so autonomous velocity uses `/cmd_vel_mux/input/navi`, teleop uses `/cmd_vel_mux/input/teleop`, and arm commands use `/manipulation_cmd`.
- Clarified that real execution currently covers named poses, joint goals, gripper control, and stop/hold; pose-based grasping remains future work.

## 2026-07-31

### WebRTC gateway startup hardening

- Updated `start_ubuntu_ros.sh` with PID guards for background camera, MediaMTX gateway, gateway publisher, MJPEG, and mapping processes so repeated `start` calls do not create duplicate listeners on port `8889`.
- Set the current RGB compressed source default to `/camera_01/rgb/image_raw/compressed` for the Ubuntu WebRTC gateway.
- Updated the gateway publisher launch path to source ROS Kinetic and use `/usr/bin/python`, avoiding Conda Python conflicts with `rospy` on the Ubuntu robot.
- Updated `start_operator_session.sh` so the camera compressed topic is passed from `session.env` to the remote Ubuntu process.
- Updated the active `session.env` WebRTC profile to bypass `web_video_server`, because the direct compressed-image publisher is the selected runtime path.
- Added the synced Ubuntu runtime profile at `~/turtlebot/runtime.env`, so `~/start_ubuntu_ros.sh restart` works independently without manually exporting camera gateway variables.
- Added the Python 2 Dynamixel manipulation bridge and WebUI arm controls for the vendor `stow` and `ready` poses, with feedback hold and calibrated `Open Gripper`/`Close Gripper` positions.
- Updated the Ubuntu ROS launcher so `START_ARM=1` starts both `rchomeedu_arm/arm.launch` and the real Python 2 `manipulation_adapter.py`, while the mission stack is started with `start_manipulation:=false` to prevent duplicate arm adapters. Added arm and adapter logs plus terminal/tmux/background startup coverage.

### Camera-based object following baseline

- Added `robot/scripts/navigation/target_follower.py` as the local visual-follow runtime consuming `/follow_cmd` and `/vision/target_pose`, then publishing direct local velocity commands.
- Added backend follow APIs:
  - `GET /api/follow/state`
  - `POST /api/follow/start`
  - `POST /api/follow/stop`
- Extended the Web UI with a minimal follow panel so operators can start and stop object following without publishing raw ROS messages manually.
- Extended `robot/config/contracts/command_contract.yaml` with:
  - `/follow_cmd`
  - `/follow_status`
  - `follow_object`
  - `stop_follow`
- Upgraded `robot/scripts/perception/object_localizer.py` from a pure mock node into a hybrid runtime:
  - mock target streaming for Phase 1
  - color-segmentation detector for `yellow_box` and `red_flag`
  - target-pose publishing in `base_link`
- Added Ubuntu-side follow launch helpers:
  - `robot/scripts/operations/run_follow_stack.sh`
  - `start_ubuntu_follow_session.sh`
- Verified on Ubuntu ROS that the baseline follow pipeline works end-to-end:
  - backend `follow/start` reaches ROS via rosbridge
  - runtime transitions through `Waiting for target pose`
  - detector can reach `Tracking target ...`
  - current limitation is short target loss after a few seconds, so tracking stabilization remains in progress

### Camera ROI gating and Ubuntu follow session overlay

- Added ROI-gated following to `robot/scripts/perception/object_localizer.py` so target pose is only emitted for control when the detected object center enters a configurable orange ROI box on the camera frame.
- Added an OpenCV debug camera window on Ubuntu ROS so the operator can see:
  - the orange follow ROI
  - the detected object bbox
  - current detector state and estimated target position
- Extended `robot/scripts/operations/run_follow_stack.sh` and `start_ubuntu_follow_session.sh` with environment-based controls for:
  - `FOLLOW_SHOW_DEBUG_WINDOW`
  - `FOLLOW_REQUIRE_TARGET_IN_ROI`
  - ROI center and size ratios
- Kept the existing end-to-end follow baseline intact while adding this operator-visible gate for safer manual testing.

## 2026-07-25

### Unified control arbitration and continuous gesture teleop

- Added `start_operator_session.sh` as a one-command operator entrypoint from the Mac side so a single script can start the local Web UI stack and the remote Ubuntu ROS stack over SSH.
- Added `session.env.example` to make the operator session configurable without editing the launcher directly.
- Updated `docker/compose.backend.yml` to read `ROSBRIDGE_HOST`, `ROSBRIDGE_PORT`, and related backend runtime values from environment-variable overrides instead of hardcoded container values.
- Updated `start_ubuntu_ros.sh` so mapping start can append `camera_mount_z:=...` through environment configuration instead of forcing a fixed mount height.

- Added a gesture ROI box on the browser canvas so gesture commands are only accepted when the hand is centered inside a defined interaction zone.
- Updated gesture behavior so hands outside the ROI do not accumulate stable frames, do not dispatch commands, and force gesture teleop velocity back to zero.
- Added a dedicated phase-by-phase autonomous vehicle roadmap at `docs/plans/autonomous-vehicle-phase-plan.md`, separating mobile-base autonomy work from the broader LLM, gesture, and manipulation plans.
- Added an advanced system-level use case document at `docs/plans/fetch-object-via-gesture-use-case.md` to define the end-to-end benchmark flow for gesture-driven navigation plus grasping.
- Added a scenario-specific implementation roadmap at `docs/plans/kitchen-red-cup-phase-plan.md` for the concrete use case: map the kitchen, navigate there, detect the red cup on the table, and grasp it.
- Added a shared backend `control_mode` state with explicit modes:
  - `idle`
  - `autonomous`
  - `teleop_keyboard`
  - `teleop_gesture`
- Added `GET /api/control-mode` so the Web UI can render which control plane currently owns the robot.
- Updated command submission so natural-language text commands and browser voice commands are rejected with `409` while teleop is actively driving the robot, instead of racing for the same execution path.
- Updated gesture command submission so discrete gesture intents are also blocked while teleop is active.
- Updated the teleop WebSocket so non-zero keyboard or gesture velocity automatically claims control ownership, and autonomous motion is pre-empted by a `stop_robot` publish when teleop takes over.
- Extended the gesture UI with two explicit behaviors:
  - `Command Mode` for discrete gesture-to-intent dispatch
  - `Teleop Mode` for continuous velocity control
- Implemented browser-side continuous gesture teleop:
  - `open_palm` drives analog `linear_x` and `angular_z`
  - palm offset relative to frame center is converted into bounded velocity
  - `fist`, missing hand, or unsupported gesture returns gesture teleop velocity to zero
- Added frontend polling of backend control-mode state so the operator can see when LLM/voice, keyboard teleop, or gesture teleop currently owns execution.
- Refactored the Web UI from a long vertical page into tabbed sections:
  - `Command`
  - `Teleop`
  - `Gesture`
  - `Perception`
- Kept the same backend and frontend feature set, but grouped controls by operator workflow so switching between LLM/voice, keyboard teleop, gesture, and map/camera inspection no longer requires scrolling through the entire console.

### Browser-side gesture control MVP

- Added a dedicated backend gesture API at `POST /api/gesture-commands` so browser-side gesture input no longer has to route through the natural-language parser.
- Added `GestureCommandRequest` and `GestureLabel` schema support for a constrained gesture-to-command contract.
- Added `GestureCommandService` to map approved gesture labels into validated `ParsedCommand` objects before ROS publish.
- Added a new Web UI gesture panel with webcam + canvas overlay for browser-side gesture recognition feedback.
- Integrated a MediaPipe `GestureRecognizer` flow on the frontend using the official browser-side Tasks Vision bundle.
- Implemented initial gesture mapping:
  - `fist` -> `stop_robot`
  - `thumbs_up` -> `return_home`
  - `victory` -> `go_to_waypoint(table_zone)`
  - `open_palm` -> `fetch_object(target_object=coc, search_waypoint=table_zone, dropoff_waypoint=home)`
- Added gesture-side debounce with stable-frame confirmation and cooldown to reduce accidental command spam.
- Added a frontend soft lock so gesture dispatch is blocked while keyboard teleop is actively commanding non-zero velocity.
- Verified backend Python syntax and frontend JavaScript syntax after the gesture-control changes.

### Fetch-object execution flow clarification

- Clarified the intended `fetch_object` runtime flow across the docs as:
  - mapping/localization to know the robot pose
  - navigation to reach the search zone
  - RGB-D perception to estimate the object pose
  - TF transform from camera coordinates into `base_link`
  - manipulation planning and execution from `base_link`
- Updated the architecture docs so `map` is treated as the frame for robot localization and route planning, while `base_link` is treated as the execution frame for arm IK and grasping.
- Documented that `object_pose_camera -> object_pose_base_link -> optional object_pose_map` is the intended pose-conversion chain for manipulation-aware perception.

### Arm execution interface clarification

- Updated the arm integration plans to prefer `trajectory_msgs/JointTrajectory` as the main execution interface instead of publishing raw joint arrays directly to hardware.
- Documented `/joint_states` as the required feedback channel for simulator parity, RViz/Gazebo visualization, and eventual real-hardware state tracking.
- Clarified that open-loop PWM servos without readable joint feedback are a poor fit for the intended simulator + digital-twin workflow, and that feedback-capable smart servos are the better long-term hardware direction.

### Startup split and runtime orchestration

- Added `control_stack.sh` as a repo-level wrapper for start/stop/restart/status flows.
- Added `start_mac_webui.sh` so the Mac side can start only Ollama and the backend/Web UI.
- Added `start_ubuntu_ros.sh` so the Ubuntu side can start only the ROS runtime stack.
- Hardened the Ubuntu startup flow so it can fall back to background `nohup` processes when `tmux` is unavailable.
- Extended stop logic to also clean up `multi_astra2.launch`, mapping, and related camera processes.

### Web UI map and camera features

- Added `POST /api/map/save` and a `Save Map` button on the Web UI.
- Implemented direct `.pgm` + `.yaml` export from the in-memory occupancy grid snapshot into `saved_maps/`.
- Replaced the fixed camera topic UX with a Web UI camera dropdown backed by dynamic topic discovery.
- Simplified the camera panel from two simultaneous frames to one frame with selectable camera topic.

### Map-driven localization and navigation controls

- Extended the Web UI map panel with a map-name input so operators can save maps with explicit room or map names instead of only timestamp-based filenames.
- Added backend navigation APIs:
  - `GET /api/navigation/state`
  - `POST /api/navigation/initial-pose`
  - `POST /api/navigation/go-to-pose`
  - `POST /api/navigation/return-home`
- Added a dedicated backend navigation state store persisted at `data/navigation_state.json`.
- Implemented direct `/initialpose` publishing from the backend so the operator can set AMCL initial pose from the Web UI map canvas without opening RViz.
- Added map-canvas click-and-drag interaction on the Web UI to set both pose position and heading for:
  - initial pose
  - goal pose
- Added a `Return Home` button on the Web UI map panel.
- Made the backend prefer the Web UI-saved Home pose for return-home requests, with fallback to the existing `return_home` navigator intent if no saved Home pose exists yet.
- Added map overlay markers for the saved initial pose, Home pose, and most recent goal pose.

### Backend subscription reliability

- Fixed a startup-order issue where backend map and camera subscriptions could fail silently if ROS/rosbridge were not ready at backend boot time.
- Updated map and camera REST/WebSocket flows so they retry subscriber startup lazily when endpoints are used later.
- Made status, map, and camera subscriber lifecycle handling safer across reconnects.

### Multi-camera and mapping alignment

- Switched the Ubuntu camera startup default from `astra.launch` to `multi_astra2.launch`.
- Updated default backend camera topic discovery preference to:
  - `/camera_01/rgb/image_raw/compressed`
  - `/camera_02/rgb/image_raw/compressed`
  - `/camera/rgb/image_raw/compressed`
- Updated the Ubuntu startup path so when mapping is enabled, the separate basic `depth_scan` path is disabled automatically to avoid two pipelines competing for `/scan`.
- Verified the current stable mapping path as:
  - `multi_astra2.launch`
  - `camera_02_mapping.launch`
  - `/scan` stamped in `camera_02_link`
  - `/map` published by `slam_gmapping`

### 3D SLAM research note

- Added `docs/camera-3d-slam.md` to document the researched RTAB-Map-based approach for building a full 3D SLAM pipeline from two RGB-D cameras.

## 2026-07-22

### Natural-language control stack

- Added initial FastAPI backend, Web UI, Ollama integration, Docker runtime, and ROS bridge connectivity.
- Added `task_dispatcher.py` to receive JSON commands from `/robot_task_cmd` and publish robot status on `/robot_task_status`.
- Updated the backend Docker configuration to connect to the Ubuntu ROS host at `10.1.2.214:9090`.

### Distance-based motion with odometry

- Changed `move_linear` handling from time-only execution to distance-aware execution using `/odom`.
- Added rule-based parsing for Vietnamese forward/backward distance commands such as `Tien 20 centimet` and `Lui 0.5 met`.
- Added support for `target_distance_m` in command parameters and made the dispatcher stop when the requested traveled distance is reached within tolerance.

### ROS bringup

- Added `robot/launch/kobuki_bridge_and_dispatcher.launch` to start `rosbridge_websocket` and `task_dispatcher` together.
- The launch file defaults to Kobuki topics:
  - velocity topic: `/mobile_base/commands/velocity`
  - odometry topic: `/odom`
- Extended `robot/scripts/start_kobuki_control.sh` so it now starts the full ROS-side stack:
  - `turtlebot_bringup minimal.launch`
  - `rosbridge_websocket.launch`
  - `task_dispatcher.py`
- Hardened the same script against Conda/Python 3 interference by resetting Python-related environment variables and using system Python.
- Made `task_dispatcher.py` Python 2 compatible for ROS Kinetic on Ubuntu 16.04.
- Added `robot/scripts/stop_kobuki_control.sh` to stop the ROS-side stack cleanly.

### Navigation phase

- Added `robot/config/waypoints.yaml` with initial `home`, `table_zone`, and `drop_zone` placeholders.
- Added `robot/scripts/navigator_adapter.py` as the initial `move_base` adapter for `go_to_waypoint`, `go_to_pose`, and `return_home`.
- Upgraded `navigator_adapter.py` to run goals in a worker thread and support `cancel_task`/`stop_robot` without blocking the subscriber callback.
- Marked `Phase 2` and `Phase 3` as `IN_PROGRESS` in the Jupyter robot navigation/CV plan.
- Added `robot/launch/lidar_mapping.launch` as the current Phase 1 mapping bringup entrypoint, though the live `/scan` source is now treated as front depth-scan rather than true 360-degree LiDAR.
- Added `robot/launch/localization.launch` as a localization bringup placeholder for the current mapping/localization phase.
- Added `robot/scripts/check_lidar_mapping_health.sh` to verify `/scan`, `/odom`, `/map`, and the ability to display maps in RViz; despite the legacy name, it is currently used to validate front depth-scan mapping health.
- Marked `Phase 1` as `IN_PROGRESS`.

### Mission and vision baseline

- Added backend topic routing so low-level motion, navigation, and mission intents no longer all publish to `/robot_task_cmd`.
- Added backend status subscriptions for `/robot_task_status`, `/navigation_status`, `/mission_status`, and `/vision_status`.
- Added rule-based parsing for `return_home`, basic waypoint navigation phrases, and baseline `fetch_object` phrases such as taking a cup from the table.
- Added `robot/scripts/object_localizer.py` as a baseline vision node with mock target-pose output on `/vision/target_pose`.
- Added `robot/scripts/mission_orchestrator.py` as a baseline state machine for `fetch_object`, currently covering `accepted -> navigating_to_search_zone -> searching_object -> approaching_object`.
- Added `robot/config/mission_params.yaml` and `robot/launch/mission_stack.launch` for Phase 4-5 runtime bringup.
- Extended `start_kobuki_control.sh` and `stop_kobuki_control.sh` so the mission stack can be managed cleanly with `START_MISSION_STACK=1`.
- Marked `Phase 4` and `Phase 5` as `IN_PROGRESS`.

### Realtime map on Web UI

- Added backend subscription to `/map` as `nav_msgs/OccupancyGrid`.
- Added `GET /api/map/latest` so the latest occupancy grid can be fetched by the frontend.
- Added a realtime map panel to the Web UI that renders `/map` onto a canvas and refreshes automatically.
- Updated Docker/backend configuration and the run guide so mapping output can be verified directly from `http://localhost:8000`.

### Camera feed on Web UI

- Added backend subscription to a compressed camera image topic and exposed the latest frame at `GET /api/camera/latest`.
- Added a camera panel to the Web UI so live robot imagery can be viewed from the browser without RViz or X11 forwarding.
- Updated Docker/backend configuration and the run guide so the camera feed can be validated directly from `http://localhost:8000`.

### Gesture hand and camera-02 ball follow stabilization

- Added `gasp` as a backward-compatible alias for the gesture model's `grasp` label.
- Gesture `grasp/gasp` now sends a partial real arm goal with `hand=0.0` while preserving the other four joint feedback positions, including while base teleop is active.
- Added duplicate-request protection to the Web UI Follow controls and reconciled stale follow state after the ROS follower reports `failed` or `cancelled`, preventing repeated `409 follow is already active` responses.
- Changed the follow baseline to use Camera 02 RGB input and a real color-based `ball` profile; yellow is the default ball color and red can be selected explicitly.
- Updated follow-stack synchronization so `run_follow_stack.sh`, `target_follower.py`, and `object_localizer.py` are copied to Ubuntu with the operator session.
- Made the Live Monitor panel background transparent and changed its text controls to high-contrast black.
- Verified static checks for the updated JavaScript, Python, and shell files.

### Voice command

- Added `docs/plans/voice-command-plan.md`.
- Added browser-based voice command input to the Web UI via Web Speech API.
- Voice transcripts are forwarded into the existing text command path, so Ollama still parses intent before ROS execution.

### Planning clarification

- Corrected `docs/plans/jupyter-navigation-cv-plan.md` so `Jupyter` is treated as the robot name, not Jupyter Notebook.
- Expanded the same plan with mapping, localization, and navigation requirements, then clarified that the current `/scan` source is front depth-scan from the depth camera.
- Restructured the same plan into explicit implementation phases with status markers from `Phase 0` to `Phase 8`.

### Operations guide

- Added `docs/run-features.md` as a practical runbook for starting and testing each feature: backend, ROS stack, command control, odometry, navigation adapter, front depth-scan, mapping, and RViz map display.
- Updated the plan and runbook to reflect that the current `/scan` comes from the front depth camera, not a true 360-degree LiDAR.

### Debug guide

- Added `docs/debug-phases.md` to consolidate recurring failures into phase-based debugging:
  - ROS base and odometry
  - command routing and consumer nodes
  - parser versus Ollama
  - teleop latency
  - camera feed
  - depth-to-scan
  - TF tree validity
  - camera stack conflicts
  - gmapping and `/map`
  - backend/Web UI map rendering

### Camera and map stabilization

- Switched the backend default camera topic to `/camera/rgb/image_raw/compressed` for the single-camera `astra.launch` path.
- Added realtime map WebSocket support at `/api/map/ws/map` so the Web UI no longer relies only on slow REST polling for map refresh.
- Updated the Web UI layout so the map panel and camera panel render side-by-side on desktop.
- Documented the TF loop caused by `camera_base_link*` static publishers and the current workaround of killing those nodes before mapping.
- Documented how to switch the mapping pipeline between `camera_01` and `camera_02` by changing `depth_scan.launch` arguments independently of the Web UI camera feed topic.
- Added `robot/launch/camera_02_mapping.launch` to support using the higher `camera_02` as the mapping source by introducing a dedicated mount frame connected to `base_link`, instead of depending on a missing built-in `camera_02_depth_frame` TF chain.

### Operator control tabs and follow startup

- Split the WebUI into dedicated Command, Teleop, Gesture, Arm, Follow, Runtime, and Map tabs while preserving the existing element IDs and ROS publishers.
- Added `follow` to the runtime whitelist. Starting Follow now starts `run_follow_stack.sh` before publishing the follow command, so `/object_localizer`, `/target_follower`, `/follow_status`, and `/vision/target_pose` are not assumed to exist when they do not.
- Kept base teleop isolated on `/cmd_vel_mux/input/teleop`; autonomous follow remains on `/cmd_vel_mux/input/navi`; arm control remains on `/manipulation_cmd`.
- Documented that a stale ROS node list is not proof that sensors are alive: `/odom`, `/camera_02/depth/image_rect_raw`, `/scan`, and `/vision/target_pose` must have active publishers and non-zero rates before Map or Follow can work.

### Camera preview and Follow runtime diagnosis

- Diagnosed the Jupiter camera failure: MediaMTX exited because port `8889` was already in use, while the RTSP publisher then failed with `Connection refused`.
- Changed the operator session preview from hard-coded WebRTC embed to the backend MJPEG proxy and selected `/camera_02/rgb/image_raw/compressed` as the default camera input. This removes the WebUI dependency on the failed `8889` listener.
- Confirmed the ROS base path is healthy after a clean restart: `/odom` is published by `/mobile_base_nodelet_manager`, and both teleop and navi have `/mobile_base_nodelet_manager` subscribers.
- Confirmed Follow processes are present and `/vision/target_pose` has an `/object_localizer` publisher. The topic is event-driven and emits poses only after a valid `follow_object` command is received.

### Control and operations tab split

- Split the WebUI navigation into a control section (`Command`, `Teleop`, `Gesture`, `Arm`) and an operations section (`Follow`, `Runtime`, `Map`).
- The two tab groups maintain independent active state. Changing a control tab does not hide or reset the selected monitoring tab.
- The Live Monitor camera remains shared and live while either section is being used; Map retains its WebSocket and polling updates.

### Teleop readiness and duplicate bringup fix

- Verified with the ROS skill workflow that `Teleop ready` only means the browser-to-backend WebSocket is open; it does not prove that `/cmd_vel_mux/input/teleop` has a ROS subscriber.
- Jupiter had two `roslaunch turtlebot_bringup minimal.launch` parent processes. Their duplicate nodelet managers crashed, leaving rosbridge publishing Teleop with no `/cmd_vel_mux` subscriber.
- Hardened `stop_kobuki_control.sh` to terminate stale roslaunch parents and both camera nodelet managers before a clean restart.

### Map pose semantics and navigation readiness

- Confirmed the WebUI map is receiving a `384x384` occupancy grid at `0.05 m/cell` and can save `lab.pgm`/`lab.yaml`.
- `Initial Pose` publishes `/initialpose` and represents the robot's current pose in the `map` frame; it is meaningful when AMCL/localization consumes that topic. Gmapping alone is not a complete goal-navigation stack.
- `Go To Pose` stores a goal and publishes `/navigation_cmd`; `navigator_adapter` must be subscribed and must have a `move_base` action server before the robot can move.
- Jupiter currently has no `/move_base/goal` and no active `navigator_adapter` subscriber, so the map display works but goal motion is not yet operational. The WebUI now documents this prerequisite instead of implying that a queued goal guarantees motion.

### Notes

- To use the launch file directly, `task_dispatcher.py` must exist inside a ROS package `scripts/` directory and be executable.
- If the package name is not `turtlebot`, override `task_dispatcher_pkg` when launching.
### Reduced-load arm stow pose

- Changed the real adapter and WebUI `Load Stow` pose from the vendor demo endpoint pose `[0.0, -1.86, 2.44, 1.0, 0.0]` to `[0.0, -1.20, 1.70, 0.45, 0.0]` to avoid simultaneously driving shoulder, elbow, and wrist into travel endpoints.
- Kept the software safety envelope unchanged; physical joint-limit calibration is still required before widening or changing it.


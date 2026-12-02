# Agent Task Coordination

This file is the handoff contract between Codex and Google Antigravity for this repository.

## Roles

- **Codex**: Tech Lead and architect. Inspect the repository, define task boundaries, write acceptance criteria, review diffs, and update this file. Do not implement a task assigned to Antigravity unless explicitly requested.
- **Antigravity**: Implementation agent. Execute only tasks listed in the queue, keep changes scoped, run the required checks, and update task status with evidence.
- **Human operator**: Approves hardware-affecting actions and final deployment to the Ubuntu robot.

## Safety Rules

- Never let an agent publish directly to robot actuators as an experiment.
- Do not send movement or arm commands to a physical robot without an explicit operator-approved test step.
- Preserve topic ownership: teleop uses `/cmd_vel_mux/input/teleop`, autonomous task execution uses `/cmd_vel_mux/input/navi`, and arm commands use `/manipulation_cmd`.
- A task that changes ROS behavior must include a rollback command and a verification command.
- A task is not complete until its tests, changed files, and remaining risks are recorded here.

## Workflow

1. Codex writes a task with an ID, scope, acceptance criteria, and test plan.
2. Antigravity claims one task by changing `[ ]` to `[~]` and records its agent/session name.
3. Antigravity edits only the files listed in the task unless it documents the reason for expanding scope.
4. Antigravity runs checks and records concise evidence.
5. Antigravity changes `[~]` to `[x]` only after the acceptance criteria pass. Failed work stays `[!]` with the failure and next action.
6. Codex reviews the diff, runtime assumptions, and hardware risk before deployment.

## Planning Workflow

When the human requests a plan or asks to create a planning Markdown file:

1. Codex creates the planning task and defines the scope, assumptions, evidence required, and safety boundary.
2. Antigravity uses an available advanced/reasoning model to research the repository, relevant implementation options, dependencies, and risks. It writes the research and proposed plan to the requested Markdown file without changing production code unless explicitly authorized.
3. Codex independently reviews the plan against the codebase, ROS graph, topic ownership, hardware constraints, and rollback requirements.
4. Codex resolves contradictions, marks unsupported assumptions, and returns a concise final synthesis to the human. The plan is not considered approved merely because Antigravity completed its research.
5. Any implementation discovered during planning must become a separate queued task with its own owner, acceptance criteria, checks, and rollback procedure.

For high-risk ROS, navigation, manipulation, or hardware work, prefer the highest-capability Antigravity model available for research, then require Codex review before any deployment or physical test.

## Task Complexity and Model Routing

Before assigning a task to Antigravity, Codex must classify both implementation complexity and operational risk. Use the higher resulting level when they differ.

| Level | Typical scope | Antigravity model selection | Required Codex quality check |
|---|---|---|---|
| `L1` Simple | Copy/text/CSS-only change, isolated documentation, deterministic formatting | Fast model | Diff review, syntax/lint check, acceptance checklist |
| `L2` Moderate | WebUI behavior, API schema, queue handling, isolated Python/JS logic | Balanced coding model | Diff review, unit/static checks, request-flow and regression review |
| `L3` Complex | Multi-file backend/ROS integration, camera pipeline, gesture routing, follow behavior | Advanced reasoning/coding model | Independent architecture review, tests, topic/data-flow validation, rollback review |
| `L4` Critical | Motor/arm control, teleop arbitration, TF/navigation, deployment scripts, physical robot behavior | Highest-capability reasoning model available | Mandatory Codex review, safety audit, runtime evidence, operator-approved hardware test |

Classification rules:

- Raise to `L3` when a task crosses frontend/backend/ROS boundaries or changes command routing.
- Raise to `L4` when a task can move the robot, arm, gripper, or alter safety/ownership of control topics.
- Do not select a model by speed alone for `L3`/`L4`; reasoning quality and failure analysis take priority.
- The Antigravity model and classification must be recorded in the task evidence.
- Codex quality check is required before marking any task `[x]`; Antigravity completion is not acceptance.

## Task Format

```markdown
### AG-000: Short title
- Status: [ ]
- Owner: Codex | Antigravity | Human
- Scope: files or subsystem
- Acceptance:
  - [ ] Observable requirement
- Checks:
  - `command`
- Rollback: `command or procedure`
- Evidence: pending
```

## Queue

### AG-012: Reduce arm init/stow motor preload
- Status: [~]
- Owner: Codex implementation, Antigravity hardware-safety review, Human physical verification
- Complexity: L4; changes a real arm pose and can affect motor load.
- Scope: `robot/scripts/manipulation/manipulation_adapter.py`, WebUI arm defaults, arm documentation.
- Change: replace the endpoint-heavy vendor demo stow pose with `[0.0, -1.20, 1.70, 0.45, 0.0]` radians while preserving existing software limits and smooth interpolation.
- Acceptance:
  - [x] Adapter and WebUI use the same reduced-load pose.
  - [x] Documentation identifies this as provisional, not mechanical calibration.
  - [ ] Human verifies each joint unloaded at low speed and records feedback/current-load evidence.
- Rollback: restore the previous named pose only after confirming the mechanism is not binding; stop arm motion first.
- Evidence: local static checks pending; no physical command sent by Codex.

### AG-010: Validate Map pose semantics and physical navigation stack
- Status: [~]
- Owner: Antigravity research, Codex quality gate, Human hardware verification
- Complexity: L4; localization, `move_base`, TF, costmaps, and physical motion.
- Antigravity task: inspect Map WebUI, `NavigationService`, `navigator_adapter.py`, Jupiter topics/actions, and available TurtleBot navigation packages. Define the safe bringup for `map -> odom -> base_footprint`, AMCL or SLAM localization, costmaps, and `move_base`. Do not send a physical goal.
- Handoff note: Antigravity must use the highest-capability ROS/navigation model available to review the implementation below and return a written risk report. No Antigravity connector or CLI is available in this Codex session, so this task is not marked complete by Codex.
- Findings to verify: `/map` is available and save works; `/navigation_cmd` currently has no `navigator_adapter` subscriber; `/move_base/goal` is unknown; `navigator_adapter` requires the `move_base` action server.
- Acceptance:
  - [x] Document Initial Pose, Home Pose, and Goal Pose semantics in the WebUI.
  - [x] WebUI no longer implies that a queued goal guarantees robot motion.
  - [x] Provide a Jupiter navigation launch with `map_server`, AMCL, costmaps, and `move_base`; remote validation and physical motion remain pending.
  - [ ] Verify one operator-approved goal in a cleared area, then verify Return Home.
- Codex checks: `node --check backend/app/static/app.js`, Python static checks, and read-only topic/action evidence before any motion test.
- Safety: mapping alone is not navigation; never click Go To Pose until `move_base` and the `map -> odom -> base_footprint` chain are verified.
- Codex implementation evidence: `robot/launch/navigation/map_navigation.launch`, `robot/scripts/operations/run_navigation_stack.sh`, runtime feature `navigation`, and operator-session synchronization were added. The launch uses the installed `turtlebot_navigation` includes and defaults to a valid package map unless `map_file:=...` is supplied.
- Codex risk fix: runtime status now requires all navigation nodes, not merely one surviving node, so a partial `map_server`/AMCL/move_base crash cannot be reported as healthy.
- Antigravity status: not executed; AG-010 remains `[~]` until an external Antigravity run supplies review evidence and a human verifies the robot in a cleared area.

### AG-011: Antigravity review of map navigation patch
- Status: [ ]
- Owner: Antigravity advanced ROS/navigation model, Codex quality gate
- Complexity: L4; map localization, action-server lifecycle, TF, costmaps, and physical base motion.
- Scope: review AG-010 files and `docs/navigation-map-guide.md`; do not edit actuator behavior or send ROS goals.
- Acceptance:
  - [ ] Identify launch/API/topic/TF assumptions that can fail on Jupiter.
  - [ ] Check that mapping and AMCL cannot be enabled together by the documented procedure.
  - [ ] Check rollback and stale-process handling in `run_navigation_stack.sh`.
  - [ ] Return findings in this task and mark `[x]` only with command evidence.
- Codex checks: independently inspect the diff, run syntax checks, and reject unsupported runtime claims.
- Rollback: stop navigation from Runtime, then run `~/robot/scripts/operations/run_navigation_stack.sh stop` on Jupiter.
- Evidence: pending because Antigravity is not connected to this session.

### AG-009: Repair teleop readiness and duplicate Kobuki bringup
- Status: [ ]
- Owner: Antigravity research, Codex quality gate, Human hardware verification
- Complexity: L4; this affects physical base motion and ROS nodelet ownership.
- Antigravity task: inspect the ROS skill workflow plus `start_ubuntu_ros.sh`, `start_kobuki_control.sh`, and `stop_kobuki_control.sh`. Explain why WebUI can show `Teleop ready` while `/cmd_vel_mux/input/teleop` has no subscriber, using the observed duplicate `roslaunch turtlebot_bringup minimal.launch` processes and `mobile_base_nodelet_manager` crash. Do not publish motion commands.
- Acceptance:
  - [x] Confirm the UI WebSocket-ready label is not equivalent to a live ROS mux subscriber.
  - [x] Add cleanup for stale roslaunch parents and camera nodelet managers before a new bringup.
  - [ ] After one clean restart, `/cmd_vel_mux/input/teleop` has a `/mobile_base_nodelet_manager` subscriber.
  - [ ] WebUI keyboard input moves the base only in a cleared safe area and releases to zero on keyup/blur.
- Codex checks: `node --check backend/app/static/app.js`, `bash -n robot/scripts/operations/stop_kobuki_control.sh`, and read-only ROS topic/node verification.
- Safety: stop Follow before Teleop; never run a second Kobuki bringup or camera launch while an existing roslaunch owns the node names.

### AG-008: Split robot control and operations sections
- Status: [ ]
- Owner: Antigravity implementation, Codex quality gate, Human runtime verification
- Complexity: L3; the task changes WebUI navigation while preserving teleop, arm, camera, map, and Follow state flows.
- Antigravity task: redesign `backend/app/templates/index.html` and `backend/app/static/app.js` into two independent tab groups. Group A is `Command`, `Teleop`, `Gesture`, `Arm`; Group B is `Follow`, `Runtime`, `Map`. Keep the shared Live Monitor camera visible while either group is active. Do not duplicate element IDs or ROS publishers.
- Acceptance:
  - [x] Group A and Group B have separate tab bars and independent active-tab state.
  - [x] Camera preview remains live while changing either group.
  - [x] Map WebSocket/polling remains active when Map is selected.
  - [x] Teleop, arm, Follow and runtime controls retain their existing topic/API contracts.
  - [ ] Browser verification confirms simultaneous control interaction and camera/map rendering.
- Codex checks: `node --check backend/app/static/app.js`, HTML ID uniqueness, tab-group data-flow review, and ROS topic contract review.
- Safety: no change to `/cmd_vel_mux/input/teleop`, `/cmd_vel_mux/input/navi`, `/manipulation_cmd`, or `/map` topic names.

### AG-005: WebUI ROS runtime feature controls
- Status: [x]
- Owner: Codex
- Complexity: L3; deployment risk L4 because mapping launch processes are started remotely
- Scope: runtime API/UI, allowlisted Ubuntu runtime manager, mapping launch, operator-session synchronization
- Acceptance:
  - [x] WebUI can start, restart, stop, and inspect `camera`, `depth_scan`, and `mapping`.
  - [x] Browser commands are published through rosbridge and cannot execute arbitrary shell commands.
  - [x] Camera 02 mapping no longer depends on the unavailable `turtlebot` package.
  - [x] Remote runtime manager starts Camera and Mapping successfully on Jupiter.
- Checks:
  - `python3 -m py_compile backend/app/routes/runtime.py robot/scripts/operations/runtime_manager.py`
  - `node --check backend/app/static/app.js`
  - `bash -n start_operator_session.sh robot/scripts/operations/start_kobuki_control.sh robot/scripts/operations/stop_kobuki_control.sh`
  - `rosnode list` after runtime start shows `/camera_01/...`, `/depthimage_to_laserscan`, and `/slam_gmapping`.
- Rollback: stop the runtime feature from the WebUI, then run `~/start_ubuntu_ros.sh stop` on Jupiter and restore the previous synced launch/script files.
- Evidence: local static checks passed; Jupiter runtime manager started Camera and Camera 02 SLAM, with `/depthimage_to_laserscan` and `/slam_gmapping` observed.

### AG-006: Separate control tabs and follow-stack lifecycle
- Status: [ ]
- Owner: Codex + Human runtime verification
- Complexity: L3; deployment risk L4 because Follow starts perception and base navigation processes on the physical robot.
- Scope: WebUI tab composition, follow runtime lifecycle, queue ordering, and map/follow observability.
- Acceptance:
  - [x] Separate Command, Teleop, Gesture, Arm, Follow, Runtime, and Map into independent WebUI tabs without duplicating ROS command elements.
  - [x] Keep `/cmd_vel_mux/input/teleop`, `/cmd_vel_mux/input/navi`, and `/manipulation_cmd` as separate control contracts.
  - [x] Start the allowlisted Follow stack before publishing a Follow command.
  - [ ] Verify on Jupiter that `/vision/target_pose` is published from Camera 02 and `/cmd_vel_mux/input/navi` has a subscriber before moving the robot.
  - [ ] Verify `/map` is available only after `/odom`, `/scan`, and the scan-to-base TF chain have active publishers.
- Checks: `node --check backend/app/static/app.js`, `python3 -m py_compile backend/app/routes/runtime.py backend/app/routes/follow.py robot/scripts/operations/runtime_manager.py`, and `bash -n robot/scripts/operations/run_follow_stack.sh`.
- Safety: stop Follow before Teleop, do not run duplicate camera/mapping launches, and treat `rosnode list` without active topic publishers as a failed runtime.

### AG-007: Jupiter runtime health and Antigravity research handoff
- Status: [ ] (runtime diagnosis complete; deployment verification pending)
- Owner: Antigravity research, Codex verification, Human hardware test
- Complexity: L4; physical robot bringup, USB serial ownership, ROS nodelet recovery, and autonomous velocity arbitration.
- Antigravity task: inspect `start_ubuntu_ros.sh`, `start_kobuki_control.sh`, `stop_kobuki_control.sh`, camera launch files, and follow stack scripts; identify why `/odom`, `/cmd_vel_mux/input/teleop`, `/cmd_vel_mux/input/navi`, and `/vision/target_pose` have no active publishers/subscribers despite partial node lists. Propose a minimal recovery sequence and do not send motion commands.
- Codex gate:
  - [x] Runtime Manager now waits for expected ROS nodes before reporting a feature as running.
  - [x] Review the observed Jupiter logs against the actual scripts: MediaMTX exited on `8889` bind conflict and its publisher then saw RTSP connection refused.
  - [x] Patch the confirmed WebUI camera defect by switching the session preview to MJPEG and Camera 02.
  - [ ] Run static checks and verify topic publishers/subscribers on Jupiter.
- Required evidence: `rosnode list`, `rosnode info /mobile_base`, `rostopic info /odom`, `rostopic info /cmd_vel_mux/input/teleop`, `rostopic info /cmd_vel_mux/input/navi`, and `rostopic info /vision/target_pose` after one clean startup.
- Safety: never start a second camera, Kobuki bringup, rosbridge, or mapping launch while an existing process owns the node name.

### AG-002: Stabilize gesture hand and Camera 02 ball follow
- Status: [x]
- Owner: Codex
- Scope: WebUI gesture/follow controls, real arm gesture mapping, Camera 02 object-follow baseline, operator-session synchronization, Live Monitor styling
- Acceptance:
  - [x] `grasp` and `gasp` map to `hand=0.0` without moving other arm joints.
  - [x] Follow start requests are not duplicated while a follow action is active.
  - [x] Stale `failed/cancelled` follow state can be restarted.
  - [x] Camera 02 RGB is used for real ball tracking with mock mode disabled.
  - [x] Live Monitor background is transparent with readable black text.
- Checks:
  - `node --check backend/app/static/app.js`
  - `python3 -m py_compile backend/app/schemas.py backend/app/services/follow_service.py robot/scripts/perception/object_localizer.py`
  - `bash -n start_operator_session.sh robot/scripts/operations/run_follow_stack.sh`
- Rollback: restore the previous WebUI/backend/robot scripts and restart the operator session.
- Evidence: static checks passed; Ubuntu runtime confirmed Camera 02 at approximately 28.6 Hz and emitted ball target poses.

### AG-001: Verify separated ROS velocity channels on Ubuntu
- Status: [ ]
- Owner: Human + Antigravity
- Scope: deployed `~/start_ubuntu_ros.sh`, `task_dispatcher`, and Kobuki cmd_vel mux
- Acceptance:
  - [ ] `/task_dispatcher` publishes `/cmd_vel_mux/input/navi`.
  - [ ] WebUI teleop publishes `/cmd_vel_mux/input/teleop`.
  - [ ] `/manipulation_cmd` remains isolated from both velocity topics.
  - [ ] `cmd_vel_mux` has subscribers for the expected input channels.
- Checks:
  - `rosnode info /task_dispatcher | grep cmd_vel`
  - `rostopic info /cmd_vel_mux/input/teleop`
  - `rostopic info /cmd_vel_mux/input/navi`
  - `rostopic info /manipulation_cmd`
- Rollback: restore the previous Ubuntu startup script and restart the ROS stack.
- Evidence: pending physical-robot verification.

### AG-003: Browser regression test for operator WebUI
- Status: [ ]
- Owner: Antigravity
- Scope: WebUI browser verification for Live Monitor, Command, Gesture Teleop, Arm Joints, and Follow controls; do not change ROS driver or actuator code.
- Acceptance:
  - [ ] Live Monitor displays the selected camera topic and readable black labels/text.
  - [ ] Command tab keeps the camera feed visible without hiding teleop controls.
  - [ ] Teleop keyboard/buttons send only base velocity commands and do not trigger arm controls.
  - [ ] `grasp`/`gasp` gesture status is visible and the UI reports the hand action without duplicating requests.
  - [ ] Arm controls show loading/success/error feedback and do not submit duplicate joint goals while a request is pending.
  - [ ] Follow Start is disabled while active or in-flight; Follow Stop clears the active state and allows a later restart.
  - [ ] Browser console has no new application errors during the above flows.
- Checks:
  - Open `http://localhost:8000` with the browser agent.
  - Capture the Network requests for `/api/follow/start`, `/api/follow/stop`, teleop WebSocket, and arm command requests.
  - Record screenshots or concise browser evidence for each acceptance item.
- Rollback: revert only WebUI changes made for this task; do not restart or command the physical robot from the browser test.
- Evidence: pending Antigravity browser verification.

### AG-004: Research and review response optimization plan
- Status: [ ]
- Owner: Antigravity -> Codex
- Complexity: L4
- Scope: research and review only; [`docs/response-optimization-plan.md`](docs/response-optimization-plan.md)
- Acceptance:
  - [ ] Antigravity uses the highest-capability available reasoning model to inspect the repository and challenge the ordered phases, dependencies, metrics, and safety boundaries.
  - [ ] Antigravity records concrete findings and proposed changes in the plan file without modifying production code.
  - [ ] Codex independently checks topic ownership, control arbitration, timing assumptions, rollback, and acceptance metrics.
  - [ ] Codex returns a final synthesis and creates separate implementation tasks for approved phases.
- Checks:
  - Review `docs/response-optimization-plan.md` against the current ROS topic graph and startup scripts.
  - Verify that no recommendation routes autonomous output to `/cmd_vel_mux/input/teleop`.
  - Record model, assumptions, evidence, unresolved risks, and follow-up task IDs.
- Rollback: revert only planning-document changes; no runtime rollback is required because this task must not modify production code.
- Evidence: pending Antigravity research and Codex quality review.

## Review Protocol

After Antigravity reports completion, Codex must:

- inspect `git diff` and the files named by the task;
- verify that no command path crosses between base teleop and arm control;
- run static checks and relevant tests;
- mark the task accepted or add a follow-up task with the failure evidence.

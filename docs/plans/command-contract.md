# ROS Command Contract

## Topics

- Motion command input: `/robot_task_cmd`
- Motion status output: `/robot_task_status`
- Navigation command input: `/navigation_cmd`
- Navigation status output: `/navigation_status`
- Mission command input: `/mission_cmd`
- Mission status output: `/mission_status`
- Manipulation command input: `/manipulation_cmd`
- Manipulation status output: `/manipulation_status`
- Vision command input: `/vision_cmd`
- Vision status output: `/vision_status`
- Vision target pose output: `/vision/target_pose`
- Base teleop velocity input: `/cmd_vel_mux/input/teleop`
- Autonomous/task velocity input: `/cmd_vel_mux/input/navi`

## Message transport

- `/robot_task_cmd` uses `std_msgs/String`
- `/robot_task_status` uses `std_msgs/String`
- `/navigation_cmd` uses `std_msgs/String`
- `/navigation_status` uses `std_msgs/String`
- `/mission_cmd` uses `std_msgs/String`
- `/mission_status` uses `std_msgs/String`
- `/manipulation_cmd` uses `std_msgs/String`
- `/manipulation_status` uses `std_msgs/String`
- `/vision_cmd` uses `std_msgs/String`
- `/vision_status` uses `std_msgs/String`
- `/vision/target_pose` uses `std_msgs/String`
- Payload format is JSON string in both directions

## Command payload

```json
{
  "command_id": "cmd-123456",
  "intent": "move_linear",
  "parameters": {
    "target_distance_m": 0.2,
    "speed_mps": 0.1
  },
  "priority": "normal",
  "source": "web-ui",
  "timestamp": "2026-07-22T04:55:00Z"
}
```

## Status payload

```json
{
  "command_id": "cmd-123456",
  "state": "running",
  "message": "Executing move_linear",
  "updated_at": "2026-07-22T04:55:01Z"
}
```

## Supported intents now

- `stop_robot`
- `cancel_task`
- `move_linear`
- `rotate`

## Implemented navigation intents

- `go_to_waypoint`
- `go_to_pose`
- `return_home`

These intents are handled by `navigator_adapter.py` and require a working `move_base` action server plus `waypoints.yaml` for named waypoint resolution.

## Implemented manipulation intents

- `stow_arm`
- `ready_arm`
- `open_gripper`
- `close_gripper`
- `stop_arm`

`stow_arm`, `ready_arm`, `open_gripper`, `close_gripper`, `move_arm_joint`, and `stop_arm` have a real Dynamixel adapter path when `ARM_MOCK_ENABLED=0`. `move_arm_pose`, `pick_object`, and `place_object` remain mock/future intents until MoveIt, URDF, IK, collision checking, and grasp execution are integrated.

## Reserved intents

- khong con muc reserved trong runtime hien tai

`fetch_object` da co mission runtime co ban qua `mission_orchestrator.py`, voi baseline vision mock qua `object_localizer.py`.

## Runtime behavior

- `stop_robot` bypasses queued motion and publishes zero velocity immediately.
- `cancel_task` interrupts the active motion worker and publishes zero velocity.
- `move_linear` supports two modes:
  - distance-based: `target_distance_m` + optional `speed_mps`
  - time-based fallback: `speed_mps` + `duration_sec`
- For distance-based motion, the dispatcher subscribes to `/odom` and stops when the traveled XY distance reaches the requested target within tolerance.
- `rotate` publishes `Twist.angular.z` repeatedly for `duration_sec`.
- `go_to_waypoint` resolves a named waypoint from `waypoints.yaml` and sends a goal to `move_base`.
- `go_to_pose` sends an explicit pose goal to `move_base`.
- `return_home` resolves the configured home waypoint and sends a goal to `move_base`.
- `fetch_object` duoc route vao `/mission_cmd`, sau do `mission_orchestrator.py` goi navigation va vision theo state machine co ban.
- `stow_arm`, `ready_arm`, `open_gripper`, `close_gripper`, `move_arm_joint`, `move_arm_pose`, `pick_object`, `place_object`, `stop_arm` duoc route vao `/manipulation_cmd`.
- Motion values are clamped by dispatcher safety limits.
- Real arm joint goals are validated against the conservative software envelope documented in `docs/arm-control.md`.
- Real arm goals are interpolated by `manipulation_adapter.py`; the adapter publishes feedback-derived hold positions for `stop_arm`.

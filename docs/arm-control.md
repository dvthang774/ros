# Arm Control Runtime

## Hardware

The physical arm is the `rchomeedu_arm` 5-axis arm using Dynamixel AX-12 servos:

| Joint | Controller topic | State topic | Dynamixel ID |
|---|---|---|---:|
| waist | `/waist_controller/command` | `/waist_controller/state` | 1 |
| shoulder | `/shoulder_controller/command` | `/shoulder_controller/state` | 2 |
| elbow | `/elbow_controller/command` | `/elbow_controller/state` | 3 |
| wrist | `/wrist_controller/command` | `/wrist_controller/state` | 4 |
| hand/gripper | `/hand_controller/command` | `/hand_controller/state` | 5 |

The vendor arm launch uses 1 Mbps and controller limits `0..1023` in servo units. The Ubuntu launcher prefers the stable FTDI path `/dev/serial/by-id/usb-FTDI_USB__-__Serial_Converter_FT3WHSXA-if00-port0` and falls back to `/dev/ttyUSB0` when that alias is unavailable. The Ubuntu runtime must use ROS Kinetic/Python 2 for the vendor Dynamixel controller.

## Runtime Ownership

```text
WebUI / API
  -> rosbridge
  -> /manipulation_cmd (std_msgs/String, JSON)
  -> manipulation_adapter.py (Python 2)
  -> *_controller/command (std_msgs/Float64)
  -> dynamixel_manager
  -> AX-12 hardware
```

The arm command path is separate from mobile-base velocity:

- teleop base: `/cmd_vel_mux/input/teleop`
- autonomous base: `/cmd_vel_mux/input/navi`
- arm: `/manipulation_cmd`

No arm command should be sent to either velocity topic.

## Implemented Real-Hardware Intents

| Intent | Real runtime behavior |
|---|---|
| `stow_arm` | Smoothly moves to the reduced-load pose `[0.0, -1.20, 1.70, 0.45, 0.0]` radians |
| `ready_arm` | Smoothly moves to `[-1.0, -0.215, 1.508, 0.496, 0.0]` radians |
| `open_gripper` | Preserves the other four feedback positions and moves hand to `0.0` |
| `close_gripper` | Preserves the other four feedback positions and moves hand to `0.72` |
| `move_arm_joint` | Validates and smoothly interpolates a full/partial joint goal |
| `stop_arm` | Cancels interpolation and holds the latest feedback position |
| `stop_robot` | Cancels arm motion and holds position when routed to the arm adapter |

The real adapter currently rejects `move_arm_pose`, `pick_object`, and `place_object` as unsupported real execution. The mock adapter may report those intents as successful; that is not evidence of physical arm execution.

The gesture model's `grasp` label is intentionally different from the WebUI
`Close Gripper` button: it sends a partial `move_arm_joint` goal with
`hand=0.0` and preserves the current feedback positions of waist, shoulder,
elbow, and wrist. The adapter rejects this gesture if feedback for all five
joints is not available, rather than moving unspecified joints to stow.

## Safe Joint Envelope

The adapter validates goals in radians using this conservative envelope:

| Joint | Minimum | Maximum |
|---|---:|---:|
| waist | -2.60 | 2.60 |
| shoulder | -1.86 | 0.24 |
| elbow | 0.639 | 2.44 |
| wrist | -1.00 | 1.00 |
| hand | 0.00 | 0.72 |

These are software limits based on the vendor demo poses, not a substitute for a mechanical calibration. Test new limits at low speed with the arm unloaded.

The default stow pose was changed from the vendor demo endpoint pose to
`[0.0, -1.20, 1.70, 0.45, 0.0]` because the old shoulder/elbow/wrist values
were all at or near software travel endpoints and could preload the motors.
This is a reduced-load starting point, not a certified mechanical calibration.
If the arm still binds, press `Hold Arm`, remove load, and calibrate each joint
from feedback before changing the envelope.

## Smooth Motion

The adapter does not send one abrupt target for a joint goal. It interpolates all five joints at a bounded rate:

- default speed: `0.25 rad/s`
- default publish rate: `20 Hz`
- configurable parameters: `_motion_speed_rad_sec` and `_motion_publish_rate_hz`

Example Ubuntu startup override:

```bash
ARM_MOTION_SPEED_RAD_SEC=0.15 \
ARM_MOTION_PUBLISH_RATE_HZ=20 \
~/start_ubuntu_ros.sh restart
```

## Startup

Use the unified launcher so the Dynamixel manager and adapter are not duplicated:

```bash
source /opt/ros/kinetic/setup.bash
source ~/catkin_ws/devel/setup.bash
START_ARM=1 ARM_MOCK_ENABLED=0 START_MISSION_STACK=1 \
START_MAPPING=0 START_DEPTH_SCAN=0 KOBUKI_START_MODE=background \
~/start_ubuntu_ros.sh restart
```

Expected nodes:

```bash
rosnode list | grep -E 'dynamixel_manager|manipulation_adapter'
```

Expected output:

```text
/dynamixel_manager
/manipulation_adapter
```

## Hardware Preflight

Run these checks before using the WebUI arm panel:

```bash
ls -l /dev/serial/by-id/
rosnode list | grep dynamixel_manager
tail -n 80 ~/turtlebot/logs/arm.log
rostopic echo -n 1 /waist_controller/state
rostopic echo -n 1 /hand_controller/state
```

The arm is not ready if `arm.log` contains `No motors found`, if `dynamixel_manager` is absent, or if controller state topics have no publisher. Check USB power, the FTDI adapter, the stable `/dev/serial/by-id` mapping, and that `/dev/ttyUSB0` is not occupied by another process.

## WebUI Operation

1. Stop base teleop and release movement keys.
2. Use `Remember Current` before experimenting with a new pose.
3. Use `Load Stow` or `Return Saved Pose` to restore a known pose.
4. Move sliders in small increments and press `Send Joint Goal`.
5. Use `Open Gripper` or `Close Gripper` instead of guessing the hand slider value.
6. Use `Hold Arm` or `Stop Arm` when a motion must be interrupted.
7. Confirm feedback on the controller state topics and `/manipulation_status`.

The backend rejects a direct joint goal with HTTP `409` while teleop movement owns the control lease. This prevents base teleop and arm slider commands from being mixed.

## Direct ROS Test

Only use this with the arm physically clear:

```bash
rostopic pub -1 /manipulation_cmd std_msgs/String \
  '{data: "{\"command_id\":\"manual-stow\",\"intent\":\"stow_arm\",\"parameters\":{}}"}'
```

Observe:

```bash
rostopic echo /manipulation_status
rostopic echo -n 1 /wrist_controller/state
```

## Known Gaps

- No URDF/Xacro arm model is currently used for TF/RViz visualization.
- No MoveIt planning group or collision checking is connected.
- `move_arm_pose`, pick, and place remain future execution paths on real hardware.
- `joint_states` parity for the physical arm should be added before simulator/digital-twin integration.
- Mechanical joint limits and hand open/close calibration still need physical validation.

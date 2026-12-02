# Robot Response Optimization Plan

Status: Codex draft; Antigravity advanced-model research and Codex review are required before implementation.

## Goal

Make Jupiter respond predictably and quickly when WebUI teleop, gesture, follow, navigation, arm, camera, and LLM commands are active at the same time.

## Control Contract

```text
Emergency stop > manual teleop > gesture teleop > autonomous follow > mission/navigation > LLM planning
```

Base and arm remain separate:

- Base teleop: `/cmd_vel_mux/input/teleop`
- Autonomous base: `/cmd_vel_mux/input/navi`
- Final base output: `cmd_vel_mux` -> `/mobile_base/commands/velocity`
- Arm commands: `/manipulation_cmd`
- Camera/perception: `/camera_02/rgb/image_raw/compressed` -> `/vision/target_pose`

## Ordered Execution Plan

### Phase 0: Baseline and safety freeze

Record latency and ownership before modifying behavior.

- Capture `rostopic info` for teleop, navi, manipulation, camera, and status topics.
- Confirm only the intended node publishes each control input.
- Record WebUI request-to-status latency and camera-to-target-pose latency.
- Stop deployment if any autonomous node publishes to the teleop topic.

Exit criteria: a reproducible baseline and a topic ownership table.

### Phase 1: Single local control arbiter on Ubuntu

Create one deterministic arbiter for base control. WebUI, gesture, follow, and mission nodes submit intents to it; only the arbiter publishes the final base command.

- Add priority and lease ownership: emergency, manual, gesture, follow, mission.
- Add command TTL/heartbeat. Missing teleop heartbeat for `0.5-1.0s` publishes zero velocity.
- Reject stale commands by timestamp and command ID.
- Keep arm arbitration separate from base arbitration.

Exit criteria: no cross-publishing, no simultaneous base owners, and safe stop on timeout.

### Phase 2: Remove LLM from real-time control

- Keep LLM for intent parsing and high-level task planning only.
- Route teleop keyboard, gesture velocity, and follow velocity directly to local ROS control.
- Use a finite-state task executor for `follow`, `go_to`, `pick`, `place`, and `stop`.
- Require explicit acknowledgement between task stages.

Exit criteria: teleop and follow continue working when the LLM is slow or unavailable.

### Phase 3: Make command lifecycle explicit

Replace the ambiguous `queued` response with:

```text
accepted -> published -> running -> succeeded | failed | cancelled | timeout
```

- Give each command one owner and one status topic.
- Make cancel idempotent.
- Clear stale follow state when the follower publishes terminal status.
- Prevent duplicate requests in the backend and browser.
- Do not use a persisted `active` flag as proof that a ROS node is still running.

Exit criteria: every WebUI action reaches a terminal state or a visible timeout.

### Phase 4: Optimize teleop and arm response

- Keep teleop WebSocket persistent; do not open a request per key event.
- Send teleop heartbeat at `10-20 Hz` with local smoothing and acceleration limits.
- Coalesce arm slider updates and send only the newest goal after a short debounce.
- Keep one active arm goal; cancel the previous goal before accepting a new one.
- Publish arm feedback at a bounded rate instead of flooding the WebUI.

Exit criteria: no command burst, no stale slider goal, smooth arm motion, and stop on disconnect.

### Phase 5: Optimize Camera 02 perception

- Keep Camera 02 at a stable capture rate; process only the newest frame (`queue_size=1`).
- Decode/process at a bounded rate, initially `10-15 Hz`.
- Move expensive debug drawing and logging off the critical path.
- Tune ball ROI, confidence, hold timeout, and target-loss behavior.
- Publish one current `/vision/target_pose` with timestamp and confidence.

Exit criteria: target-pose latency is bounded and target loss produces a safe zero command.

### Phase 6: WebUI and rosbridge optimization

- Separate status subscriptions from command publishing.
- Stop polling when a WebSocket status stream is available.
- Disable buttons only while their specific request is in flight.
- Display `published`, `running`, and terminal status separately.
- Reconnect rosbridge without duplicating subscriptions or publishers.

Exit criteria: no duplicate requests, no stale UI lock, and clear status for every action.

### Phase 7: Integration and physical validation

Test in this order:

1. Static checks and unit tests without hardware.
2. ROS graph and topic ownership on Ubuntu.
3. Teleop with wheels lifted or safe test area.
4. Arm single-joint and stop tests.
5. Camera and ball tracking with base stationary.
6. Follow at low speed with emergency stop ready.
7. Combined WebUI, gesture, follow, and arm workflow.

Record latency p50/p95, dropped frames, command rate, target-loss recovery, and stop response for each test.

## Do Not Implement Yet

- Do not let the LLM publish `Twist` directly.
- Do not merge arm and base commands into one topic.
- Do not solve queue symptoms by increasing every ROS queue size.
- Do not run mock and real manipulation adapters simultaneously.
- Do not mark success from a WebUI HTTP `queued` response alone.

## Rollback

Deploy each phase independently. Keep the current startup scripts and topic configuration as a rollback profile. Revert the arbiter or routing change if any command is published to the wrong topic, if stop latency increases, or if a control lease cannot be released.

## Acceptance Metrics

- Teleop first command visible on ROS: <= 150 ms p95.
- Teleop stop after WebSocket disconnect: <= 500 ms.
- Arm command acknowledgement: <= 250 ms excluding physical motion time.
- Camera frame-to-target pose: <= 250 ms p95.
- Follow command-to-velocity output: <= 300 ms p95.
- No duplicate active follow or arm goals.
- Zero cross-routing between teleop, navi, and manipulation topics.

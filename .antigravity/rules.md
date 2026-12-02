# Antigravity Repository Rules

1. Read `/Users/admin/Desktop/ROS/AGENT_TASKS.md` before starting work.
2. Claim exactly one unclaimed `[ ]` task by changing it to `[~]`.
3. Do not modify code outside the claimed scope without documenting the reason in the task.
4. Run the task's checks before marking it `[x]`; use `[!]` for blocked work.
5. Never directly control physical ROS actuators as part of an unapproved test.
6. Preserve the repository's control channels: teleop `/cmd_vel_mux/input/teleop`, autonomous `/cmd_vel_mux/input/navi`, arm `/manipulation_cmd`.
7. For WebUI changes, provide browser verification. For ROS changes, provide topic/node verification and rollback instructions.

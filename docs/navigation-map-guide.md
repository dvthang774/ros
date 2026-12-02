# Map Navigation Guide

This guide describes the safe path from a saved occupancy map to a goal pose on Jupiter. It uses the existing ROS 1 stack: `map_server` + `amcl` + `move_base` + `navigator_adapter`.

## Pose meanings

- **Initial Pose** is the robot's estimated pose in the saved map. WebUI publishes it to `/initialpose`; AMCL uses it to initialize or correct localization. It is not a destination and does not move the robot.
- **Goal Pose** is a destination in the `map` frame. WebUI sends `go_to_pose` to `/navigation_cmd`; `navigator_adapter` converts it to a `move_base` action goal. This is the command that can move the base.
- **Home Pose** is a saved Goal Pose. `Return Home` sends the same pose again. It is stored by the backend and is not automatically persisted into the robot's map file.

## Preconditions

On Jupiter, verify the base and sensor streams before enabling navigation:

```bash
rostopic info /odom
rostopic info /scan
rosrun tf tf_echo odom base_footprint
```

`/odom` and `/scan` must have active publishers. The TF chain must include `odom -> base_footprint` and the scan frame must connect to `base_footprint`. Do not use the map navigation stack while `slam_gmapping` is publishing `map -> odom`; both gmapping and AMCL must not own that transform at the same time.

## Copy a saved map to Jupiter

The WebUI saves `lab.pgm` and `lab.yaml` in the local project's `saved_maps` directory. Copy both files to the same directory on Jupiter. The YAML `image:` entry must refer to the copied image filename.

```bash
cd /Users/admin/Desktop/ROS
ssh mustar@100.83.208.10 'mkdir -p ~/robot/saved_maps'
scp saved_maps/lab.yaml saved_maps/lab.pgm \
  mustar@100.83.208.10:/home/mustar/robot/saved_maps/
```

If the map has another name, replace `lab` in both paths.

## Start order

1. Start the normal Jupiter base, camera, and depth scan stack. Keep `START_MAPPING=0` for localization on a saved map.
2. Stop any existing gmapping process before starting AMCL:

```bash
pkill -f slam_gmapping || true
```

3. From the WebUI Runtime tab, start **Map navigation / AMCL / move_base**. The operator session syncs `map_navigation.launch` and `run_navigation_stack.sh` to Jupiter.

For a direct robot-side start, use:

```bash
export NAVIGATION_MAP_FILE=/home/mustar/robot/saved_maps/lab.yaml
~/robot/scripts/operations/run_navigation_stack.sh start
```

The stack must expose `/map_server`, `/amcl`, `/move_base`, and `/navigator_adapter` before a goal is sent. The adapter waits for the `move_base` action server, so a missing or broken `move_base` process is a failed startup, not a usable navigation state.

## Use the WebUI

1. Open **Operations → Map** and wait for the occupancy grid to show a non-empty size.
2. Select **Set Initial Pose**, click the robot's known location, drag to set heading, then confirm. Check `/amcl_pose` and `map -> odom` before moving.
3. Select **Go To Pose**, click a free cell, drag to set the final heading, then confirm. Keep the robot in a cleared test area and use a short goal first.
4. Use **Set Initial Pose** with `Set Home` when the current pose should become the return point. `Return Home` reuses that saved pose.
5. Stop navigation or press the WebUI stop control if the robot behaves unexpectedly. Release Teleop before using a map goal; the backend rejects navigation while Teleop is active.

## Read-only verification

Run these before authorizing a physical goal:

```bash
rosnode list | grep -E '/map_server|/amcl|/move_base|/navigator_adapter'
rostopic info /map
rostopic info /initialpose
rostopic info /navigation_cmd
rostopic info /navigation_status
rosrun tf tf_echo map odom
rosrun tf tf_echo map base_footprint
```

Expected: `/map` is published by `map_server`, `/initialpose` has an AMCL subscriber, `/navigation_cmd` has `/navigator_adapter` as subscriber, and `map -> base_footprint` resolves. A queued WebUI response alone does not prove that the robot can move.

## Common failures

- **Map unavailable:** `map_server` could not read the YAML or the PGM path inside it is wrong.
- **No map-to-odom TF:** AMCL is not receiving valid scan/odom data, or gmapping is still running.
- **Goal queued but no movement:** `/navigator_adapter` or `/move_base` is absent, or the costmap rejects the goal. Inspect `~/robot/logs/navigation_stack/*.log`.
- **Teleop and navigation conflict:** stop Follow, release keyboard Teleop, then retry. Teleop uses `/cmd_vel_mux/input/teleop`; navigation uses `/cmd_vel_mux/input/navi`.

## Stop and rollback

```bash
~/robot/scripts/operations/run_navigation_stack.sh stop
```

To return to mapping, stop navigation first, then start the approved Camera 02 mapping runtime. Never run AMCL/map_server and gmapping concurrently.

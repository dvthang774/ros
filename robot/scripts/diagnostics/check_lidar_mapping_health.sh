#!/usr/bin/env bash
set -euo pipefail

ROS_SETUP="/opt/ros/kinetic/setup.bash"
CATKIN_SETUP="${HOME}/catkin_ws/devel/setup.bash"

source "${ROS_SETUP}"
source "${CATKIN_SETUP}"

echo "== ROS nodes =="
rosnode list | grep -E 'mobile_base|rplidar|slam_gmapping|amcl|move_base|rosbridge|task_dispatcher' || true
echo

echo "== Topic availability =="
for topic in /scan /odom /map; do
  if rostopic list | grep -qx "${topic}"; then
    echo "[OK] ${topic}"
  else
    echo "[MISSING] ${topic}"
  fi
done
echo

echo "== /scan info =="
rostopic info /scan || true
echo

echo "== /scan sample =="
rostopic echo -n 1 /scan || true
echo

echo "== /scan rate =="
timeout 5 rostopic hz /scan || true
echo

echo "== /odom info =="
rostopic info /odom || true
echo

echo "== /odom sample =="
rostopic echo -n 1 /odom || true
echo

echo "== /odom rate =="
timeout 5 rostopic hz /odom || true
echo

echo "== /map info =="
rostopic info /map || true
echo

echo "== /map sample =="
rostopic echo -n 1 /map || true
echo

cat <<'EOF'
== RViz map display checklist ==
1. Start mapping:
   roslaunch <your_package> lidar_mapping.launch
2. Open RViz:
   rviz
3. Set Fixed Frame to:
   map
4. Add displays:
   - Map            topic: /map
   - LaserScan      topic: /scan
   - TF
   - Odometry       topic: /odom
5. Drive robot slowly to build the map, then save with:
   rosrun map_server map_saver -f ~/maps/jupyter_room
EOF

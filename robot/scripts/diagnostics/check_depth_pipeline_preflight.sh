#!/usr/bin/env bash
set -euo pipefail

ROS_SETUP="${ROS_SETUP:-/opt/ros/kinetic/setup.bash}"
CATKIN_SETUP="${CATKIN_SETUP:-${HOME}/catkin_ws/devel/setup.bash}"

DEPTH_IMAGE_TOPIC="${DEPTH_IMAGE_TOPIC:-/camera_02/depth/image_rect_raw}"
CAMERA_INFO_TOPIC="${CAMERA_INFO_TOPIC:-/camera_02/depth/camera_info}"
SCAN_TOPIC="${SCAN_TOPIC:-/scan}"
CAMERA_FRAME="${CAMERA_FRAME:-camera_02_link}"
BASE_FRAME="${BASE_FRAME:-base_link}"
HZ_SAMPLE_SEC="${HZ_SAMPLE_SEC:-5}"
SCAN_MAX_AGE_SEC="${SCAN_MAX_AGE_SEC:-2.0}"

if [[ -f "${ROS_SETUP}" ]]; then
  # shellcheck disable=SC1090
  source "${ROS_SETUP}"
fi

if [[ -f "${CATKIN_SETUP}" ]]; then
  # shellcheck disable=SC1090
  source "${CATKIN_SETUP}"
fi

failures=0

print_header() {
  echo
  echo "== $1 =="
}

mark_ok() {
  echo "[OK] $1"
}

mark_fail() {
  echo "[FAIL] $1"
  failures=$((failures + 1))
}

topic_exists() {
  rostopic list 2>/dev/null | grep -qx "$1"
}

print_header "Depth Pipeline Preflight"
echo "depth_image_topic=${DEPTH_IMAGE_TOPIC}"
echo "camera_info_topic=${CAMERA_INFO_TOPIC}"
echo "scan_topic=${SCAN_TOPIC}"
echo "camera_frame=${CAMERA_FRAME}"
echo "base_frame=${BASE_FRAME}"

print_header "Topic availability"
for topic in "${DEPTH_IMAGE_TOPIC}" "${CAMERA_INFO_TOPIC}" "${SCAN_TOPIC}"; do
  if topic_exists "${topic}"; then
    mark_ok "${topic} exists"
  else
    mark_fail "${topic} missing"
  fi
done

print_header "Node availability"
if rosnode list 2>/dev/null | grep -q "/depthimage_to_laserscan"; then
  mark_ok "depthimage_to_laserscan node is running"
else
  mark_fail "depthimage_to_laserscan node not found"
fi

print_header "Rate checks"
echo "-- ${DEPTH_IMAGE_TOPIC}"
timeout "${HZ_SAMPLE_SEC}" rostopic hz "${DEPTH_IMAGE_TOPIC}" || true
echo "-- ${SCAN_TOPIC}"
timeout "${HZ_SAMPLE_SEC}" rostopic hz "${SCAN_TOPIC}" || true

print_header "CameraInfo sample"
if timeout 10 rostopic echo -n 1 "${CAMERA_INFO_TOPIC}"; then
  mark_ok "camera_info sample received"
else
  mark_fail "camera_info sample unavailable"
fi

print_header "TF check"
if timeout 5 rosrun tf tf_echo "${BASE_FRAME}" "${CAMERA_FRAME}" >/dev/null 2>&1; then
  mark_ok "TF ${BASE_FRAME} -> ${CAMERA_FRAME} available"
else
  mark_fail "TF ${BASE_FRAME} -> ${CAMERA_FRAME} unavailable"
fi

print_header "Synthetic scan quality"
python3 - "${SCAN_TOPIC}" "${SCAN_MAX_AGE_SEC}" <<'PY'
import math
import sys
import time

import rospy
from sensor_msgs.msg import LaserScan

topic = sys.argv[1]
max_age_sec = float(sys.argv[2])

result = {
    "received": False,
    "age_sec": None,
    "count": 0,
    "finite": 0,
    "nan": 0,
    "inf": 0,
    "valid_ratio": 0.0,
}

def callback(msg: LaserScan):
    result["received"] = True
    now = rospy.Time.now()
    if now and msg.header.stamp:
        result["age_sec"] = max(0.0, (now - msg.header.stamp).to_sec())
    ranges = list(msg.ranges)
    result["count"] = len(ranges)
    for value in ranges:
        if math.isnan(value):
            result["nan"] += 1
        elif math.isinf(value):
            result["inf"] += 1
        else:
            result["finite"] += 1
    if result["count"] > 0:
        result["valid_ratio"] = result["finite"] / float(result["count"])

rospy.init_node("depth_pipeline_preflight_check", anonymous=True, disable_signals=True)
sub = rospy.Subscriber(topic, LaserScan, callback, queue_size=1)
deadline = time.time() + 10.0
rate = rospy.Rate(20)
while not rospy.is_shutdown() and time.time() < deadline and not result["received"]:
    rate.sleep()

if not result["received"]:
    print("[FAIL] no LaserScan message received")
    sys.exit(2)

print(f"ranges_count={result['count']}")
print(f"finite_ranges={result['finite']}")
print(f"nan_ranges={result['nan']}")
print(f"inf_ranges={result['inf']}")
print(f"valid_range_ratio={result['valid_ratio']:.3f}")
if result["age_sec"] is not None:
    print(f"scan_age_sec={result['age_sec']:.3f}")

if result["count"] == 0:
    print("[FAIL] LaserScan has zero ranges")
    sys.exit(3)
if result["nan"] == result["count"]:
    print("[FAIL] every range is NaN")
    sys.exit(4)
if result["age_sec"] is not None and result["age_sec"] > max_age_sec:
    print("[FAIL] scan timestamp is stale")
    sys.exit(5)

print("[OK] LaserScan sample is usable")
PY
if [[ $? -ne 0 ]]; then
  failures=$((failures + 1))
fi

print_header "Exit summary"
if [[ ${failures} -eq 0 ]]; then
  echo "depth-ready"
else
  echo "depth-not-ready"
fi
echo "failures=${failures}"

exit "${failures}"

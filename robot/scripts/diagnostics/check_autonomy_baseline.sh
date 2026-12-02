#!/usr/bin/env bash
set -euo pipefail

ROS_SETUP="${ROS_SETUP:-/opt/ros/kinetic/setup.bash}"
CATKIN_SETUP="${CATKIN_SETUP:-${HOME}/catkin_ws/devel/setup.bash}"

ODOM_TOPIC="${ODOM_TOPIC:-/odom}"
MAP_TOPIC="${MAP_TOPIC:-/map}"
SCAN_TOPIC="${SCAN_TOPIC:-/scan}"
NAV_STATUS_TOPIC="${NAV_STATUS_TOPIC:-/navigation_status}"
BASE_FRAME="${BASE_FRAME:-base_link}"
ODOM_FRAME="${ODOM_FRAME:-odom}"
MAP_FRAME="${MAP_FRAME:-map}"
HZ_SAMPLE_SEC="${HZ_SAMPLE_SEC:-5}"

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

print_header "Autonomy Baseline Audit"
echo "odom_topic=${ODOM_TOPIC}"
echo "map_topic=${MAP_TOPIC}"
echo "scan_topic=${SCAN_TOPIC}"
echo "navigation_status_topic=${NAV_STATUS_TOPIC}"

print_header "Core topics"
for topic in "${ODOM_TOPIC}" "${MAP_TOPIC}" "${SCAN_TOPIC}" "${NAV_STATUS_TOPIC}"; do
  if topic_exists "${topic}"; then
    mark_ok "${topic} exists"
  else
    mark_fail "${topic} missing"
  fi
done

print_header "Move base and navigation nodes"
if rosnode list 2>/dev/null | grep -q "/move_base"; then
  mark_ok "move_base node is running"
else
  mark_fail "move_base node not found"
fi

if rosnode list 2>/dev/null | grep -q "/navigator_adapter"; then
  mark_ok "navigator_adapter node is running"
else
  mark_fail "navigator_adapter node not found"
fi

print_header "TF checks"
for tf_pair in "${MAP_FRAME} ${ODOM_FRAME}" "${ODOM_FRAME} ${BASE_FRAME}" "${MAP_FRAME} ${BASE_FRAME}"; do
  from_frame="${tf_pair%% *}"
  to_frame="${tf_pair##* }"
  if timeout 5 rosrun tf tf_echo "${from_frame}" "${to_frame}" >/dev/null 2>&1; then
    mark_ok "TF ${from_frame} -> ${to_frame} available"
  else
    mark_fail "TF ${from_frame} -> ${to_frame} unavailable"
  fi
done

print_header "Topic samples"
for topic in "${ODOM_TOPIC}" "${MAP_TOPIC}" "${NAV_STATUS_TOPIC}"; do
  echo "-- ${topic}"
  if timeout 10 rostopic echo -n 1 "${topic}"; then
    mark_ok "${topic} sample received"
  else
    mark_fail "${topic} sample unavailable"
  fi
done

print_header "Rate checks"
echo "-- ${ODOM_TOPIC}"
timeout "${HZ_SAMPLE_SEC}" rostopic hz "${ODOM_TOPIC}" || true
echo "-- ${MAP_TOPIC}"
timeout "${HZ_SAMPLE_SEC}" rostopic hz "${MAP_TOPIC}" || true

print_header "Move base action topics"
for topic in /move_base/goal /move_base/status /move_base/result; do
  if topic_exists "${topic}"; then
    mark_ok "${topic} exists"
  else
    mark_fail "${topic} missing"
  fi
done

print_header "Costmap topics"
for topic in /move_base/global_costmap/costmap /move_base/local_costmap/costmap; do
  if topic_exists "${topic}"; then
    mark_ok "${topic} exists"
  else
    echo "[WARN] ${topic} missing"
  fi
done

print_header "Exit summary"
if [[ ${failures} -eq 0 ]]; then
  echo "autonomy-baseline-ready"
else
  echo "autonomy-baseline-not-ready"
fi
echo "failures=${failures}"

exit "${failures}"

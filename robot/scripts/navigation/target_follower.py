#!/usr/bin/env python
import json
import math
import threading
import time

import rospy
from geometry_msgs.msg import Twist
from std_msgs.msg import String


class TargetFollower(object):
    def __init__(self):
        self.command_topic = rospy.get_param("~command_topic", "/follow_cmd")
        self.status_topic = rospy.get_param("~status_topic", "/follow_status")
        self.target_pose_topic = rospy.get_param("~target_pose_topic", "/vision/target_pose")
        self.cmd_vel_topic = rospy.get_param("~cmd_vel_topic", "/cmd_vel_mux/input/teleop")
        self.publish_rate_hz = float(rospy.get_param("~publish_rate_hz", 15.0))
        self.default_desired_distance_m = float(rospy.get_param("~desired_distance_m", 0.8))
        self.default_max_linear_speed = float(rospy.get_param("~max_linear_speed", 0.15))
        self.default_max_angular_speed = float(rospy.get_param("~max_angular_speed", 0.8))
        self.default_lost_timeout_sec = float(rospy.get_param("~lost_timeout_sec", 2.0))
        self.default_min_safe_distance_m = float(rospy.get_param("~min_safe_distance_m", 0.35))
        self.distance_tolerance_m = float(rospy.get_param("~distance_tolerance_m", 0.05))
        self.heading_tolerance_rad = float(rospy.get_param("~heading_tolerance_rad", 0.06))
        self.rotate_first_threshold_rad = float(rospy.get_param("~rotate_first_threshold_rad", 0.45))
        self.kp_linear = float(rospy.get_param("~kp_linear", 0.6))
        self.kp_angular = float(rospy.get_param("~kp_angular", 1.4))
        self.kd_angular = float(rospy.get_param("~kd_angular", 0.12))

        self._lock = threading.Lock()
        self._active = False
        self._active_command_id = None
        self._latest_pose = None
        self._latest_pose_at = 0.0
        self._ever_seen_target = False
        self._desired_distance_m = self.default_desired_distance_m
        self._max_linear_speed = self.default_max_linear_speed
        self._max_angular_speed = self.default_max_angular_speed
        self._lost_timeout_sec = self.default_lost_timeout_sec
        self._min_safe_distance_m = self.default_min_safe_distance_m
        self._last_heading_error = 0.0
        self._last_heading_error_at = 0.0
        self._last_status_key = None

        self.cmd_vel_pub = rospy.Publisher(self.cmd_vel_topic, Twist, queue_size=10)
        self.status_pub = rospy.Publisher(self.status_topic, String, queue_size=20)
        self.command_sub = rospy.Subscriber(self.command_topic, String, self._on_command, queue_size=20)
        self.target_pose_sub = rospy.Subscriber(self.target_pose_topic, String, self._on_target_pose, queue_size=20)

        self._worker = threading.Thread(target=self._spin_loop)
        self._worker.daemon = True
        self._worker.start()

    def _on_command(self, message):
        try:
            payload = json.loads(message.data)
        except ValueError:
            self._publish_status(None, "failed", "Invalid JSON follow command")
            return

        command_id = payload.get("command_id")
        intent = payload.get("intent")
        parameters = payload.get("parameters", {})
        if not command_id or not intent:
            self._publish_status(command_id, "failed", "Missing command_id or intent")
            return

        if intent in ("stop_follow", "cancel_task", "stop_robot"):
            self._stop_follow(command_id, "Follow stopped")
            return

        if intent != "follow_object":
            return

        with self._lock:
            self._active = True
            self._active_command_id = command_id
            self._latest_pose = None
            self._latest_pose_at = 0.0
            self._ever_seen_target = False
            self._desired_distance_m = float(parameters.get("desired_distance_m", self.default_desired_distance_m))
            self._max_linear_speed = float(parameters.get("max_linear_speed", self.default_max_linear_speed))
            self._max_angular_speed = float(parameters.get("max_angular_speed", self.default_max_angular_speed))
            self._lost_timeout_sec = float(parameters.get("lost_timeout_sec", self.default_lost_timeout_sec))
            self._min_safe_distance_m = float(parameters.get("min_safe_distance_m", self.default_min_safe_distance_m))
            self._last_heading_error = 0.0
            self._last_heading_error_at = 0.0
            self._last_status_key = None

        self._publish_status(command_id, "running", "Waiting for target pose")

    def _on_target_pose(self, message):
        try:
            payload = json.loads(message.data)
        except ValueError:
            return

        command_id = payload.get("command_id")
        position = payload.get("position", {})
        if not command_id:
            return

        with self._lock:
            if not self._active or command_id != self._active_command_id:
                return
            try:
                self._latest_pose = {
                    "x": float(position["x"]),
                    "y": float(position["y"]),
                    "z": float(position.get("z", 0.0)),
                }
            except (KeyError, TypeError, ValueError):
                return
            self._latest_pose_at = time.time()
            self._ever_seen_target = True

    def _spin_loop(self):
        rate = rospy.Rate(max(self.publish_rate_hz, 1.0))
        while not rospy.is_shutdown():
            self._step()
            rate.sleep()

    def _step(self):
        with self._lock:
            active = self._active
            command_id = self._active_command_id
            pose = self._latest_pose
            latest_pose_at = self._latest_pose_at
            ever_seen_target = self._ever_seen_target
            desired_distance_m = self._desired_distance_m
            max_linear_speed = self._max_linear_speed
            max_angular_speed = self._max_angular_speed
            lost_timeout_sec = self._lost_timeout_sec
            min_safe_distance_m = self._min_safe_distance_m

        if not active:
            return

        now = time.time()
        if pose is None:
            self._publish_zero_twist()
            self._publish_status_once(command_id, "running", "Searching for target", "searching")
            return

        age = now - latest_pose_at
        if age > lost_timeout_sec:
            self._publish_zero_twist()
            if ever_seen_target:
                self._publish_status(command_id, "failed", "Target lost")
                with self._lock:
                    self._active = False
                    self._active_command_id = None
                    self._latest_pose = None
                return
            self._publish_status_once(command_id, "running", "Waiting for fresh target pose", "waiting")
            return

        x = pose["x"]
        y = pose["y"]
        distance_error = x - desired_distance_m
        heading_error = math.atan2(y, max(x, 1e-6))

        if x <= min_safe_distance_m:
            self._publish_zero_twist()
            self._publish_status_once(command_id, "running", "Target too close; holding position", "too_close")
            return

        linear_x = self.kp_linear * distance_error
        if abs(distance_error) < self.distance_tolerance_m:
            linear_x = 0.0

        derivative = 0.0
        with self._lock:
            if self._last_heading_error_at > 0.0:
                dt = max(now - self._last_heading_error_at, 1e-3)
                derivative = (heading_error - self._last_heading_error) / dt
            self._last_heading_error = heading_error
            self._last_heading_error_at = now

        angular_z = (self.kp_angular * heading_error) + (self.kd_angular * derivative)
        if abs(heading_error) < self.heading_tolerance_rad:
            angular_z = 0.0

        if abs(heading_error) > self.rotate_first_threshold_rad:
            linear_x = 0.0

        linear_x = max(-max_linear_speed, min(max_linear_speed, linear_x))
        angular_z = max(-max_angular_speed, min(max_angular_speed, angular_z))

        twist = Twist()
        twist.linear.x = linear_x
        twist.angular.z = angular_z
        self.cmd_vel_pub.publish(twist)
        self._publish_status_once(
            command_id,
            "running",
            "Tracking target x=%.2f y=%.2f vx=%.2f wz=%.2f" % (x, y, linear_x, angular_z),
            "tracking",
        )

    def _publish_zero_twist(self):
        self.cmd_vel_pub.publish(Twist())

    def _stop_follow(self, command_id, message):
        with self._lock:
            active_command_id = self._active_command_id or command_id
            self._active = False
            self._active_command_id = None
            self._latest_pose = None
            self._latest_pose_at = 0.0
            self._ever_seen_target = False
            self._last_heading_error = 0.0
            self._last_heading_error_at = 0.0
            self._last_status_key = None
        self._publish_zero_twist()
        self._publish_status(active_command_id, "cancelled", message)

    def _publish_status_once(self, command_id, state, message, status_key):
        with self._lock:
            if self._last_status_key == status_key:
                return
            self._last_status_key = status_key
        self._publish_status(command_id, state, message)

    def _publish_status(self, command_id, state, message):
        payload = {
            "command_id": command_id,
            "state": state,
            "message": message,
            "updated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        }
        self.status_pub.publish(String(data=json.dumps(payload)))


def main():
    rospy.init_node("target_follower")
    TargetFollower()
    rospy.spin()


if __name__ == "__main__":
    main()

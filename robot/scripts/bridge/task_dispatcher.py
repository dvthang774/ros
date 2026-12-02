#!/usr/bin/env python
import json
import math
import threading
import time
from nav_msgs.msg import Odometry
import rospy
from geometry_msgs.msg import Twist
from std_msgs.msg import String


class TaskDispatcher:
    def __init__(self):
        self.command_topic = rospy.get_param("~command_topic", "/robot_task_cmd")
        self.status_topic = rospy.get_param("~status_topic", "/robot_task_status")
        self.cmd_vel_topic = rospy.get_param(
            "~cmd_vel_topic",
            "/cmd_vel_mux/input/navi",
        )
        self.default_publish_rate_hz = float(rospy.get_param("~default_publish_rate_hz", 10.0))
        self.max_linear_speed = float(rospy.get_param("~max_linear_speed", 0.25))
        self.max_angular_speed = float(rospy.get_param("~max_angular_speed", 1.0))
        self.max_duration_sec = float(rospy.get_param("~max_duration_sec", 10.0))
        self.odom_topic = rospy.get_param("~odom_topic", "/odom")
        self.distance_tolerance_m = float(rospy.get_param("~distance_tolerance_m", 0.02))
        self.odom_wait_timeout_sec = float(rospy.get_param("~odom_wait_timeout_sec", 2.0))

        self._lock = threading.Lock()
        self._cancel_event = threading.Event()
        self._worker_thread = None
        self._active_command_id = None
        self._latest_odom = None
        self._latest_pose_xy = None

        self._cmd_vel_pub = rospy.Publisher(self.cmd_vel_topic, Twist, queue_size=10)
        self._status_pub = rospy.Publisher(self.status_topic, String, queue_size=20)
        self._command_sub = rospy.Subscriber(self.command_topic, String, self._on_command, queue_size=20)
        self._odom_sub = rospy.Subscriber(self.odom_topic, Odometry, self._on_odom, queue_size=20)

        rospy.loginfo(
            "task_dispatcher configured: command_topic=%s status_topic=%s cmd_vel_topic=%s odom_topic=%s",
            self.command_topic,
            self.status_topic,
            self.cmd_vel_topic,
            self.odom_topic,
        )

    def _on_command(self, message):
        try:
            payload = json.loads(message.data)
        except ValueError:
            rospy.logwarn("Received invalid JSON on %s", self.command_topic)
            self._publish_status(None, "failed", "Invalid JSON command payload")
            return

        command_id = payload.get("command_id")
        intent = payload.get("intent")
        parameters = payload.get("parameters", {})

        if not command_id or not intent:
            self._publish_status(command_id, "failed", "Missing command_id or intent")
            return

        rospy.loginfo("Received command_id=%s intent=%s", command_id, intent)

        if intent == "stop_robot":
            self._cancel_current_motion()
            self._publish_zero_twist()
            self._publish_status(command_id, "succeeded", "Robot stopped")
            return

        if intent == "cancel_task":
            self._cancel_current_motion()
            self._publish_zero_twist()
            self._publish_status(command_id, "cancelled", "Active task cancelled")
            return

        if intent not in ("move_linear", "rotate"):
            self._publish_status(command_id, "failed", "Unsupported intent on current robot runtime")
            return

        worker = threading.Thread(
            target=self._execute_motion,
            args=(command_id, intent, parameters),
        )
        worker.daemon = True

        with self._lock:
            self._cancel_current_motion_locked()
            self._cancel_event = threading.Event()
            self._active_command_id = command_id
            self._worker_thread = worker

        worker.start()

    def _execute_motion(self, command_id, intent, parameters):
        try:
            motion_plan = self._build_motion(intent, parameters)
        except ValueError as exc:
            self._publish_status(command_id, "failed", str(exc))
            return

        self._publish_status(command_id, "running", "Executing %s" % intent)

        rate = rospy.Rate(self.default_publish_rate_hz)
        deadline = time.time() + motion_plan["duration_sec"]
        start_pose_xy = None
        target_distance_m = motion_plan.get("target_distance_m")

        if target_distance_m is not None:
            start_pose_xy = self._wait_for_pose_xy()
            if start_pose_xy is None:
                self._publish_status(command_id, "failed", "No odometry available for distance-based move")
                return
            rospy.loginfo(
                "Distance-based move: command_id=%s target_distance_m=%.3f speed_mps=%.3f",
                command_id,
                target_distance_m,
                motion_plan["twist"].linear.x,
            )

        while not rospy.is_shutdown() and time.time() < deadline:
            if self._cancel_event.is_set():
                self._publish_zero_twist()
                self._publish_status(command_id, "cancelled", "Command interrupted")
                return

            if target_distance_m is not None and start_pose_xy is not None:
                current_pose_xy = self._latest_pose_xy
                if current_pose_xy is not None:
                    traveled_distance_m = self._distance_xy(start_pose_xy, current_pose_xy)
                    if traveled_distance_m + self.distance_tolerance_m >= abs(target_distance_m):
                        self._publish_zero_twist()
                        self._publish_status(
                            command_id,
                            "succeeded",
                            "Target distance reached (%.3f m)" % traveled_distance_m,
                        )
                        return

            self._cmd_vel_pub.publish(motion_plan["twist"])
            rate.sleep()

        self._publish_zero_twist()
        if target_distance_m is not None:
            current_pose_xy = self._latest_pose_xy
            traveled_distance_m = 0.0
            if start_pose_xy is not None and current_pose_xy is not None:
                traveled_distance_m = self._distance_xy(start_pose_xy, current_pose_xy)
            self._publish_status(
                command_id,
                "failed",
                "Distance move timed out after %.3f m" % traveled_distance_m,
            )
            return

        self._publish_status(command_id, "succeeded", "Command completed")

    def _build_motion(self, intent, parameters):
        twist = Twist()

        if intent == "move_linear":
            target_distance_m = parameters.get("target_distance_m")
            speed_mps = abs(float(parameters.get("speed_mps", 0.0)))
            speed_mps = min(speed_mps, self.max_linear_speed)

            if target_distance_m is not None:
                target_distance_m = float(target_distance_m)
                if target_distance_m == 0.0:
                    raise ValueError("target_distance_m must not be zero")
                if speed_mps == 0.0:
                    speed_mps = min(0.1, self.max_linear_speed)
                twist.linear.x = speed_mps if target_distance_m > 0.0 else -speed_mps
                duration_sec = min(
                    max(abs(target_distance_m) / max(speed_mps, 1e-6) + 2.0, 1.0),
                    self.max_duration_sec,
                )
                return {
                    "twist": twist,
                    "duration_sec": duration_sec,
                    "target_distance_m": target_distance_m,
                }

            duration_sec = float(parameters.get("duration_sec", 0.0))
            duration_sec = max(0.0, min(duration_sec, self.max_duration_sec))
            speed = float(parameters.get("speed_mps", 0.0))
            speed = max(-self.max_linear_speed, min(speed, self.max_linear_speed))
            if duration_sec <= 0.0:
                raise ValueError("duration_sec must be greater than zero")
            if speed == 0.0:
                raise ValueError("speed_mps must not be zero")
            twist.linear.x = speed
            return {"twist": twist, "duration_sec": duration_sec}

        if intent == "rotate":
            duration_sec = float(parameters.get("duration_sec", 0.0))
            duration_sec = max(0.0, min(duration_sec, self.max_duration_sec))
            if duration_sec <= 0.0:
                raise ValueError("duration_sec must be greater than zero")
            speed = float(parameters.get("angular_speed_rps", 0.0))
            speed = max(-self.max_angular_speed, min(speed, self.max_angular_speed))
            if speed == 0.0:
                raise ValueError("angular_speed_rps must not be zero")
            twist.angular.z = speed
            return {"twist": twist, "duration_sec": duration_sec}

        raise ValueError("Unsupported motion intent")

    def _on_odom(self, message):
        self._latest_odom = message
        pose = message.pose.pose.position
        self._latest_pose_xy = (pose.x, pose.y)

    def _wait_for_pose_xy(self):
        if self._latest_pose_xy is not None:
            return self._latest_pose_xy

        deadline = time.time() + self.odom_wait_timeout_sec
        rate = rospy.Rate(20)
        while not rospy.is_shutdown() and time.time() < deadline:
            if self._latest_pose_xy is not None:
                return self._latest_pose_xy
            rate.sleep()
        return None

    @staticmethod
    def _distance_xy(start_xy, end_xy):
        return math.hypot(end_xy[0] - start_xy[0], end_xy[1] - start_xy[1])

    def _publish_zero_twist(self):
        self._cmd_vel_pub.publish(Twist())

    def _publish_status(self, command_id, state, message):
        payload = {
            "command_id": command_id,
            "state": state,
            "message": message,
            "updated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        }
        self._status_pub.publish(String(data=json.dumps(payload)))

    def _cancel_current_motion(self):
        with self._lock:
            self._cancel_current_motion_locked()

    def _cancel_current_motion_locked(self):
        self._cancel_event.set()
        self._active_command_id = None


def main():
    rospy.init_node("task_dispatcher")
    TaskDispatcher()
    rospy.loginfo("task_dispatcher started")
    rospy.spin()


if __name__ == "__main__":
    main()

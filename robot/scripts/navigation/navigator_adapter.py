#!/usr/bin/env python
import json
import math
import os
import threading
import time

import actionlib
import rospy
import yaml
from actionlib_msgs.msg import GoalStatus
from geometry_msgs.msg import PoseStamped, Quaternion
from move_base_msgs.msg import MoveBaseAction, MoveBaseGoal
from std_msgs.msg import String


def yaw_to_quaternion(yaw):
    half_yaw = yaw * 0.5
    return Quaternion(
        x=0.0,
        y=0.0,
        z=math.sin(half_yaw),
        w=math.cos(half_yaw),
    )


class NavigatorAdapter(object):
    def __init__(self):
        robot_root = os.path.dirname(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        )
        default_waypoints = os.path.join(
            robot_root,
            "config",
            "navigation",
            "waypoints.yaml",
        )
        self.command_topic = rospy.get_param("~command_topic", "/navigation_cmd")
        self.status_topic = rospy.get_param("~status_topic", "/navigation_status")
        self.goal_topic = rospy.get_param("~goal_topic", "/navigation/goal_pose")
        self.current_waypoint_topic = rospy.get_param("~current_waypoint_topic", "/navigation/current_waypoint")
        self.move_base_action = rospy.get_param("~move_base_action", "move_base")
        self.default_frame_id = rospy.get_param("~default_frame_id", "map")
        self.home_waypoint = rospy.get_param("~home_waypoint", "home")
        self.waypoints_file = rospy.get_param("~waypoints_file", default_waypoints)
        self.action_timeout_sec = float(rospy.get_param("~action_timeout_sec", 120.0))

        self._lock = threading.Lock()
        self._cancel_event = threading.Event()
        self._worker = None
        self._active_command_id = None

        self.waypoints = self._load_waypoints(self.waypoints_file)
        self.status_pub = rospy.Publisher(self.status_topic, String, queue_size=20)
        self.goal_pub = rospy.Publisher(self.goal_topic, PoseStamped, queue_size=10)
        self.current_waypoint_pub = rospy.Publisher(self.current_waypoint_topic, String, queue_size=10)
        self.command_sub = rospy.Subscriber(self.command_topic, String, self._on_command, queue_size=20)
        self.move_base_client = actionlib.SimpleActionClient(self.move_base_action, MoveBaseAction)

        rospy.loginfo("navigator_adapter waiting for move_base action: %s", self.move_base_action)
        self.move_base_client.wait_for_server()
        rospy.loginfo(
            "navigator_adapter ready: command_topic=%s status_topic=%s goal_topic=%s waypoints_file=%s",
            self.command_topic,
            self.status_topic,
            self.goal_topic,
            self.waypoints_file,
        )

    def _load_waypoints(self, path):
        if not os.path.isfile(path):
            raise IOError("waypoints file not found: %s" % path)

        with open(path, "r") as handle:
            data = yaml.safe_load(handle) or {}

        frame_id = data.get("frame_id", self.default_frame_id)
        raw_waypoints = data.get("waypoints", {})
        parsed = {}
        for name, pose in raw_waypoints.items():
            parsed[name] = {
                "frame_id": pose.get("frame_id", frame_id),
                "x": float(pose["x"]),
                "y": float(pose["y"]),
                "yaw": float(pose.get("yaw", 0.0)),
            }
        return parsed

    def _on_command(self, message):
        try:
            payload = json.loads(message.data)
        except ValueError:
            self._publish_status(None, "failed", "Invalid JSON navigation command")
            return

        command_id = payload.get("command_id")
        intent = payload.get("intent")
        parameters = payload.get("parameters", {})

        if not command_id or not intent:
            self._publish_status(command_id, "failed", "Missing command_id or intent")
            return

        if intent in ("cancel_task", "stop_robot"):
            self._cancel_active_goal()
            self._publish_status(command_id, "cancelled", "Navigation cancelled")
            return

        try:
            target = self._resolve_target(intent, parameters)
        except ValueError as exc:
            self._publish_status(command_id, "failed", str(exc))
            return

        worker = threading.Thread(
            target=self._navigate_to_target,
            args=(command_id, target),
        )
        worker.daemon = True

        with self._lock:
            self._cancel_active_goal_locked()
            self._cancel_event = threading.Event()
            self._active_command_id = command_id
            self._worker = worker

        worker.start()

    def _resolve_target(self, intent, parameters):
        if intent == "return_home":
            waypoint_name = self.home_waypoint
            pose = self.waypoints.get(waypoint_name)
            if pose is None:
                raise ValueError("Unknown home waypoint: %s" % waypoint_name)
            return {
                "label": "waypoint %s" % waypoint_name,
                "waypoint": waypoint_name,
                "pose": pose,
            }

        if intent == "go_to_waypoint":
            waypoint_name = parameters.get("waypoint")
            if not waypoint_name:
                raise ValueError("Missing waypoint")
            pose = self.waypoints.get(waypoint_name)
            if pose is None:
                raise ValueError("Unknown waypoint: %s" % waypoint_name)
            return {
                "label": "waypoint %s" % waypoint_name,
                "waypoint": waypoint_name,
                "pose": pose,
            }

        if intent == "go_to_pose":
            try:
                pose = {
                    "frame_id": parameters.get("frame_id", self.default_frame_id),
                    "x": float(parameters["x"]),
                    "y": float(parameters["y"]),
                    "yaw": float(parameters.get("yaw", 0.0)),
                }
            except (KeyError, TypeError, ValueError):
                raise ValueError("Invalid go_to_pose parameters")
            return {
                "label": "explicit pose",
                "waypoint": None,
                "pose": pose,
            }

        raise ValueError("Unsupported navigation intent")

    def _navigate_to_target(self, command_id, target):
        pose = target["pose"]
        target_label = target["label"]
        self._publish_status(command_id, "running", "Navigating to %s" % target_label)

        pose_msg = PoseStamped()
        pose_msg.header.stamp = rospy.Time.now()
        pose_msg.header.frame_id = pose["frame_id"]
        pose_msg.pose.position.x = pose["x"]
        pose_msg.pose.position.y = pose["y"]
        pose_msg.pose.position.z = 0.0
        pose_msg.pose.orientation = yaw_to_quaternion(pose["yaw"])
        self.goal_pub.publish(pose_msg)

        if target["waypoint"] is not None:
            self.current_waypoint_pub.publish(String(data=target["waypoint"]))

        goal = MoveBaseGoal()
        goal.target_pose = pose_msg
        self.move_base_client.send_goal(goal)

        deadline = time.time() + self.action_timeout_sec
        while not rospy.is_shutdown() and time.time() < deadline:
            if self._cancel_event.is_set():
                self.move_base_client.cancel_goal()
                self._publish_status(command_id, "cancelled", "Navigation interrupted")
                return

            state = self.move_base_client.get_state()
            if state == GoalStatus.SUCCEEDED:
                self._publish_status(command_id, "succeeded", "Navigation completed")
                return
            if state in (
                GoalStatus.PREEMPTED,
                GoalStatus.ABORTED,
                GoalStatus.REJECTED,
                GoalStatus.RECALLED,
                GoalStatus.LOST,
            ):
                self._publish_status(command_id, "failed", "Navigation failed with state %s" % state)
                return
            rospy.sleep(0.2)

        self.move_base_client.cancel_goal()
        self._publish_status(command_id, "failed", "Navigation timeout")

    def _cancel_active_goal(self):
        with self._lock:
            self._cancel_active_goal_locked()

    def _cancel_active_goal_locked(self):
        self._cancel_event.set()
        try:
            self.move_base_client.cancel_goal()
        except Exception:
            pass
        self._active_command_id = None

    def _publish_status(self, command_id, state, message):
        payload = {
            "command_id": command_id,
            "state": state,
            "message": message,
            "updated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        }
        self.status_pub.publish(String(data=json.dumps(payload)))


def main():
    rospy.init_node("navigator_adapter")
    NavigatorAdapter()
    rospy.spin()


if __name__ == "__main__":
    main()

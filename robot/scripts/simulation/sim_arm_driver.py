#!/usr/bin/env python
import json
import math
import threading
import time

import rospy
from sensor_msgs.msg import JointState
from std_msgs.msg import String


class SimArmDriver(object):
    def __init__(self):
        self.command_topic = rospy.get_param("~command_topic", "/manipulation_cmd")
        self.joint_states_topic = rospy.get_param("~joint_states_topic", "/joint_states")
        self.publish_rate_hz = float(rospy.get_param("~publish_rate_hz", 20.0))
        self.max_step_rad = float(rospy.get_param("~max_step_rad", 0.03))
        self.gripper_step = float(rospy.get_param("~gripper_step", 0.01))

        self.joint_names = [
            rospy.get_param("~waist_joint_name", "waist_joint"),
            rospy.get_param("~shoulder_joint_name", "shoulder_joint"),
            rospy.get_param("~elbow_joint_name", "elbow_joint"),
            rospy.get_param("~wrist_pitch_joint_name", "wrist_pitch_joint"),
            rospy.get_param("~gripper_joint_name", "gripper_joint"),
        ]
        self.named_poses = {
            "stow": [0.0, -1.1, 1.6, -0.5, 0.0],
            "ready": [0.0, -0.7, 1.2, -0.4, 0.0],
            "pregrasp": [0.0, -0.5, 1.0, -0.6, 0.04],
            "grasp": [0.0, -0.45, 0.9, -0.55, 0.0],
            "carry": [0.0, -0.8, 1.3, -0.5, 0.0],
            "place": [0.2, -0.6, 1.0, -0.55, 0.04],
        }

        self._lock = threading.Lock()
        self._positions = list(self.named_poses["stow"])
        self._targets = list(self._positions)

        self.joint_states_pub = rospy.Publisher(self.joint_states_topic, JointState, queue_size=20)
        self.command_sub = rospy.Subscriber(self.command_topic, String, self._on_command, queue_size=20)

        rospy.loginfo(
            "sim_arm_driver ready: command_topic=%s joint_states_topic=%s",
            self.command_topic,
            self.joint_states_topic,
        )

    def _on_command(self, message):
        try:
            payload = json.loads(message.data)
        except ValueError:
            return

        intent = payload.get("intent")
        parameters = payload.get("parameters", {})
        if not intent:
            return

        with self._lock:
            if intent == "stow_arm":
                self._targets = list(self.named_poses["stow"])
            elif intent == "ready_arm":
                self._targets = list(self.named_poses["ready"])
            elif intent == "open_gripper":
                self._targets[4] = 0.04
            elif intent == "close_gripper":
                self._targets[4] = 0.0
            elif intent == "move_arm_joint":
                joint_values = parameters.get("joint_values", {})
                for index, joint_name in enumerate(self.joint_names):
                    if joint_name in joint_values:
                        self._targets[index] = float(joint_values[joint_name])
            elif intent == "move_arm_pose":
                target = list(self.named_poses["pregrasp"])
                position = parameters.get("position", {})
                target[0] = max(-1.2, min(1.2, float(position.get("y", 0.0)) * 1.5))
                target[1] = max(-1.3, min(-0.2, -0.9 + float(position.get("z", 0.6)) * 0.5))
                target[2] = max(0.5, min(1.8, 0.9 + float(position.get("x", 0.4)) * 0.8))
                self._targets = target
            elif intent == "pick_object":
                self._targets = list(self.named_poses["carry"])
            elif intent == "place_object":
                self._targets = list(self.named_poses["place"])

    def spin(self):
        rate = rospy.Rate(self.publish_rate_hz)
        while not rospy.is_shutdown():
            self._step_state()
            self._publish_joint_states()
            rate.sleep()

    def _step_state(self):
        with self._lock:
            for index in range(len(self._positions)):
                delta = self._targets[index] - self._positions[index]
                step = self.gripper_step if index == 4 else self.max_step_rad
                if abs(delta) <= step:
                    self._positions[index] = self._targets[index]
                else:
                    self._positions[index] += step if delta > 0.0 else -step

    def _publish_joint_states(self):
        with self._lock:
            positions = list(self._positions)

        message = JointState()
        message.header.stamp = rospy.Time.now()
        message.name = list(self.joint_names)
        message.position = positions
        self.joint_states_pub.publish(message)


def main():
    rospy.init_node("sim_arm_driver")
    SimArmDriver().spin()


if __name__ == "__main__":
    main()

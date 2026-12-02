#!/usr/bin/env python2
import json
import threading
import time

import rospy
from dynamixel_msgs.msg import JointState
from std_msgs.msg import Float64, String


class ManipulationAdapter(object):
    def __init__(self):
        self.command_topic = rospy.get_param("~command_topic", "/manipulation_cmd")
        self.status_topic = rospy.get_param("~status_topic", "/manipulation_status")
        self.mock_enabled = rospy.get_param("~mock_enabled", True)
        self.mock_action_delay_sec = float(rospy.get_param("~mock_action_delay_sec", 1.0))
        self.motion_speed_rad_sec = max(float(rospy.get_param("~motion_speed_rad_sec", 0.25)), 0.05)
        self.motion_publish_rate_hz = max(float(rospy.get_param("~motion_publish_rate_hz", 20.0)), 5.0)
        self.gripper_open_position = float(rospy.get_param("~gripper_open_position", 0.0))
        self.gripper_close_position = float(rospy.get_param("~gripper_close_position", 0.72))
        self.joint_topics = {
            "waist": "/waist_controller/command",
            "shoulder": "/shoulder_controller/command",
            "elbow": "/elbow_controller/command",
            "wrist": "/wrist_controller/command",
            "hand": "/hand_controller/command",
        }
        self.state_topics = {
            "waist": "/waist_controller/state",
            "shoulder": "/shoulder_controller/state",
            "elbow": "/elbow_controller/state",
            "wrist": "/wrist_controller/state",
            "hand": "/hand_controller/state",
        }
        # Keep the default stow pose away from the vendor demo's hard joint limits.
        # The old pose pressed shoulder, elbow, and wrist against their endpoints.
        self.named_poses = {
            "stow_arm": [0.0, -1.20, 1.70, 0.45, 0.0],
            "ready_arm": [-1.0, -0.215, 1.508, 0.496, 0.0],
        }
        self.joint_names = ("waist", "shoulder", "elbow", "wrist", "hand")
        self._positions = {}
        self._states = {}
        self._publishers = {
            name: rospy.Publisher(topic, Float64, queue_size=5)
            for name, topic in self.joint_topics.items()
        }

        self._lock = threading.Lock()
        self._cancel_event = threading.Event()
        self._active_command_id = None

        self.status_pub = rospy.Publisher(self.status_topic, String, queue_size=20)
        self.command_sub = rospy.Subscriber(self.command_topic, String, self._on_command, queue_size=20)
        for name, topic in self.state_topics.items():
            rospy.Subscriber(topic, JointState, self._on_joint_state, name)

        rospy.loginfo(
            "manipulation_adapter ready: command_topic=%s status_topic=%s mock_enabled=%s",
            self.command_topic,
            self.status_topic,
            self.mock_enabled,
        )

    def _on_command(self, message):
        try:
            payload = json.loads(message.data)
        except ValueError:
            self._publish_status(None, "failed", "Invalid JSON manipulation command")
            return

        command_id = payload.get("command_id")
        intent = payload.get("intent")
        parameters = payload.get("parameters", {})

        if not command_id or not intent:
            self._publish_status(command_id, "failed", "Missing command_id or intent")
            return

        if intent in ("cancel_task", "stop_arm", "stop_robot"):
            self._cancel_active_command()
            if not self.mock_enabled:
                self._hold_current_position()
            self._publish_status(command_id, "cancelled", "Arm holding current position")
            return

        if intent not in (
            "stow_arm",
            "ready_arm",
            "open_gripper",
            "close_gripper",
            "move_arm_joint",
            "move_arm_pose",
            "pick_object",
            "place_object",
        ):
            self._publish_status(command_id, "failed", "Unsupported manipulation intent")
            return

        worker = threading.Thread(
            target=self._execute_intent,
            args=(command_id, intent, parameters),
        )
        worker.daemon = True

        with self._lock:
            self._cancel_active_command_locked()
            self._cancel_event = threading.Event()
            self._active_command_id = command_id

        worker.start()

    def _execute_intent(self, command_id, intent, parameters):
        self._publish_status(command_id, "running", "Executing %s" % intent)

        if not self.mock_enabled:
            self._execute_real(command_id, intent, parameters)
            return

        deadline = time.time() + max(self.mock_action_delay_sec, 0.1)
        while not rospy.is_shutdown() and time.time() < deadline:
            if self._cancel_event.is_set():
                self._publish_status(command_id, "cancelled", "Manipulation interrupted")
                return
            rospy.sleep(0.05)

        if intent in ("stow_arm", "ready_arm"):
            pose_name = self.named_poses.get(intent, intent)
            self._publish_status(command_id, "succeeded", "Reached named pose %s" % pose_name)
            return

        if intent in ("open_gripper", "close_gripper"):
            self._publish_status(command_id, "succeeded", "Completed %s" % intent)
            return

        if intent == "move_arm_joint":
            joint_count = len(parameters.get("joint_values", {}))
            self._publish_status(command_id, "succeeded", "Accepted joint goal with %s joints" % joint_count)
            return

        if intent == "move_arm_pose":
            frame_id = parameters.get("frame_id", "base_link")
            self._publish_status(command_id, "succeeded", "Accepted pose goal in frame %s" % frame_id)
            return

        if intent == "pick_object":
            target_object = parameters.get("target_object", "vat_the")
            self._publish_status(command_id, "succeeded", "Mock pick completed for %s" % target_object)
            return

        if intent == "place_object":
            self._publish_status(command_id, "succeeded", "Mock place completed")
            return

        self._publish_status(command_id, "failed", "Unhandled manipulation intent")

    def _execute_real(self, command_id, intent, parameters):
        if intent == "open_gripper":
            values = [self._positions.get(name, target) for name, target in zip(self.joint_names, self.named_poses["stow_arm"])]
            values[-1] = self.gripper_open_position
        elif intent == "close_gripper":
            values = [self._positions.get(name, target) for name, target in zip(self.joint_names, self.named_poses["stow_arm"])]
            values[-1] = self.gripper_close_position
        elif intent in ("stow_arm", "ready_arm"):
            values = self.named_poses[intent]
        elif intent == "move_arm_joint":
            values = self._validated_joint_values(
                parameters.get("joint_values", {}),
                preserve_current=bool(parameters.get("preserve_current", False)),
            )
            if values is None:
                self._publish_status(command_id, "failed", "Joint goal is outside the configured safe envelope")
                return
        else:
            self._publish_status(command_id, "failed", "Real arm adapter supports named poses and joint goals only")
            return

        self._move_smoothly(command_id, values)

    def _move_smoothly(self, command_id, target_values):
        """Send small joint targets instead of one abrupt full-range goal."""
        with self._lock:
            start_values = [self._positions.get(name, target) for name, target in zip(self.joint_names, target_values)]

        max_delta = max(abs(target - start) for start, target in zip(start_values, target_values))
        duration = max(max_delta / self.motion_speed_rad_sec, 0.2)
        steps = max(int(duration * self.motion_publish_rate_hz), 1)
        rate = rospy.Rate(self.motion_publish_rate_hz)

        for step in range(1, steps + 1):
            if rospy.is_shutdown() or self._cancel_event.is_set():
                self._publish_status(command_id, "cancelled", "Manipulation interrupted")
                return
            ratio = float(step) / float(steps)
            for name, start, target in zip(self.joint_names, start_values, target_values):
                value = start + ((target - start) * ratio)
                self._publishers[name].publish(Float64(data=value))
            self._publish_status(command_id, "running", "Moving arm smoothly")
            rate.sleep()

        self._publish_status(command_id, "succeeded", "Reached joint goal")

    def _validated_joint_values(self, joint_values, preserve_current=False):
        if preserve_current:
            # Partial gesture goals must not move unspecified joints to stow.
            if len(self._positions) != len(self.joint_names):
                return None
            known = dict(self._positions)
        else:
            known = dict(zip(self.joint_names, self.named_poses["stow_arm"]))
        # Conservative envelope covering only values already used by the vendor demo.
        limits = {
            "waist": (-2.6, 2.6),
            "shoulder": (-1.86, 0.24),
            "elbow": (0.639, 2.44),
            "wrist": (-1.0, 1.0),
            "hand": (
                min(self.gripper_open_position, self.gripper_close_position),
                max(self.gripper_open_position, self.gripper_close_position),
            ),
        }
        for name, value in joint_values.items():
            if name not in limits:
                return None
            value = float(value)
            lower, upper = limits[name]
            if value < lower or value > upper:
                return None
            known[name] = value
        return [known[name] for name in self.joint_names]

    def _hold_current_position(self):
        if len(self._positions) != len(self.joint_names):
            return
        for name in self.joint_names:
            self._publishers[name].publish(Float64(data=self._positions[name]))

    def _on_joint_state(self, message, name):
        self._positions[name] = float(message.current_pos)
        self._states[name] = {
            "position": float(message.current_pos),
            "goal": float(message.goal_pos),
            "load": float(message.load),
            "temperature": int(message.motor_temps[0]) if message.motor_temps else None,
            "moving": bool(message.is_moving),
        }

        if len(self._positions) == len(self.joint_names):
            feedback = "; ".join(
                "%s=%.3f" % (name, self._positions[name]) for name in self.joint_names
            )
            self._publish_status(None, "running", "Arm feedback: %s" % feedback)

    def _cancel_active_command(self):
        with self._lock:
            self._cancel_active_command_locked()

    def _cancel_active_command_locked(self):
        self._cancel_event.set()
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
    rospy.init_node("manipulation_adapter")
    ManipulationAdapter()
    rospy.spin()


if __name__ == "__main__":
    main()

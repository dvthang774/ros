#!/usr/bin/env python
import json
import threading
import time

import rospy
from std_msgs.msg import String


class MissionOrchestrator(object):
    def __init__(self):
        self.command_topic = rospy.get_param("~command_topic", "/mission_cmd")
        self.status_topic = rospy.get_param("~status_topic", "/mission_status")
        self.navigation_command_topic = rospy.get_param("~navigation_command_topic", "/navigation_cmd")
        self.navigation_status_topic = rospy.get_param("~navigation_status_topic", "/navigation_status")
        self.vision_command_topic = rospy.get_param("~vision_command_topic", "/vision_cmd")
        self.vision_status_topic = rospy.get_param("~vision_status_topic", "/vision_status")
        self.vision_target_pose_topic = rospy.get_param("~vision_target_pose_topic", "/vision/target_pose")
        self.manipulation_command_topic = rospy.get_param("~manipulation_command_topic", "/manipulation_cmd")
        self.manipulation_status_topic = rospy.get_param("~manipulation_status_topic", "/manipulation_status")
        self.navigation_timeout_sec = float(rospy.get_param("~navigation_timeout_sec", 120.0))
        self.vision_timeout_sec = float(rospy.get_param("~vision_timeout_sec", 15.0))
        self.manipulation_timeout_sec = float(rospy.get_param("~manipulation_timeout_sec", 30.0))

        self._lock = threading.Lock()
        self._cancel_event = threading.Event()
        self._worker = None
        self._active_command_id = None
        self._navigation_statuses = {}
        self._vision_statuses = {}
        self._manipulation_statuses = {}
        self._vision_target_poses = {}

        self.status_pub = rospy.Publisher(self.status_topic, String, queue_size=20)
        self.navigation_command_pub = rospy.Publisher(self.navigation_command_topic, String, queue_size=20)
        self.vision_command_pub = rospy.Publisher(self.vision_command_topic, String, queue_size=20)
        self.manipulation_command_pub = rospy.Publisher(self.manipulation_command_topic, String, queue_size=20)
        self.command_sub = rospy.Subscriber(self.command_topic, String, self._on_command, queue_size=20)
        self.navigation_status_sub = rospy.Subscriber(
            self.navigation_status_topic,
            String,
            self._on_navigation_status,
            queue_size=20,
        )
        self.vision_status_sub = rospy.Subscriber(
            self.vision_status_topic,
            String,
            self._on_vision_status,
            queue_size=20,
        )
        self.manipulation_status_sub = rospy.Subscriber(
            self.manipulation_status_topic,
            String,
            self._on_manipulation_status,
            queue_size=20,
        )
        self.vision_target_pose_sub = rospy.Subscriber(
            self.vision_target_pose_topic,
            String,
            self._on_vision_target_pose,
            queue_size=20,
        )

        rospy.loginfo(
            "mission_orchestrator ready: command_topic=%s status_topic=%s navigation_command_topic=%s vision_command_topic=%s manipulation_command_topic=%s",
            self.command_topic,
            self.status_topic,
            self.navigation_command_topic,
            self.vision_command_topic,
            self.manipulation_command_topic,
        )

    def _on_command(self, message):
        try:
            payload = json.loads(message.data)
        except ValueError:
            self._publish_status(None, "failed", "Invalid JSON mission command")
            return

        command_id = payload.get("command_id")
        intent = payload.get("intent")
        parameters = payload.get("parameters", {})

        if not command_id or not intent:
            self._publish_status(command_id, "failed", "Missing command_id or intent")
            return

        if intent in ("cancel_task", "stop_robot"):
            self._cancel_active_mission()
            self._publish_status(command_id, "cancelled", "Mission cancelled")
            return

        if intent != "fetch_object":
            self._publish_status(command_id, "failed", "Unsupported mission intent")
            return

        worker = threading.Thread(
            target=self._run_fetch_object,
            args=(command_id, parameters),
        )
        worker.daemon = True

        with self._lock:
            self._cancel_active_mission_locked()
            self._cancel_event = threading.Event()
            self._active_command_id = command_id
            self._worker = worker

        worker.start()

    def _run_fetch_object(self, command_id, parameters):
        target_object = parameters.get("target_object", "coc")
        search_waypoint = parameters.get("search_waypoint", "table_zone")

        self._publish_status(command_id, "running", "Mission accepted")
        self._publish_status(command_id, "running", "navigating_to_search_zone")

        navigation_command_id = "nav-%s" % command_id
        self.navigation_command_pub.publish(
            String(
                data=json.dumps(
                    {
                        "command_id": navigation_command_id,
                        "intent": "go_to_waypoint",
                        "parameters": {
                            "waypoint": search_waypoint,
                        },
                        "priority": "normal",
                        "source": "mission_orchestrator",
                        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                    }
                )
            )
        )

        navigation_result = self._wait_for_status(self._navigation_statuses, navigation_command_id, self.navigation_timeout_sec)
        if navigation_result is None:
            self._publish_status(command_id, "failed", "Navigation timeout while approaching search zone")
            return
        if navigation_result.get("state") != "succeeded":
            self._publish_status(command_id, "failed", "Navigation failed before vision stage")
            return

        if self._cancel_event.is_set():
            self._publish_status(command_id, "cancelled", "Mission interrupted")
            return

        self._publish_status(command_id, "running", "searching_object")
        vision_command_id = "vision-%s" % command_id
        self.vision_command_pub.publish(
            String(
                data=json.dumps(
                    {
                        "command_id": vision_command_id,
                        "target_object": target_object,
                        "target_location_hint": parameters.get("target_location_hint"),
                        "source": "mission_orchestrator",
                        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                    }
                )
            )
        )

        vision_status = self._wait_for_status(self._vision_statuses, vision_command_id, self.vision_timeout_sec)
        if vision_status is None:
            self._publish_status(command_id, "failed", "Vision timeout")
            return
        if vision_status.get("state") != "succeeded":
            self._publish_status(command_id, "failed", "Vision failed to localize target object")
            return

        target_pose = self._wait_for_target_pose(vision_command_id, self.vision_timeout_sec)
        if target_pose is None:
            self._publish_status(command_id, "failed", "Vision succeeded but no target pose was published")
            return

        if self._cancel_event.is_set():
            self._publish_status(command_id, "cancelled", "Mission interrupted")
            return

        self._publish_status(command_id, "running", "grasping_object")
        manipulation_command_id = "manip-%s" % command_id
        self.manipulation_command_pub.publish(
            String(
                data=json.dumps(
                    {
                        "command_id": manipulation_command_id,
                        "intent": "pick_object",
                        "parameters": {
                            "target_object": target_object,
                            "grasp_type": parameters.get("grasp_type", "top_grasp"),
                            "target_pose": target_pose,
                        },
                        "priority": "normal",
                        "source": "mission_orchestrator",
                        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                    }
                )
            )
        )

        manipulation_status = self._wait_for_status(
            self._manipulation_statuses,
            manipulation_command_id,
            self.manipulation_timeout_sec,
        )
        if manipulation_status is None:
            self._publish_status(command_id, "failed", "Manipulation timeout")
            return
        if manipulation_status.get("state") != "succeeded":
            self._publish_status(command_id, "failed", "Manipulation failed to pick target object")
            return

        if self._cancel_event.is_set():
            self._publish_status(command_id, "cancelled", "Mission interrupted")
            return

        self._publish_status(
            command_id,
            "succeeded",
            "object_grasped: %s at x=%.2f y=%.2f z=%.2f"
            % (
                target_object,
                float(target_pose["position"]["x"]),
                float(target_pose["position"]["y"]),
                float(target_pose["position"]["z"]),
            ),
        )

    def _wait_for_status(self, store, command_id, timeout_sec):
        deadline = time.time() + timeout_sec
        while not rospy.is_shutdown() and time.time() < deadline:
            if self._cancel_event.is_set():
                return None
            status = store.get(command_id)
            if status is not None and status.get("state") in ("succeeded", "failed", "cancelled"):
                return status
            rospy.sleep(0.2)
        return None

    def _wait_for_target_pose(self, command_id, timeout_sec):
        deadline = time.time() + timeout_sec
        while not rospy.is_shutdown() and time.time() < deadline:
            if self._cancel_event.is_set():
                return None
            payload = self._vision_target_poses.get(command_id)
            if payload is not None:
                return payload
            rospy.sleep(0.2)
        return None

    def _on_navigation_status(self, message):
        self._store_status_payload(message.data, self._navigation_statuses)

    def _on_vision_status(self, message):
        self._store_status_payload(message.data, self._vision_statuses)

    def _on_manipulation_status(self, message):
        self._store_status_payload(message.data, self._manipulation_statuses)

    def _store_status_payload(self, raw_data, store):
        try:
            payload = json.loads(raw_data)
        except ValueError:
            return

        command_id = payload.get("command_id")
        if command_id:
            store[command_id] = payload

    def _on_vision_target_pose(self, message):
        try:
            payload = json.loads(message.data)
        except ValueError:
            return

        command_id = payload.get("command_id")
        if command_id:
            self._vision_target_poses[command_id] = payload

    def _cancel_active_mission(self):
        with self._lock:
            self._cancel_active_mission_locked()

    def _cancel_active_mission_locked(self):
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
    rospy.init_node("mission_orchestrator")
    MissionOrchestrator()
    rospy.spin()


if __name__ == "__main__":
    main()

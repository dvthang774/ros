#!/usr/bin/env python
"""Safely start and stop optional ROS runtime features from WebUI."""

from __future__ import print_function

import json
import os
import signal
import subprocess
import threading
import time

import rospy
from std_msgs.msg import String


FEATURE_LAUNCHES = {
    "camera": os.path.expanduser("~/robot/launch/camera_with_mount.launch"),
    "depth_scan": os.path.expanduser("~/robot/launch/mapping/depth_scan.launch"),
    "mapping": os.path.expanduser("~/robot/launch/mapping/camera_02_mapping.launch"),
}
FOLLOW_STACK = os.path.expanduser("~/robot/scripts/operations/run_follow_stack.sh")
NAVIGATION_STACK = os.path.expanduser("~/robot/scripts/operations/run_navigation_stack.sh")
FEATURES = ("camera", "depth_scan", "mapping", "follow", "navigation")
FEATURE_NODES = {
    "camera": ("/camera_01/driver", "/camera_02/driver", "/camera/driver"),
    "depth_scan": ("/depthimage_to_laserscan",),
    "mapping": ("/slam_gmapping",),
    "follow": ("/object_localizer", "/target_follower"),
    "navigation": ("/map_server", "/amcl", "/move_base", "/navigator_adapter"),
}


def timestamp():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


class RuntimeManager(object):
    def __init__(self):
        self.command_topic = rospy.get_param("~command_topic", "/robot_runtime_cmd")
        self.status_topic = rospy.get_param("~status_topic", "/robot_runtime_status")
        self.publisher = rospy.Publisher(self.status_topic, String, queue_size=20, latch=True)
        self.subscriber = rospy.Subscriber(self.command_topic, String, self.handle_command, queue_size=20)
        self.processes = {}
        self.lock = threading.RLock()
        rospy.loginfo("runtime_manager ready: %s -> %s", self.command_topic, self.status_topic)

    def publish(self, feature, state, action, command_id, message, pid=None):
        payload = {
            "feature": feature,
            "state": state,
            "action": action,
            "command_id": command_id,
            "message": message,
            "pid": pid,
            "updated_at": timestamp(),
        }
        self.publisher.publish(String(data=json.dumps(payload, sort_keys=True)))

    def node_is_running(self, feature):
        try:
            output = subprocess.check_output(["rosnode", "list"], stderr=subprocess.STDOUT)
        except Exception:
            return False
        if feature in ("follow", "navigation"):
            return all(node in output for node in FEATURE_NODES[feature])
        return any(node in output for node in FEATURE_NODES[feature])

    def feature_nodes_ready(self, feature):
        """Require every process in a multi-process feature to be visible."""
        try:
            output = subprocess.check_output(["rosnode", "list"], stderr=subprocess.STDOUT)
        except Exception:
            return False
        nodes = FEATURE_NODES[feature]
        if feature in ("follow", "navigation"):
            return all(node in output for node in nodes)
        return any(node in output for node in nodes)

    def wait_for_feature(self, feature, timeout=8.0):
        deadline = time.time() + timeout
        while time.time() < deadline and not rospy.is_shutdown():
            if self.feature_nodes_ready(feature):
                return True
            time.sleep(0.25)
        return self.feature_nodes_ready(feature)

    def is_command_feature(self, feature):
        return feature in ("follow", "navigation")

    def command_path(self, feature):
        return FOLLOW_STACK if feature == "follow" else NAVIGATION_STACK

    def process_is_running(self, feature):
        process = self.processes.get(feature)
        if process is None:
            return False
        if process.poll() is None:
            return True
        self.processes.pop(feature, None)
        return False

    def status(self, feature, command_id=None, action="status"):
        with self.lock:
            process_running = self.process_is_running(feature)
            node_running = self.node_is_running(feature)
            state = "running" if process_running or node_running else "stopped"
            owner = "runtime_manager" if process_running else "another startup process"
            message = "%s is %s (%s)" % (feature, state, owner) if state == "running" else "%s is stopped" % feature
            pid = self.processes[feature].pid if process_running else None
        self.publish(feature, state, action, command_id, message, pid)

    def start(self, feature, action, command_id):
        if self.is_command_feature(feature):
            stack_script = self.command_path(feature)
            if not os.path.isfile(stack_script):
                self.publish(feature, "failed", action, command_id, "Runtime stack not found: %s" % stack_script)
                return
            with self.lock:
                if self.node_is_running(feature):
                    self.status(feature, command_id, action)
                    return
                self.publish(feature, "starting", action, command_id, "Starting %s stack" % feature)
                try:
                    subprocess.Popen(
                        ["bash", stack_script, "start"],
                        stdout=open(os.devnull, "w"),
                        stderr=subprocess.STDOUT,
                        env=os.environ.copy(),
                    )
                except Exception as exc:
                    self.publish(feature, "failed", action, command_id, "Unable to start %s stack: %s" % (feature, exc))
                    return
            if self.wait_for_feature(feature):
                self.publish(feature, "running", action, command_id, "Started %s stack" % feature)
            else:
                self.publish(feature, "failed", action, command_id, "%s stack did not expose all expected ROS nodes" % feature)
            return
        launch_path = FEATURE_LAUNCHES[feature]
        if not os.path.isfile(launch_path):
            self.publish(feature, "failed", action, command_id, "Launch file not found: %s" % launch_path)
            return
        with self.lock:
            if self.process_is_running(feature) or self.node_is_running(feature):
                self.status(feature, command_id, action)
                return
            self.publish(feature, "starting", action, command_id, "Starting %s" % feature)
            try:
                process = subprocess.Popen(
                    ["roslaunch", launch_path],
                    preexec_fn=os.setsid,
                    stdout=open(os.devnull, "w"),
                    stderr=subprocess.STDOUT,
                    env=os.environ.copy(),
                )
            except Exception as exc:
                self.publish(feature, "failed", action, command_id, "Unable to start %s: %s" % (feature, exc))
                return
            self.processes[feature] = process
            if self.wait_for_feature(feature):
                self.publish(feature, "running", action, command_id, "Started %s" % feature, process.pid)
            else:
                self.publish(feature, "failed", action, command_id, "%s did not expose its expected ROS node" % feature, process.pid)

    def stop(self, feature, action, command_id):
        if self.is_command_feature(feature):
            stack_script = self.command_path(feature)
            try:
                subprocess.call(["bash", stack_script, "stop"], stdout=open(os.devnull, "w"), stderr=subprocess.STDOUT)
                self.publish(feature, "stopped", action, command_id, "Stopped %s stack" % feature)
            except Exception as exc:
                self.publish(feature, "failed", action, command_id, "Unable to stop %s stack: %s" % (feature, exc))
            return
        with self.lock:
            process = self.processes.get(feature)
            if process is None or process.poll() is not None:
                self.processes.pop(feature, None)
                if self.node_is_running(feature):
                    self.publish(feature, "failed", action, command_id, "Feature is running outside runtime_manager; stop its startup profile first")
                    return
                self.publish(feature, "stopped", action, command_id, "%s is already stopped" % feature)
                return
            try:
                os.killpg(process.pid, signal.SIGTERM)
                process.wait()
            except Exception:
                try:
                    os.killpg(process.pid, signal.SIGKILL)
                except Exception:
                    pass
            self.processes.pop(feature, None)
            self.publish(feature, "stopped", action, command_id, "Stopped %s" % feature)

    def handle_command(self, message):
        try:
            command = json.loads(message.data)
            feature = str(command.get("feature", "")).strip().lower()
            action = str(command.get("action", "status")).strip().lower()
            command_id = command.get("command_id")
            if feature not in FEATURES or action not in ("start", "stop", "restart", "status"):
                self.publish(feature or "unknown", "failed", action, command_id, "Unsupported runtime feature or action")
                return
            if action == "status":
                self.status(feature, command_id, action)
            elif action == "start":
                self.start(feature, action, command_id)
            elif action == "stop":
                self.stop(feature, action, command_id)
            else:
                self.stop(feature, action, command_id)
                self.start(feature, action, command_id)
        except Exception as exc:
            rospy.logerr("runtime command failed: %s", exc)


if __name__ == "__main__":
    rospy.init_node("runtime_manager")
    manager = RuntimeManager()
    rospy.spin()

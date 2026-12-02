from __future__ import annotations

import base64
import json
import math
from threading import Lock
from typing import Any

import roslibpy

from app.schemas import (
    CameraSnapshot,
    CommandIntent,
    CommandState,
    ControlMode,
    GestureRuntimeStatus,
    MapInfo,
    MapSnapshot,
    ParsedCommand,
    RobotStatus,
    RuntimeFeatureStatus,
)
from app.services.control_mode_service import InMemoryControlModeStore
from app.services.contracts import CameraStore, MapStore, StatusStore


class RosBridgePublisher:
    def __init__(
        self,
        host: str,
        port: int,
        motion_topic: str,
        navigation_topic: str,
        mission_topic: str,
        follow_topic: str,
        vision_topic: str,
        manipulation_topic: str,
    ) -> None:
        self._host = host
        self._port = port
        self._motion_topic_name = motion_topic
        self._navigation_topic_name = navigation_topic
        self._mission_topic_name = mission_topic
        self._follow_topic_name = follow_topic
        self._vision_topic_name = vision_topic
        self._manipulation_topic_name = manipulation_topic
        self._client: roslibpy.Ros | None = None
        self._topics: dict[str, roslibpy.Topic] = {}

    def reachable(self) -> bool:
        try:
            client = self._ensure_client()
            return client.is_connected
        except Exception:
            return False

    def publish(self, command: ParsedCommand) -> str:
        client = self._ensure_client()
        if not client.is_connected:
            raise RuntimeError("rosbridge is not connected")

        topic_names = self._resolve_topic_names(command.intent)
        for topic_name in topic_names:
            topic = self._ensure_topic(client, topic_name)
            topic.publish(
                roslibpy.Message(
                    {
                        "data": command.model_dump_json(),
                    }
                )
            )
        return "queued:%s" % ",".join(topic_names)

    def _ensure_client(self) -> roslibpy.Ros:
        if self._client is None:
            self._client = roslibpy.Ros(host=self._host, port=self._port)
            self._client.run(timeout=2)
        return self._client

    def _resolve_topic_names(self, intent: CommandIntent) -> list[str]:
        if intent == CommandIntent.CANCEL_TASK:
            return [
                self._motion_topic_name,
                self._navigation_topic_name,
                self._mission_topic_name,
                self._follow_topic_name,
                self._vision_topic_name,
                self._manipulation_topic_name,
            ]
        if intent == CommandIntent.STOP_ROBOT:
            return [
                self._motion_topic_name,
                self._navigation_topic_name,
                self._mission_topic_name,
                self._follow_topic_name,
                self._vision_topic_name,
                self._manipulation_topic_name,
            ]
        if intent == CommandIntent.STOP_FOLLOW:
            return [self._follow_topic_name, self._vision_topic_name]
        if intent == CommandIntent.STOP_ARM:
            return [self._manipulation_topic_name]
        if intent in (
            CommandIntent.MOVE_LINEAR,
            CommandIntent.ROTATE,
        ):
            return [self._motion_topic_name]
        if intent in (
            CommandIntent.GO_TO_POSE,
            CommandIntent.GO_TO_WAYPOINT,
            CommandIntent.RETURN_HOME,
        ):
            return [self._navigation_topic_name]
        if intent == CommandIntent.FOLLOW_OBJECT:
            return [self._follow_topic_name, self._vision_topic_name]
        if intent in (
            CommandIntent.STOW_ARM,
            CommandIntent.READY_ARM,
            CommandIntent.OPEN_GRIPPER,
            CommandIntent.CLOSE_GRIPPER,
            CommandIntent.MOVE_ARM_JOINT,
            CommandIntent.MOVE_ARM_POSE,
            CommandIntent.PICK_OBJECT,
            CommandIntent.PLACE_OBJECT,
        ):
            return [self._manipulation_topic_name]
        return [self._mission_topic_name]

    def _ensure_topic(self, client: roslibpy.Ros, topic_name: str) -> roslibpy.Topic:
        if topic_name not in self._topics:
            self._topics[topic_name] = roslibpy.Topic(
                client,
                topic_name,
                "std_msgs/String",
            )
        return self._topics[topic_name]


class RosTeleopPublisher:
    def __init__(self, host: str, port: int, teleop_topic: str) -> None:
        self._host = host
        self._port = port
        self._teleop_topic_name = teleop_topic
        self._client: roslibpy.Ros | None = None
        self._topic: roslibpy.Topic | None = None

    def publish_twist(self, linear_x: float, angular_z: float) -> None:
        topic = self._ensure_topic(self._ensure_client())
        topic.publish(
            roslibpy.Message(
                {
                    "linear": {"x": linear_x, "y": 0.0, "z": 0.0},
                    "angular": {"x": 0.0, "y": 0.0, "z": angular_z},
                }
            )
        )

    def stop(self) -> None:
        try:
            self.publish_twist(0.0, 0.0)
        except Exception:
            return

    def _ensure_client(self) -> roslibpy.Ros:
        if self._client is None:
            self._client = roslibpy.Ros(host=self._host, port=self._port)
            self._client.run(timeout=2)
        if not self._client.is_connected:
            raise RuntimeError("rosbridge is not connected")
        return self._client

    def _ensure_topic(self, client: roslibpy.Ros) -> roslibpy.Topic:
        if self._topic is None:
            self._topic = roslibpy.Topic(
                client,
                self._teleop_topic_name,
                "geometry_msgs/Twist",
            )
        return self._topic


class RosRuntimePublisher:
    """Publish whitelisted runtime lifecycle requests to the Ubuntu ROS host."""

    def __init__(self, host: str, port: int, command_topic: str) -> None:
        self._host = host
        self._port = port
        self._topic_name = command_topic
        self._client: roslibpy.Ros | None = None
        self._topic: roslibpy.Topic | None = None

    def publish(self, feature: str, action: str, command_id: str) -> str:
        topic = self._ensure_topic(self._ensure_client())
        topic.publish(
            roslibpy.Message(
                {"data": json.dumps({"command_id": command_id, "feature": feature, "action": action})}
            )
        )
        return "queued:%s" % self._topic_name

    def _ensure_client(self) -> roslibpy.Ros:
        if self._client is None:
            self._client = roslibpy.Ros(host=self._host, port=self._port)
            self._client.run(timeout=2)
        if not self._client.is_connected:
            raise RuntimeError("rosbridge is not connected")
        return self._client

    def _ensure_topic(self, client: roslibpy.Ros) -> roslibpy.Topic:
        if self._topic is None:
            self._topic = roslibpy.Topic(client, self._topic_name, "std_msgs/String")
        return self._topic


class RuntimeStatusStore:
    def __init__(self) -> None:
        self._lock = Lock()
        self._latest: dict[str, RuntimeFeatureStatus] = {}

    def set_latest(self, status: RuntimeFeatureStatus) -> None:
        with self._lock:
            self._latest[status.feature] = status

    def latest(self) -> dict[str, RuntimeFeatureStatus]:
        with self._lock:
            return {name: value.model_copy(deep=True) for name, value in self._latest.items()}


class InMemoryRosRuntimeSubscriber:
    def __init__(self, host: str, port: int, topic_name: str, store: RuntimeStatusStore) -> None:
        self._host = host
        self._port = port
        self._topic_name = topic_name
        self._store = store
        self._client: roslibpy.Ros | None = None
        self._topic: roslibpy.Topic | None = None

    def start(self) -> None:
        if self._client is not None and not self._client.is_connected:
            self.stop()
        client = self._ensure_client()
        if self._topic is None:
            self._topic = roslibpy.Topic(client, self._topic_name, "std_msgs/String")
            self._topic.subscribe(self._handle_message)

    def stop(self) -> None:
        if self._topic is not None:
            self._topic.unsubscribe()
        if self._client is not None and self._client.is_connected:
            self._client.terminate()
        self._client = None
        self._topic = None

    def _ensure_client(self) -> roslibpy.Ros:
        if self._client is None:
            self._client = roslibpy.Ros(host=self._host, port=self._port)
            self._client.run(timeout=2)
        return self._client

    def _handle_message(self, message: dict[str, Any]) -> None:
        try:
            payload = json.loads(message.get("data", ""))
            self._store.set_latest(RuntimeFeatureStatus.model_validate(payload))
        except (TypeError, ValueError, json.JSONDecodeError):
            return


class RosInitialPosePublisher:
    def __init__(self, host: str, port: int, topic_name: str) -> None:
        self._host = host
        self._port = port
        self._topic_name = topic_name
        self._client: roslibpy.Ros | None = None
        self._topic: roslibpy.Topic | None = None

    def publish_initial_pose(self, frame_id: str, x: float, y: float, yaw: float) -> str:
        topic = self._ensure_topic(self._ensure_client())
        half_yaw = yaw * 0.5
        covariance = [0.0] * 36
        covariance[0] = 0.25
        covariance[7] = 0.25
        covariance[35] = 0.06853891945200942
        topic.publish(
            roslibpy.Message(
                {
                    "header": {
                        "frame_id": frame_id,
                    },
                    "pose": {
                        "pose": {
                            "position": {
                                "x": x,
                                "y": y,
                                "z": 0.0,
                            },
                            "orientation": {
                                "x": 0.0,
                                "y": 0.0,
                                "z": math.sin(half_yaw),
                                "w": math.cos(half_yaw),
                            },
                        },
                        "covariance": covariance,
                    },
                }
            )
        )
        return "queued:%s" % self._topic_name

    def _ensure_client(self) -> roslibpy.Ros:
        if self._client is None:
            self._client = roslibpy.Ros(host=self._host, port=self._port)
            self._client.run(timeout=2)
        if not self._client.is_connected:
            raise RuntimeError("rosbridge is not connected")
        return self._client

    def _ensure_topic(self, client: roslibpy.Ros) -> roslibpy.Topic:
        if self._topic is None:
            self._topic = roslibpy.Topic(
                client,
                self._topic_name,
                "geometry_msgs/PoseWithCovarianceStamped",
            )
        return self._topic


class InMemoryRosStatusSubscriber:
    def __init__(
        self,
        host: str,
        port: int,
        status_topics: tuple[str, ...],
        status_store: StatusStore,
        control_mode_store: InMemoryControlModeStore,
    ) -> None:
        self._host = host
        self._port = port
        self._status_topics = status_topics
        self._status_store = status_store
        self._control_mode_store = control_mode_store
        self._client: roslibpy.Ros | None = None
        self._topics: dict[str, roslibpy.Topic] = {}

    def start(self) -> None:
        if self._client is not None and not self._client.is_connected:
            self.stop()
        client = self._ensure_client()
        for topic_name in self._status_topics:
            if topic_name in self._topics:
                continue
            topic = roslibpy.Topic(client, topic_name, "std_msgs/String")
            topic.subscribe(self._handle_message)
            self._topics[topic_name] = topic

    def stop(self) -> None:
        for topic in self._topics.values():
            topic.unsubscribe()
        if self._client is not None and self._client.is_connected:
            self._client.terminate()
        self._client = None
        self._topics = {}

    def _ensure_client(self) -> roslibpy.Ros:
        if self._client is None:
            self._client = roslibpy.Ros(host=self._host, port=self._port)
            self._client.run(timeout=2)
        return self._client

    def _handle_message(self, message: dict[str, Any]) -> None:
        payload = message.get("data", "")
        if not isinstance(payload, str) or not payload.strip():
            return

        try:
            decoded = json.loads(payload)
            status = RobotStatus.model_validate(decoded)
        except (json.JSONDecodeError, ValueError):
            return

        self._status_store.set_latest(status)
        if status.state in (CommandState.SUCCEEDED, CommandState.FAILED, CommandState.CANCELLED):
            self._control_mode_store.release(message="Autonomous runtime is idle")
        elif status.state == CommandState.RUNNING and not self._control_mode_store.is_teleop_active():
            self._control_mode_store.claim(
                ControlMode.AUTONOMOUS,
                "ros-runtime",
                "Autonomous runtime is active",
            )


class GestureStatusStore:
    def __init__(self) -> None:
        self._latest = GestureRuntimeStatus()
        self._lock = Lock()

    def set_latest(self, status: GestureRuntimeStatus) -> None:
        with self._lock:
            self._latest = status

    def latest(self) -> GestureRuntimeStatus:
        with self._lock:
            return self._latest


class InMemoryRosGestureStatusSubscriber:
    def __init__(self, host: str, port: int, topic_name: str, store: GestureStatusStore) -> None:
        self._host = host
        self._port = port
        self._topic_name = topic_name
        self._store = store
        self._client: roslibpy.Ros | None = None
        self._topic: roslibpy.Topic | None = None

    def start(self) -> None:
        if self._client is not None and not self._client.is_connected:
            self.stop()
        client = self._ensure_client()
        if self._topic is None:
            self._topic = roslibpy.Topic(client, self._topic_name, "std_msgs/String")
            self._topic.subscribe(self._handle_message)

    def stop(self) -> None:
        if self._topic is not None:
            self._topic.unsubscribe()
        if self._client is not None and self._client.is_connected:
            self._client.terminate()
        self._client = None
        self._topic = None

    def _ensure_client(self) -> roslibpy.Ros:
        if self._client is None:
            self._client = roslibpy.Ros(host=self._host, port=self._port)
            self._client.run(timeout=2)
        return self._client

    def _handle_message(self, message: dict[str, Any]) -> None:
        payload = message.get("data", "")
        if not isinstance(payload, str) or not payload.strip():
            return
        try:
            decoded = json.loads(payload)
            status = GestureRuntimeStatus.model_validate(
                {
                    **decoded,
                    "available": True,
                    "message": "Gesture status received",
                }
            )
        except (json.JSONDecodeError, ValueError, TypeError):
            return
        self._store.set_latest(status)


class InMemoryRosMapSubscriber:
    def __init__(self, host: str, port: int, map_topic: str, map_store: MapStore) -> None:
        self._host = host
        self._port = port
        self._map_topic_name = map_topic
        self._map_store = map_store
        self._client: roslibpy.Ros | None = None
        self._topic: roslibpy.Topic | None = None

    def start(self) -> None:
        if self._client is not None and not self._client.is_connected:
            self.stop()
        client = self._ensure_client()
        topic = self._ensure_topic(client)
        if topic is not None and not getattr(self, "_subscribed", False):
            topic.subscribe(self._handle_message)
            self._subscribed = True

    def stop(self) -> None:
        if self._topic is not None:
            self._topic.unsubscribe()
        if self._client is not None and self._client.is_connected:
            self._client.terminate()
        self._client = None
        self._topic = None
        self._subscribed = False

    def _ensure_client(self) -> roslibpy.Ros:
        if self._client is None:
            self._client = roslibpy.Ros(host=self._host, port=self._port)
            self._client.run(timeout=2)
        return self._client

    def _ensure_topic(self, client: roslibpy.Ros) -> roslibpy.Topic:
        if self._topic is None:
            self._topic = roslibpy.Topic(
                client,
                self._map_topic_name,
                "nav_msgs/OccupancyGrid",
            )
        return self._topic

    def _handle_message(self, message: dict[str, Any]) -> None:
        info = message.get("info", {})
        origin = info.get("origin", {})
        origin_position = origin.get("position", {})
        header = message.get("header", {})
        raw_data = message.get("data", [])

        if not isinstance(raw_data, list):
            return

        try:
            snapshot = MapSnapshot(
                available=True,
                info=MapInfo(
                    width=int(info.get("width", 0)),
                    height=int(info.get("height", 0)),
                    resolution=float(info.get("resolution", 0.0)),
                    origin_x=float(origin_position.get("x", 0.0)),
                    origin_y=float(origin_position.get("y", 0.0)),
                    frame_id=str(header.get("frame_id", "")),
                ),
                data=[int(value) for value in raw_data],
                message="Live occupancy grid received",
            )
        except (TypeError, ValueError):
            return

        self._map_store.set_latest(snapshot)


class InMemoryRosCameraSubscriber:
    def __init__(
        self,
        host: str,
        port: int,
        camera_slots: tuple[str, ...],
        default_topics: tuple[str, ...],
        camera_store: CameraStore,
    ) -> None:
        self._host = host
        self._port = port
        self._camera_slots = camera_slots
        self._default_topics = default_topics
        self._camera_store = camera_store
        self._client: roslibpy.Ros | None = None
        self._topics: dict[str, roslibpy.Topic] = {}
        self._topic_slots: dict[str, set[str]] = {}
        self._lock = Lock()

    def start(self) -> None:
        if self._client is not None and not self._client.is_connected:
            self.stop()
        self._ensure_client()
        for slot in self._camera_slots:
            topic = self._camera_store.get_slot_topic(slot)
            self.set_slot_topic(slot, topic)

    def stop(self) -> None:
        for topic in self._topics.values():
            topic.unsubscribe()
        if self._client is not None and self._client.is_connected:
            self._client.terminate()
        self._client = None
        self._topics = {}
        self._topic_slots = {}

    def set_slot_topic(self, slot: str, topic_name: str) -> None:
        client = self._ensure_client()
        with self._lock:
            previous_topic = self._camera_store.get_slot_topic(slot)
            if previous_topic == topic_name and topic_name in self._topics:
                return

            self._detach_slot(slot, previous_topic)
            self._camera_store.set_slot_topic(slot, topic_name)
            topic = self._ensure_topic(client, topic_name)
            self._topic_slots.setdefault(topic_name, set()).add(slot)
            self._camera_store.register_topic(topic_name)

    def list_topics(self) -> list[str]:
        return self._camera_store.list_known_topics()

    def _ensure_client(self) -> roslibpy.Ros:
        if self._client is None:
            self._client = roslibpy.Ros(host=self._host, port=self._port)
            self._client.run(timeout=2)
        return self._client

    def _ensure_topic(self, client: roslibpy.Ros, topic_name: str) -> roslibpy.Topic:
        if topic_name not in self._topics:
            topic = roslibpy.Topic(
                client,
                topic_name,
                "sensor_msgs/CompressedImage",
            )
            topic.subscribe(lambda message, name=topic_name: self._handle_message(name, message))
            self._topics[topic_name] = topic
        return self._topics[topic_name]

    def _handle_message(self, topic_name: str, message: dict[str, Any]) -> None:
        raw_data = message.get("data", "")
        image_base64 = ""

        if isinstance(raw_data, str):
            image_base64 = raw_data.strip()
        elif isinstance(raw_data, list):
            try:
                image_base64 = base64.b64encode(bytes(int(value) for value in raw_data)).decode("ascii")
            except (TypeError, ValueError):
                image_base64 = ""

        if not image_base64:
            return

        header = message.get("header", {})
        slots = list(self._topic_slots.get(topic_name, set()))
        for slot in slots:
            snapshot = CameraSnapshot(
                available=True,
                topic=topic_name,
                frame_id=str(header.get("frame_id", "")),
                format=str(message.get("format", "")),
                image_base64=image_base64,
                message="Live compressed camera frame received",
            )
            self._camera_store.set_latest(slot, snapshot)

    def refresh_available_topics(self) -> None:
        for topic in self._default_topics:
            self._camera_store.register_topic(topic)

        try:
            client = self._ensure_client()
            service = roslibpy.Service(client, "/rosapi/topics", "rosapi/Topics")
            response = service.call(roslibpy.ServiceRequest({}))
            for topic in response.get("topics", []):
                if isinstance(topic, str) and topic.endswith("/compressed"):
                    self._camera_store.register_topic(topic)
        except Exception:
            return

    def _detach_slot(self, slot: str, topic_name: str) -> None:
        slots = self._topic_slots.get(topic_name)
        if not slots:
            return
        slots.discard(slot)
        if slots:
            return
        self._topic_slots.pop(topic_name, None)
        topic = self._topics.pop(topic_name, None)
        if topic is not None:
            topic.unsubscribe()

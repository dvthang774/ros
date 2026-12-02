from typing import Protocol

from app.schemas import CameraSnapshot, MapSnapshot, ParsedCommand, RobotStatus


class ParserService(Protocol):
    def parse(self, text: str, source: str) -> tuple[ParsedCommand, str]:
        """Return a parsed command and parser source label."""


class RobotPublisher(Protocol):
    def publish(self, command: ParsedCommand) -> str:
        """Publish a command to the robot runtime."""

    def reachable(self) -> bool:
        """Return whether the ROS bridge is considered reachable."""


class TeleopPublisher(Protocol):
    def publish_twist(self, linear_x: float, angular_z: float) -> None:
        """Publish a direct teleop Twist command."""

    def stop(self) -> None:
        """Publish a zero Twist command."""


class HealthProbe(Protocol):
    def reachable(self) -> bool:
        """Return whether the service is reachable."""


class StatusStore(Protocol):
    def set_latest(self, status: RobotStatus) -> None:
        """Persist the latest robot status."""

    def get_latest(self) -> RobotStatus:
        """Return the latest robot status."""


class StatusSubscriber(Protocol):
    def start(self) -> None:
        """Start listening for robot status messages."""

    def stop(self) -> None:
        """Stop listening for robot status messages."""


class MapStore(Protocol):
    def set_latest(self, snapshot: MapSnapshot) -> None:
        """Persist the latest map snapshot."""

    def get_latest(self) -> MapSnapshot:
        """Return the latest map snapshot."""


class CameraStore(Protocol):
    def set_latest(self, slot: str, snapshot: CameraSnapshot) -> None:
        """Persist the latest camera snapshot for a slot."""

    def get_latest(self, slot: str) -> CameraSnapshot:
        """Return the latest camera snapshot for a slot."""

    def set_slot_topic(self, slot: str, topic: str) -> None:
        """Persist the selected topic for a slot."""

    def get_slot_topic(self, slot: str) -> str:
        """Return the selected topic for a slot."""

    def list_slot_topics(self) -> dict[str, str]:
        """Return selected topics for every slot."""

    def list_known_topics(self) -> list[str]:
        """Return known camera topics."""

    def register_topic(self, topic: str) -> None:
        """Persist a known camera topic."""

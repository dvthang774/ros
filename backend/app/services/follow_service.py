import json
from pathlib import Path
from threading import Lock

from fastapi import status

from app.schemas import (
    CommandIntent,
    CommandPriority,
    CommandState,
    ControlMode,
    FollowActionResponse,
    FollowStartRequest,
    FollowStateSnapshot,
    ParsedCommand,
    RobotStatus,
    utc_now,
)
from app.services.control_mode_service import InMemoryControlModeStore
from app.services.ros_client import RosBridgePublisher
from app.services.status_service import InMemoryStatusStore


class FollowServiceError(Exception):
    def __init__(self, message: str, http_status: int = status.HTTP_409_CONFLICT) -> None:
        super().__init__(message)
        self.message = message
        self.http_status = http_status


class FollowStateStore:
    def __init__(self, state_path: Path) -> None:
        self._state_path = state_path
        self._lock = Lock()
        self._latest = self._load()

    def get_latest(self) -> FollowStateSnapshot:
        with self._lock:
            return self._latest.model_copy(deep=True)

    def update(self, snapshot: FollowStateSnapshot) -> FollowStateSnapshot:
        with self._lock:
            updated = snapshot.model_copy(deep=True)
            updated.updated_at = utc_now()
            self._persist(updated)
            self._latest = updated
            return updated.model_copy(deep=True)

    def _load(self) -> FollowStateSnapshot:
        if not self._state_path.exists():
            return FollowStateSnapshot()
        try:
            payload = json.loads(self._state_path.read_text(encoding="utf-8"))
            return FollowStateSnapshot.model_validate(payload)
        except Exception:
            return FollowStateSnapshot(message="Follow state could not be restored")

    def _persist(self, snapshot: FollowStateSnapshot) -> None:
        self._state_path.parent.mkdir(parents=True, exist_ok=True)
        self._state_path.write_text(
            json.dumps(snapshot.model_dump(mode="json"), ensure_ascii=True, indent=2),
            encoding="utf-8",
        )


class FollowService:
    def __init__(
        self,
        command_publisher: RosBridgePublisher,
        status_store: InMemoryStatusStore,
        control_mode_store: InMemoryControlModeStore,
        state_store: FollowStateStore,
    ) -> None:
        self._command_publisher = command_publisher
        self._status_store = status_store
        self._control_mode_store = control_mode_store
        self._state_store = state_store

    def latest(self) -> FollowStateSnapshot:
        return self._state_store.get_latest()

    def start(self, payload: FollowStartRequest) -> FollowActionResponse:
        self._ensure_teleop_is_idle()
        current = self._state_store.get_latest()
        latest_status = self._status_store.get_latest()
        if (
            current.active
            and latest_status.command_id == current.command_id
            and latest_status.state
            in (CommandState.SUCCEEDED, CommandState.FAILED, CommandState.CANCELLED)
        ):
            # The follower can terminate after target loss without an HTTP
            # request. Reconcile the persisted API state before accepting a
            # new follow command.
            current = self._state_store.update(
                FollowStateSnapshot(
                    active=False,
                    message=latest_status.message,
                )
            )
        if current.active:
            raise FollowServiceError("follow is already active; stop it before starting a new target")

        command = ParsedCommand(
            intent=CommandIntent.FOLLOW_OBJECT,
            parameters={
                "target_object": payload.target_object,
                "target_color": payload.target_color,
                "desired_distance_m": payload.desired_distance_m,
                "max_linear_speed": payload.max_linear_speed,
                "max_angular_speed": payload.max_angular_speed,
                "lost_timeout_sec": payload.lost_timeout_sec,
                "min_safe_distance_m": payload.min_safe_distance_m,
                "stream_target_pose": True,
            },
            priority=CommandPriority.NORMAL,
            source=payload.source,
        )
        publish_result = self._command_publisher.publish(command)
        state = self._state_store.update(
            FollowStateSnapshot(
                active=True,
                command_id=command.command_id,
                target_object=payload.target_object,
                target_color=payload.target_color,
                desired_distance_m=payload.desired_distance_m,
                max_linear_speed=payload.max_linear_speed,
                max_angular_speed=payload.max_angular_speed,
                lost_timeout_sec=payload.lost_timeout_sec,
                min_safe_distance_m=payload.min_safe_distance_m,
                message="Follow command queued",
            )
        )
        status_snapshot = RobotStatus(
            command_id=command.command_id,
            state=CommandState.QUEUED,
            message="Follow command queued for %s" % payload.target_object,
        )
        self._status_store.set_latest(status_snapshot)
        self._control_mode_store.claim(ControlMode.AUTONOMOUS, payload.source, "Object follow command queued")
        return FollowActionResponse(
            action="start_follow",
            command=command,
            publish_result=publish_result,
            status=status_snapshot,
            state=state,
        )

    def stop(self, source: str = "web-ui-follow") -> FollowActionResponse:
        command = ParsedCommand(
            intent=CommandIntent.STOP_FOLLOW,
            parameters={},
            priority=CommandPriority.HIGH,
            source=source,
        )
        publish_result = self._command_publisher.publish(command)
        state = self._state_store.update(FollowStateSnapshot(active=False, message="Follow stop queued"))
        status_snapshot = RobotStatus(
            command_id=command.command_id,
            state=CommandState.CANCELLED,
            message="Follow stop queued",
        )
        self._status_store.set_latest(status_snapshot)
        self._control_mode_store.release(message="Follow stopped from Web UI")
        return FollowActionResponse(
            action="stop_follow",
            command=command,
            publish_result=publish_result,
            status=status_snapshot,
            state=state,
        )

    def _ensure_teleop_is_idle(self) -> None:
        if self._control_mode_store.is_teleop_active():
            raise FollowServiceError("teleop is active; release teleop before starting follow")

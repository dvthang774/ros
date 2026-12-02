import json
import math
from pathlib import Path
from threading import Lock

from app.schemas import (
    CommandIntent,
    CommandPriority,
    CommandState,
    ControlMode,
    NavigationActionResponse,
    NavigationPose,
    NavigationPoseRequest,
    NavigationStateSnapshot,
    ParsedCommand,
    RobotStatus,
    utc_now,
)
from app.services.control_mode_service import InMemoryControlModeStore
from app.services.ros_client import RosBridgePublisher, RosInitialPosePublisher
from app.services.status_service import InMemoryStatusStore


class NavigationServiceError(Exception):
    def __init__(self, message: str, http_status: int = 409) -> None:
        super().__init__(message)
        self.message = message
        self.http_status = http_status


class NavigationStateStore:
    def __init__(self, state_path: Path) -> None:
        self._state_path = state_path
        self._lock = Lock()
        self._latest = self._load()

    def get_latest(self) -> NavigationStateSnapshot:
        with self._lock:
            return self._latest.model_copy(deep=True)

    def update(
        self,
        *,
        initial_pose: NavigationPose | None = None,
        home_pose: NavigationPose | None = None,
        last_goal_pose: NavigationPose | None = None,
        message: str,
    ) -> NavigationStateSnapshot:
        with self._lock:
            updated = self._latest.model_copy(deep=True)
            if initial_pose is not None:
                updated.initial_pose = initial_pose
            if home_pose is not None:
                updated.home_pose = home_pose
            if last_goal_pose is not None:
                updated.last_goal_pose = last_goal_pose
            updated.updated_at = utc_now()
            updated.message = message
            self._persist(updated)
            self._latest = updated
            return updated.model_copy(deep=True)

    def _load(self) -> NavigationStateSnapshot:
        if not self._state_path.exists():
            return NavigationStateSnapshot()
        try:
            payload = json.loads(self._state_path.read_text(encoding="utf-8"))
            return NavigationStateSnapshot.model_validate(payload)
        except Exception:
            return NavigationStateSnapshot(message="Navigation state could not be restored")

    def _persist(self, snapshot: NavigationStateSnapshot) -> None:
        self._state_path.parent.mkdir(parents=True, exist_ok=True)
        self._state_path.write_text(
            json.dumps(snapshot.model_dump(mode="json"), ensure_ascii=True, indent=2),
            encoding="utf-8",
        )


class NavigationService:
    def __init__(
        self,
        command_publisher: RosBridgePublisher,
        initial_pose_publisher: RosInitialPosePublisher,
        status_store: InMemoryStatusStore,
        control_mode_store: InMemoryControlModeStore,
        state_store: NavigationStateStore,
    ) -> None:
        self._command_publisher = command_publisher
        self._initial_pose_publisher = initial_pose_publisher
        self._status_store = status_store
        self._control_mode_store = control_mode_store
        self._state_store = state_store

    def latest(self) -> NavigationStateSnapshot:
        return self._state_store.get_latest()

    def set_initial_pose(self, payload: NavigationPoseRequest) -> NavigationActionResponse:
        self._ensure_teleop_is_idle()
        pose = self._to_pose(payload)
        publish_result = self._initial_pose_publisher.publish_initial_pose(
            frame_id=pose.frame_id,
            x=pose.x,
            y=pose.y,
            yaw=pose.yaw,
        )
        state = self._state_store.update(
            initial_pose=pose,
            home_pose=pose if payload.set_home else None,
            message="Initial pose updated from Web UI",
        )
        status = RobotStatus(
            command_id=None,
            state=CommandState.SUCCEEDED,
            message="Initial pose published",
        )
        self._status_store.set_latest(status)
        self._control_mode_store.release(source="web-ui-map", message="Initial pose set")
        return NavigationActionResponse(
            action="set_initial_pose",
            pose=pose,
            publish_result=publish_result,
            status=status,
            state=state,
        )

    def go_to_pose(self, payload: NavigationPoseRequest) -> NavigationActionResponse:
        self._ensure_teleop_is_idle()
        pose = self._to_pose(payload)
        command = ParsedCommand(
            intent=CommandIntent.GO_TO_POSE,
            parameters={
                "frame_id": pose.frame_id,
                "x": pose.x,
                "y": pose.y,
                "yaw": pose.yaw,
            },
            priority=CommandPriority.NORMAL,
            source="web-ui-map",
        )
        publish_result = self._command_publisher.publish(command)
        state = self._state_store.update(
            home_pose=pose if payload.set_home else None,
            last_goal_pose=pose,
            message="Goal pose queued from Web UI",
        )
        status = RobotStatus(
            command_id=command.command_id,
            state=CommandState.QUEUED,
            message="Goal pose queued",
        )
        self._status_store.set_latest(status)
        self._control_mode_store.claim(ControlMode.AUTONOMOUS, "web-ui-map", "Map navigation command queued")
        return NavigationActionResponse(
            action="go_to_pose",
            pose=pose,
            publish_result=publish_result,
            status=status,
            state=state,
        )

    def return_home(self) -> NavigationActionResponse:
        self._ensure_teleop_is_idle()
        state = self._state_store.get_latest()
        if state.home_pose is not None:
            request = NavigationPoseRequest(
                x=state.home_pose.x,
                y=state.home_pose.y,
                yaw=state.home_pose.yaw,
                frame_id=state.home_pose.frame_id,
                set_home=True,
            )
            response = self.go_to_pose(request)
            return NavigationActionResponse(
                action="return_home",
                pose=response.pose,
                publish_result=response.publish_result,
                status=response.status,
                state=response.state,
            )

        command = ParsedCommand(
            intent=CommandIntent.RETURN_HOME,
            parameters={},
            priority=CommandPriority.NORMAL,
            source="web-ui-map",
        )
        publish_result = self._command_publisher.publish(command)
        status = RobotStatus(
            command_id=command.command_id,
            state=CommandState.QUEUED,
            message="Return-home command queued",
        )
        self._status_store.set_latest(status)
        self._control_mode_store.claim(ControlMode.AUTONOMOUS, "web-ui-map", "Return-home command queued")
        fallback_state = self._state_store.update(
            message="Return-home command queued via navigator home waypoint",
        )
        return NavigationActionResponse(
            action="return_home",
            pose=fallback_state.home_pose,
            publish_result=publish_result,
            status=status,
            state=fallback_state,
        )

    def _ensure_teleop_is_idle(self) -> None:
        if self._control_mode_store.is_teleop_active():
            raise NavigationServiceError("teleop is active; release teleop before map navigation")

    def _to_pose(self, payload: NavigationPoseRequest) -> NavigationPose:
        yaw = math.atan2(math.sin(payload.yaw), math.cos(payload.yaw))
        return NavigationPose(
            x=float(payload.x),
            y=float(payload.y),
            yaw=float(yaw),
            frame_id=payload.frame_id,
        )

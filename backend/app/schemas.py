from datetime import datetime, timezone
from enum import Enum
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field, field_validator


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class CommandPriority(str, Enum):
    HIGH = "high"
    NORMAL = "normal"


class CommandIntent(str, Enum):
    STOP_ROBOT = "stop_robot"
    STOP_FOLLOW = "stop_follow"
    MOVE_LINEAR = "move_linear"
    ROTATE = "rotate"
    GO_TO_POSE = "go_to_pose"
    GO_TO_WAYPOINT = "go_to_waypoint"
    FOLLOW_OBJECT = "follow_object"
    FETCH_OBJECT = "fetch_object"
    CANCEL_TASK = "cancel_task"
    RETURN_HOME = "return_home"
    STOW_ARM = "stow_arm"
    READY_ARM = "ready_arm"
    OPEN_GRIPPER = "open_gripper"
    CLOSE_GRIPPER = "close_gripper"
    MOVE_ARM_JOINT = "move_arm_joint"
    MOVE_ARM_POSE = "move_arm_pose"
    PICK_OBJECT = "pick_object"
    PLACE_OBJECT = "place_object"
    STOP_ARM = "stop_arm"


class CommandState(str, Enum):
    QUEUED = "queued"
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    CANCELLED = "cancelled"


class ControlMode(str, Enum):
    IDLE = "idle"
    AUTONOMOUS = "autonomous"
    TELEOP_KEYBOARD = "teleop_keyboard"
    TELEOP_GESTURE = "teleop_gesture"


class GestureLabel(str, Enum):
    AUTONOMOUS = "autonomous"
    BACKWARD = "backward"
    FORWARD = "forward"
    GRASP = "grasp"
    GASP = "gasp"  # Backward-compatible alias for models with the typo.
    LEFT = "left"
    RELEASE = "release"
    RIGHT = "right"
    STOP = "stop"

    # Legacy MediaPipe labels kept so the existing WebUI can be migrated safely.
    FIST = "fist"
    THUMBS_UP = "thumbs_up"
    VICTORY = "victory"
    OPEN_PALM = "open_palm"


class CommandRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=500)
    source: str = Field(default="web-ui", min_length=1, max_length=50)

    @field_validator("text")
    @classmethod
    def normalize_text(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("text must not be empty")
        return normalized


class ArmJointGoalRequest(BaseModel):
    joint_values: dict[str, float]
    source: str = Field(default="web-ui-arm", min_length=1, max_length=50)

    @field_validator("joint_values")
    @classmethod
    def validate_joint_values(cls, value: dict[str, float]) -> dict[str, float]:
        limits = {
            "waist": (-2.6, 2.6),
            "shoulder": (-1.86, 0.24),
            "elbow": (0.639, 2.44),
            "wrist": (-1.0, 1.0),
            "hand": (0.0, 0.72),
        }
        unknown = set(value) - set(limits)
        if unknown:
            raise ValueError("unknown arm joints: %s" % ", ".join(sorted(unknown)))
        for name, raw_value in value.items():
            numeric_value = float(raw_value)
            lower, upper = limits[name]
            if not lower <= numeric_value <= upper:
                raise ValueError(
                    "%s must be between %.3f and %.3f" % (name, lower, upper)
                )
        return {name: float(raw_value) for name, raw_value in value.items()}


class GestureCommandRequest(BaseModel):
    gesture: GestureLabel
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    source: str = Field(default="web-ui-gesture", min_length=1, max_length=50)


class GestureRuntimeStatus(BaseModel):
    available: bool = False
    label: str = "none"
    confidence: float = 0.0
    state: str = "idle"
    dry_run: bool = True
    cmd_vel_topic: str = "/cmd_vel_mux/input/teleop"
    target_linear_x: float = 0.0
    target_angular_z: float = 0.0
    updated_at: float = 0.0
    message: str = "Gesture status is not available yet"


class ParsedCommand(BaseModel):
    command_id: str = Field(default_factory=lambda: f"cmd-{uuid4().hex[:12]}")
    intent: CommandIntent
    parameters: dict[str, Any] = Field(default_factory=dict)
    priority: CommandPriority = CommandPriority.NORMAL
    source: str = "web-ui"
    timestamp: datetime = Field(default_factory=utc_now)


class RobotStatus(BaseModel):
    command_id: str | None = None
    state: CommandState
    message: str
    updated_at: datetime = Field(default_factory=utc_now)


class HealthStatus(BaseModel):
    status: str
    ollama: str
    rosbridge: str


class ControlModeSnapshot(BaseModel):
    mode: ControlMode = ControlMode.IDLE
    source: str = "system"
    active: bool = False
    message: str = "No active controller"
    updated_at: datetime = Field(default_factory=utc_now)


class CommandResponse(BaseModel):
    accepted: bool
    command: ParsedCommand
    publish_result: str
    parse_source: str
    status: RobotStatus


class MapInfo(BaseModel):
    width: int = 0
    height: int = 0
    resolution: float = 0.0
    origin_x: float = 0.0
    origin_y: float = 0.0
    frame_id: str = ""


class MapSnapshot(BaseModel):
    available: bool = False
    info: MapInfo = Field(default_factory=MapInfo)
    data: list[int] = Field(default_factory=list)
    updated_at: datetime = Field(default_factory=utc_now)
    message: str = "Map not available yet"


class MapSaveRequest(BaseModel):
    name: str | None = Field(default=None, max_length=120)

    @field_validator("name")
    @classmethod
    def normalize_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        normalized = value.strip()
        return normalized or None


class MapSaveResponse(BaseModel):
    saved: bool = True
    name: str
    image_path: str
    metadata_path: str
    width: int
    height: int
    resolution: float
    saved_at: datetime = Field(default_factory=utc_now)
    message: str = "Map saved"


class NavigationPose(BaseModel):
    x: float
    y: float
    yaw: float = 0.0
    frame_id: str = "map"


class NavigationPoseRequest(BaseModel):
    x: float
    y: float
    yaw: float = 0.0
    frame_id: str = Field(default="map", min_length=1, max_length=80)
    set_home: bool = False

    @field_validator("frame_id")
    @classmethod
    def normalize_frame_id(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("frame_id must not be empty")
        return normalized


class NavigationStateSnapshot(BaseModel):
    initial_pose: NavigationPose | None = None
    home_pose: NavigationPose | None = None
    last_goal_pose: NavigationPose | None = None
    updated_at: datetime = Field(default_factory=utc_now)
    message: str = "Navigation state not initialized"


class NavigationActionResponse(BaseModel):
    accepted: bool = True
    action: str
    pose: NavigationPose | None = None
    publish_result: str
    status: RobotStatus
    state: NavigationStateSnapshot


class CameraSnapshot(BaseModel):
    available: bool = False
    topic: str = ""
    frame_id: str = ""
    format: str = ""
    image_base64: str = ""
    updated_at: datetime = Field(default_factory=utc_now)
    message: str = "Camera image not available yet"


class CameraSelectionRequest(BaseModel):
    topic: str = Field(..., min_length=1, max_length=300)

    @field_validator("topic")
    @classmethod
    def normalize_topic(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("topic must not be empty")
        if not normalized.startswith("/"):
            raise ValueError("topic must start with '/'")
        return normalized


class CameraSelectionResponse(BaseModel):
    slot: str
    topic: str
    message: str = "Camera topic updated"


class CameraTopicsResponse(BaseModel):
    slots: dict[str, str]
    topics: list[str]


class RuntimeFeatureRequest(BaseModel):
    action: str = Field(default="status", min_length=1, max_length=20)

    @field_validator("action")
    @classmethod
    def validate_action(cls, value: str) -> str:
        normalized = value.strip().lower()
        if normalized not in {"start", "stop", "restart", "status"}:
            raise ValueError("action must be start, stop, restart, or status")
        return normalized


class RuntimeFeatureStatus(BaseModel):
    feature: str
    state: str = "unknown"
    action: str = "status"
    command_id: str | None = None
    message: str = "Runtime status is not available yet"
    pid: int | None = None
    updated_at: datetime = Field(default_factory=utc_now)


class FollowStartRequest(BaseModel):
    target_object: str = Field(default="ball", min_length=1, max_length=120)
    target_color: str | None = Field(default=None, max_length=80)
    desired_distance_m: float = Field(default=0.8, ge=0.2, le=3.0)
    max_linear_speed: float = Field(default=0.15, ge=0.0, le=0.4)
    max_angular_speed: float = Field(default=0.8, ge=0.0, le=2.0)
    lost_timeout_sec: float = Field(default=2.0, ge=0.2, le=10.0)
    min_safe_distance_m: float = Field(default=0.35, ge=0.1, le=2.0)
    source: str = Field(default="web-ui-follow", min_length=1, max_length=50)

    @field_validator("target_object")
    @classmethod
    def normalize_target_object(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("target_object must not be empty")
        return normalized

    @field_validator("target_color")
    @classmethod
    def normalize_target_color(cls, value: str | None) -> str | None:
        if value is None:
            return None
        normalized = value.strip()
        return normalized or None


class FollowStateSnapshot(BaseModel):
    active: bool = False
    command_id: str | None = None
    target_object: str | None = None
    target_color: str | None = None
    desired_distance_m: float = 0.8
    max_linear_speed: float = 0.15
    max_angular_speed: float = 0.8
    lost_timeout_sec: float = 2.0
    min_safe_distance_m: float = 0.35
    updated_at: datetime = Field(default_factory=utc_now)
    message: str = "Follow state is idle"


class FollowActionResponse(BaseModel):
    accepted: bool = True
    action: str
    command: ParsedCommand
    publish_result: str
    status: RobotStatus
    state: FollowStateSnapshot

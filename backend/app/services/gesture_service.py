from app.schemas import (
    CommandIntent,
    CommandPriority,
    CommandResponse,
    CommandState,
    ControlMode,
    GestureCommandRequest,
    GestureLabel,
    ParsedCommand,
    RobotStatus,
)
from app.services.contracts import RobotPublisher, StatusStore
from app.services.command_service import CommandServiceError
from app.services.control_mode_service import InMemoryControlModeStore


class GestureCommandService:
    def __init__(
        self,
        publisher: RobotPublisher,
        status_store: StatusStore,
        control_mode_store: InMemoryControlModeStore,
    ) -> None:
        self._publisher = publisher
        self._status_store = status_store
        self._control_mode_store = control_mode_store

    def submit(self, payload: GestureCommandRequest) -> CommandResponse:
        command = self._command_from_gesture(payload)
        arm_intents = {
            CommandIntent.STOW_ARM,
            CommandIntent.READY_ARM,
            CommandIntent.OPEN_GRIPPER,
            CommandIntent.CLOSE_GRIPPER,
            CommandIntent.MOVE_ARM_JOINT,
            CommandIntent.STOP_ARM,
        }
        if (
            self._control_mode_store.is_teleop_active()
            and command.intent not in arm_intents
            and command.intent != CommandIntent.STOP_ROBOT
        ):
            raise CommandServiceError(
                "teleop is active; gesture command mode is locked",
                409,
            )
        try:
            publish_result = self._publisher.publish(command)
        except RuntimeError as exc:
            raise CommandServiceError(str(exc), 503) from exc

        status_snapshot = RobotStatus(
            command_id=command.command_id,
            state=CommandState.QUEUED,
            message=f"Gesture command {command.intent.value} queued",
        )
        self._status_store.set_latest(status_snapshot)

        if command.intent == CommandIntent.STOP_ROBOT:
            self._control_mode_store.release(source=payload.source, message="Gesture stop command received")
        elif command.intent not in arm_intents:
            self._control_mode_store.claim(
                ControlMode.AUTONOMOUS,
                payload.source,
                "Gesture command queued",
            )

        return CommandResponse(
            accepted=True,
            command=command,
            publish_result=publish_result,
            parse_source="gesture-map",
            status=status_snapshot,
        )

    @staticmethod
    def _command_from_gesture(payload: GestureCommandRequest) -> ParsedCommand:
        if payload.gesture in (GestureLabel.STOP, GestureLabel.FIST):
            return ParsedCommand(
                intent=CommandIntent.STOP_ROBOT,
                parameters={},
                priority=CommandPriority.HIGH,
                source=payload.source,
            )
        if payload.gesture in (GestureLabel.AUTONOMOUS, GestureLabel.THUMBS_UP):
            return ParsedCommand(
                intent=CommandIntent.RETURN_HOME,
                parameters={},
                priority=CommandPriority.NORMAL,
                source=payload.source,
            )
        if payload.gesture in (GestureLabel.GRASP, GestureLabel.GASP):
            return ParsedCommand(
                # A grasp gesture uses the calibrated hand-zero position while
                # preserving the current pose of the other four joints.
                intent=CommandIntent.MOVE_ARM_JOINT,
                parameters={
                    "joint_values": {"hand": 0.0},
                    "preserve_current": True,
                },
                priority=CommandPriority.NORMAL,
                source=payload.source,
            )
        if payload.gesture == GestureLabel.RELEASE:
            return ParsedCommand(
                intent=CommandIntent.OPEN_GRIPPER,
                parameters={},
                priority=CommandPriority.NORMAL,
                source=payload.source,
            )
        if payload.gesture in (
            GestureLabel.FORWARD,
            GestureLabel.BACKWARD,
            GestureLabel.LEFT,
            GestureLabel.RIGHT,
        ):
            raise CommandServiceError(
                "continuous gesture labels must be sent through /ws/teleop",
                422,
            )
        if payload.gesture == GestureLabel.VICTORY:
            return ParsedCommand(
                intent=CommandIntent.GO_TO_WAYPOINT,
                parameters={"waypoint": "table_zone"},
                priority=CommandPriority.NORMAL,
                source=payload.source,
            )
        return ParsedCommand(
            intent=CommandIntent.FETCH_OBJECT,
            parameters={
                "target_object": "coc",
                "search_waypoint": "table_zone",
                "dropoff_waypoint": "home",
            },
            priority=CommandPriority.NORMAL,
            source=payload.source,
        )

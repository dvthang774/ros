from fastapi import status

from app.schemas import (
    CommandRequest,
    CommandResponse,
    CommandIntent,
    CommandState,
    ControlMode,
    ParsedCommand,
    RobotStatus,
)
from app.services.control_mode_service import InMemoryControlModeStore
from app.services.contracts import ParserService, RobotPublisher, StatusStore


class CommandServiceError(Exception):
    def __init__(self, message: str, http_status: int) -> None:
        super().__init__(message)
        self.message = message
        self.http_status = http_status


class CommandService:
    def __init__(
        self,
        parser: ParserService,
        publisher: RobotPublisher,
        status_store: StatusStore,
        control_mode_store: InMemoryControlModeStore,
    ) -> None:
        self._parser = parser
        self._publisher = publisher
        self._status_store = status_store
        self._control_mode_store = control_mode_store

    def submit(self, payload: CommandRequest) -> CommandResponse:
        try:
            command, parse_source = self._parser.parse(payload.text, payload.source)
        except ValueError as exc:
            raise CommandServiceError(str(exc), status.HTTP_422_UNPROCESSABLE_ENTITY) from exc
        except RuntimeError as exc:
            raise CommandServiceError(str(exc), status.HTTP_503_SERVICE_UNAVAILABLE) from exc

        if self._control_mode_store.is_teleop_active() and command.intent not in (
            CommandIntent.STOP_ROBOT,
            CommandIntent.CANCEL_TASK,
            CommandIntent.STOP_ARM,
        ):
            raise CommandServiceError(
                "teleop is active; stop teleop before sending autonomous commands",
                status.HTTP_409_CONFLICT,
            )

        try:
            publish_result = self._publisher.publish(command)
        except RuntimeError as exc:
            raise CommandServiceError(str(exc), status.HTTP_503_SERVICE_UNAVAILABLE) from exc

        status_snapshot = RobotStatus(
            command_id=command.command_id,
            state=CommandState.QUEUED,
            message=f"Command {command.intent.value} queued",
        )
        self._status_store.set_latest(status_snapshot)

        if command.intent in (CommandIntent.STOP_ROBOT, CommandIntent.CANCEL_TASK, CommandIntent.STOP_ARM):
            self._control_mode_store.release(message="Controller stopped by command")
        else:
            self._control_mode_store.claim(
                ControlMode.AUTONOMOUS,
                payload.source,
                "Autonomous command queued",
            )

        return CommandResponse(
            accepted=True,
            command=command,
            publish_result=publish_result,
            parse_source=parse_source,
            status=status_snapshot,
        )

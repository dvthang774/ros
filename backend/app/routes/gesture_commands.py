from fastapi import APIRouter, Depends, HTTPException, status

from app.dependencies import get_gesture_command_service
from app.schemas import CommandResponse, GestureCommandRequest
from app.services.command_service import CommandServiceError
from app.services.gesture_service import GestureCommandService

router = APIRouter(prefix="/api/gesture-commands", tags=["gesture-commands"])


@router.post("", response_model=CommandResponse)
def submit_gesture_command(
    payload: GestureCommandRequest,
    service: GestureCommandService = Depends(get_gesture_command_service),
) -> CommandResponse:
    try:
        return service.submit(payload)
    except CommandServiceError as exc:
        raise HTTPException(status_code=exc.http_status, detail=exc.message) from exc
    except Exception as exc:  # pragma: no cover - defensive boundary
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="unexpected backend error",
        ) from exc

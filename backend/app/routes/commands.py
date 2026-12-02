from fastapi import APIRouter, Depends, HTTPException, status

from app.dependencies import get_command_service
from app.schemas import CommandRequest, CommandResponse
from app.services.command_service import CommandService, CommandServiceError

router = APIRouter(prefix="/api/commands", tags=["commands"])


@router.post("", response_model=CommandResponse)
def submit_command(
    payload: CommandRequest,
    service: CommandService = Depends(get_command_service),
) -> CommandResponse:
    try:
        return service.submit(payload)
    except CommandServiceError as exc:
        raise HTTPException(
            status_code=exc.http_status,
            detail=exc.message,
        ) from exc
    except Exception as exc:  # pragma: no cover - defensive boundary
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="unexpected backend error",
        ) from exc

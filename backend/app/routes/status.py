from fastapi import APIRouter, Depends

from app.dependencies import get_status_service
from app.schemas import RobotStatus
from app.services.status_service import StatusService

router = APIRouter(prefix="/api/status", tags=["status"])


@router.get("/latest", response_model=RobotStatus)
def latest_status(service: StatusService = Depends(get_status_service)) -> RobotStatus:
    return service.latest()

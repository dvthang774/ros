from fastapi import APIRouter, Depends

from app.dependencies import get_health_service
from app.schemas import HealthStatus
from app.services.health_service import HealthService

router = APIRouter(tags=["health"])


@router.get("/api/health", response_model=HealthStatus)
def health(service: HealthService = Depends(get_health_service)) -> HealthStatus:
    return service.get_status()

from fastapi import APIRouter, Depends, HTTPException, status

from app.dependencies import get_navigation_service
from app.schemas import NavigationActionResponse, NavigationPoseRequest, NavigationStateSnapshot
from app.services.navigation_service import NavigationService, NavigationServiceError

router = APIRouter(prefix="/api/navigation", tags=["navigation"])


@router.get("/state", response_model=NavigationStateSnapshot)
def navigation_state(service: NavigationService = Depends(get_navigation_service)) -> NavigationStateSnapshot:
    return service.latest()


@router.post("/initial-pose", response_model=NavigationActionResponse)
def set_initial_pose(
    payload: NavigationPoseRequest,
    service: NavigationService = Depends(get_navigation_service),
) -> NavigationActionResponse:
    try:
        return service.set_initial_pose(payload)
    except NavigationServiceError as exc:
        raise HTTPException(status_code=exc.http_status, detail=exc.message) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc


@router.post("/go-to-pose", response_model=NavigationActionResponse)
def go_to_pose(
    payload: NavigationPoseRequest,
    service: NavigationService = Depends(get_navigation_service),
) -> NavigationActionResponse:
    try:
        return service.go_to_pose(payload)
    except NavigationServiceError as exc:
        raise HTTPException(status_code=exc.http_status, detail=exc.message) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc


@router.post("/return-home", response_model=NavigationActionResponse)
def return_home(service: NavigationService = Depends(get_navigation_service)) -> NavigationActionResponse:
    try:
        return service.return_home()
    except NavigationServiceError as exc:
        raise HTTPException(status_code=exc.http_status, detail=exc.message) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc

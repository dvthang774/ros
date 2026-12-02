from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.dependencies import get_follow_service
from app.schemas import FollowActionResponse, FollowStartRequest, FollowStateSnapshot
from app.services.follow_service import FollowService, FollowServiceError

router = APIRouter(prefix="/api/follow", tags=["follow"])


@router.get("/state", response_model=FollowStateSnapshot)
def follow_state(service: FollowService = Depends(get_follow_service)) -> FollowStateSnapshot:
    return service.latest()


@router.post("/start", response_model=FollowActionResponse)
def start_follow(
    payload: FollowStartRequest,
    service: FollowService = Depends(get_follow_service),
) -> FollowActionResponse:
    try:
        return service.start(payload)
    except FollowServiceError as exc:
        raise HTTPException(status_code=exc.http_status, detail=exc.message) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc


@router.post("/stop", response_model=FollowActionResponse)
def stop_follow(
    source: str = Query(default="web-ui-follow", min_length=1, max_length=50),
    service: FollowService = Depends(get_follow_service),
) -> FollowActionResponse:
    try:
        return service.stop(source=source)
    except FollowServiceError as exc:
        raise HTTPException(status_code=exc.http_status, detail=exc.message) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc

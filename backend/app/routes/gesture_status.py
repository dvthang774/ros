from fastapi import APIRouter, Depends

from app.dependencies import get_gesture_status_store
from app.schemas import GestureRuntimeStatus
from app.services.ros_client import GestureStatusStore

router = APIRouter(prefix="/api/gesture", tags=["gesture-status"])


@router.get("/status", response_model=GestureRuntimeStatus)
def latest_gesture_status(
    store: GestureStatusStore = Depends(get_gesture_status_store),
) -> GestureRuntimeStatus:
    return store.latest()

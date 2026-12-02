import asyncio

from fastapi import APIRouter, Depends, HTTPException, WebSocket, WebSocketDisconnect, status

from app.dependencies import get_map_service, get_ros_map_subscriber
from app.schemas import MapSaveRequest, MapSaveResponse, MapSnapshot
from app.services.ros_client import InMemoryRosMapSubscriber
from app.services.status_service import MapService

router = APIRouter(prefix="/api/map", tags=["map"])


@router.get("/latest", response_model=MapSnapshot)
def latest_map(
    service: MapService = Depends(get_map_service),
    subscriber: InMemoryRosMapSubscriber = Depends(get_ros_map_subscriber),
) -> MapSnapshot:
    try:
        subscriber.start()
    except Exception:
        pass
    return service.latest()


@router.post("/save", response_model=MapSaveResponse)
def save_map(
    payload: MapSaveRequest | None = None,
    service: MapService = Depends(get_map_service),
) -> MapSaveResponse:
    try:
        return service.save(name=payload.name if payload else None)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="unexpected backend error while saving map",
        ) from exc


@router.websocket("/ws/map")
async def map_stream(websocket: WebSocket) -> None:
    await websocket.accept()
    service = get_map_service()
    subscriber = get_ros_map_subscriber()
    last_revision = ""

    try:
        while True:
            try:
                subscriber.start()
            except Exception:
                pass
            snapshot = service.latest()
            revision = "%s:%s:%s:%s" % (
                snapshot.updated_at.isoformat(),
                snapshot.info.width,
                snapshot.info.height,
                len(snapshot.data),
            )
            if revision != last_revision:
                await websocket.send_json(snapshot.model_dump(mode="json"))
                last_revision = revision
            await asyncio.sleep(0.25)
    except WebSocketDisconnect:
        return

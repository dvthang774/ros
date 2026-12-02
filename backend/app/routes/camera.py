import asyncio
import base64
from urllib.parse import quote, urljoin

import httpx
from fastapi import APIRouter, Depends, HTTPException, Query, WebSocket, WebSocketDisconnect, status
from fastapi.responses import Response, StreamingResponse
from starlette.background import BackgroundTask

from app.config import get_settings
from app.dependencies import get_camera_service, get_ros_camera_subscriber
from app.schemas import CameraSelectionRequest, CameraSelectionResponse, CameraSnapshot, CameraTopicsResponse
from app.services.ros_client import InMemoryRosCameraSubscriber
from app.services.status_service import CameraService

router = APIRouter(prefix="/api/camera", tags=["camera"])
settings = get_settings()


@router.get("/latest", response_model=CameraSnapshot)
def latest_camera(
    slot: str = Query(default="camera_1"),
    include_image: bool = Query(default=True),
    service: CameraService = Depends(get_camera_service),
) -> CameraSnapshot:
    try:
        snapshot = service.latest(slot)
        if include_image:
            return snapshot
        return snapshot.model_copy(update={"image_base64": ""})
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except Exception:
        snapshot = service.latest(slot)
        if include_image:
            return snapshot
        return snapshot.model_copy(update={"image_base64": ""})


@router.get("/topics", response_model=CameraTopicsResponse)
def camera_topics(
    service: CameraService = Depends(get_camera_service),
    subscriber: InMemoryRosCameraSubscriber = Depends(get_ros_camera_subscriber),
) -> CameraTopicsResponse:
    return CameraTopicsResponse(
        slots=service.list_slot_topics(),
        topics=subscriber.list_topics(),
    )


@router.post("/slots/{slot}", response_model=CameraSelectionResponse)
def update_camera_slot(
    slot: str,
    payload: CameraSelectionRequest,
    subscriber: InMemoryRosCameraSubscriber = Depends(get_ros_camera_subscriber),
) -> CameraSelectionResponse:
    try:
        subscriber.set_slot_topic(slot, payload.topic)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc

    return CameraSelectionResponse(
        slot=slot,
        topic=payload.topic,
        message=f"Camera slot {slot} now reads {payload.topic}",
    )


def _local_mjpeg_response(
    slot: str = Query(default="camera_1"),
    max_fps: float = Query(default=8.0, ge=1.0, le=30.0),
    service: CameraService | None = None,
    subscriber: InMemoryRosCameraSubscriber | None = None,
) -> StreamingResponse:
    if service is None:
        service = get_camera_service()
    if subscriber is None:
        subscriber = get_ros_camera_subscriber()
    boundary = "frame"
    min_interval = 1.0 / max_fps

    async def frame_generator():
        last_revision = ""
        last_sent_at = 0.0
        while True:
            try:
                subscriber.start()
            except Exception:
                await asyncio.sleep(0.2)
                continue

            snapshot = service.latest(slot)
            if not snapshot.available or not snapshot.image_base64:
                await asyncio.sleep(0.05)
                continue

            revision = "%s:%s" % (snapshot.updated_at.isoformat(), len(snapshot.image_base64))
            now = asyncio.get_running_loop().time()
            if revision == last_revision or (now - last_sent_at) < min_interval:
                await asyncio.sleep(0.01)
                continue

            try:
                frame_bytes = base64.b64decode(snapshot.image_base64)
            except Exception:
                await asyncio.sleep(0.05)
                continue

            mime_type = "image/png" if snapshot.format.lower().find("png") >= 0 else "image/jpeg"
            headers = (
                f"--{boundary}\r\n"
                f"Content-Type: {mime_type}\r\n"
                f"Content-Length: {len(frame_bytes)}\r\n\r\n"
            ).encode("ascii")
            yield headers + frame_bytes + b"\r\n"
            last_revision = revision
            last_sent_at = now

    return StreamingResponse(
        frame_generator(),
        media_type=f"multipart/x-mixed-replace; boundary={boundary}",
        headers={"Cache-Control": "no-store, no-cache, must-revalidate, max-age=0"},
    )


def _configured_mjpeg_url(slot: str) -> str:
    if slot == "camera_1":
        return settings.camera_1_mjpeg_url
    if slot == "camera_2":
        return settings.camera_2_mjpeg_url
    return ""


def _configured_hls_url(slot: str) -> str:
    if slot == "camera_1":
        return settings.camera_1_hls_url
    if slot == "camera_2":
        return settings.camera_2_hls_url
    return ""


async def _close_proxy_stream(response: httpx.Response, client: httpx.AsyncClient) -> None:
    await response.aclose()
    await client.aclose()


async def _proxy_mjpeg_response(source_url: str) -> StreamingResponse:
    timeout = httpx.Timeout(
        connect=settings.camera_proxy_connect_timeout_seconds,
        read=None,
        write=settings.camera_proxy_connect_timeout_seconds,
        pool=settings.camera_proxy_connect_timeout_seconds,
    )
    client = httpx.AsyncClient(timeout=timeout)
    request = client.build_request("GET", source_url, headers={"Accept": "multipart/x-mixed-replace"})
    response = await client.send(request, stream=True)
    response.raise_for_status()
    content_type = response.headers.get("content-type", "multipart/x-mixed-replace")

    async def stream_bytes():
        async for chunk in response.aiter_bytes():
            if chunk:
                yield chunk

    return StreamingResponse(
        stream_bytes(),
        media_type=content_type,
        headers={"Cache-Control": "no-store, no-cache, must-revalidate, max-age=0"},
        background=BackgroundTask(_close_proxy_stream, response, client),
    )


def _resolve_hls_asset_url(slot: str, asset_path: str | None = None) -> str:
    base_url = _configured_hls_url(slot)
    if not base_url:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"HLS preview is not configured for {slot}")
    if not asset_path or asset_path == "index.m3u8":
        return base_url
    return urljoin(base_url, asset_path)


def _rewrite_hls_playlist(slot: str, playlist_text: str, source_url: str) -> str:
    rewritten_lines: list[str] = []
    base_url = source_url.rsplit("/", 1)[0] + "/"

    for raw_line in playlist_text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            rewritten_lines.append(raw_line)
            continue

        if line.startswith("http://") or line.startswith("https://"):
            absolute = line
        else:
            absolute = urljoin(base_url, line)

        if absolute.endswith(".m3u8"):
            relative = absolute.removeprefix(base_url)
            rewritten_lines.append(f"/api/camera/hls/{quote(slot, safe='')}/{quote(relative, safe='/')}")
        else:
            relative = absolute.removeprefix(base_url)
            rewritten_lines.append(f"/api/camera/hls/{quote(slot, safe='')}/{quote(relative, safe='/')}")
    return "\n".join(rewritten_lines) + "\n"


@router.get("/mjpeg")
async def mjpeg_camera_stream(
    slot: str = Query(default="camera_1"),
    max_fps: float = Query(default=8.0, ge=1.0, le=30.0),
    service: CameraService = Depends(get_camera_service),
    subscriber: InMemoryRosCameraSubscriber = Depends(get_ros_camera_subscriber),
) -> StreamingResponse:
    return _local_mjpeg_response(slot=slot, max_fps=max_fps, service=service, subscriber=subscriber)


@router.get("/stream")
async def camera_stream(
    slot: str = Query(default="camera_1"),
    max_fps: float = Query(default=8.0, ge=1.0, le=30.0),
    service: CameraService = Depends(get_camera_service),
    subscriber: InMemoryRosCameraSubscriber = Depends(get_ros_camera_subscriber),
) -> StreamingResponse:
    source_url = _configured_mjpeg_url(slot)
    if source_url:
        try:
            return await _proxy_mjpeg_response(source_url)
        except httpx.HTTPError:
            pass
    return _local_mjpeg_response(slot=slot, max_fps=max_fps, service=service, subscriber=subscriber)


@router.get("/hls/{slot}/index.m3u8")
async def camera_hls_playlist(slot: str) -> Response:
    source_url = _resolve_hls_asset_url(slot, "index.m3u8")
    timeout = httpx.Timeout(settings.camera_hls_proxy_timeout_seconds)
    async with httpx.AsyncClient(timeout=timeout) as client:
        try:
            response = await client.get(source_url)
            response.raise_for_status()
        except httpx.HTTPStatusError as exc:
            raise HTTPException(
                status_code=exc.response.status_code,
                detail=f"HLS upstream returned {exc.response.status_code} for {slot}",
            ) from exc
        except httpx.HTTPError as exc:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"Unable to reach HLS upstream for {slot}",
            ) from exc
        rewritten = _rewrite_hls_playlist(slot, response.text, source_url)
    return Response(
        content=rewritten,
        media_type="application/vnd.apple.mpegurl",
        headers={"Cache-Control": "no-store, no-cache, must-revalidate, max-age=0"},
    )


@router.get("/hls/{slot}/{asset_path:path}")
async def camera_hls_asset(slot: str, asset_path: str) -> StreamingResponse:
    source_url = _resolve_hls_asset_url(slot, asset_path)
    timeout = httpx.Timeout(
        connect=settings.camera_hls_proxy_timeout_seconds,
        read=None,
        write=settings.camera_hls_proxy_timeout_seconds,
        pool=settings.camera_hls_proxy_timeout_seconds,
    )
    client = httpx.AsyncClient(timeout=timeout)
    request = client.build_request("GET", source_url)
    try:
        response = await client.send(request, stream=True)
        response.raise_for_status()
    except httpx.HTTPStatusError as exc:
        await client.aclose()
        raise HTTPException(
            status_code=exc.response.status_code,
            detail=f"HLS upstream returned {exc.response.status_code} for {slot}/{asset_path}",
        ) from exc
    except httpx.HTTPError as exc:
        await client.aclose()
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Unable to reach HLS upstream for {slot}/{asset_path}",
        ) from exc
    content_type = response.headers.get("content-type", "application/octet-stream")

    async def stream_bytes():
        async for chunk in response.aiter_bytes():
            if chunk:
                yield chunk

    return StreamingResponse(
        stream_bytes(),
        media_type=content_type,
        headers={"Cache-Control": "no-store, no-cache, must-revalidate, max-age=0"},
        background=BackgroundTask(_close_proxy_stream, response, client),
    )


@router.get("/frame")
def camera_frame(
    slot: str = Query(default="camera_1"),
    service: CameraService = Depends(get_camera_service),
) -> Response:
    snapshot = service.latest(slot)
    if not snapshot.available or not snapshot.image_base64:
        return Response(status_code=status.HTTP_204_NO_CONTENT)

    try:
        frame_bytes = base64.b64decode(snapshot.image_base64)
    except Exception:
        return Response(status_code=status.HTTP_204_NO_CONTENT)

    media_type = "image/png" if snapshot.format.lower().find("png") >= 0 else "image/jpeg"
    return Response(
        content=frame_bytes,
        media_type=media_type,
        headers={"Cache-Control": "no-store, no-cache, must-revalidate, max-age=0"},
    )


@router.websocket("/ws/camera")
async def camera_stream(websocket: WebSocket) -> None:
    await websocket.accept()
    service = get_camera_service()
    subscriber = get_ros_camera_subscriber()
    slot = websocket.query_params.get("slot", "camera_1")
    raw_max_fps = websocket.query_params.get("max_fps", "")
    try:
        max_fps = max(1.0, float(raw_max_fps)) if raw_max_fps else 8.0
    except ValueError:
        max_fps = 8.0
    min_interval = 1.0 / max_fps
    last_revision = ""
    last_sent_at = 0.0

    try:
        while True:
            try:
                subscriber.start()
            except Exception:
                pass
            snapshot = service.latest(slot)
            revision = "%s:%s" % (snapshot.updated_at.isoformat(), len(snapshot.image_base64))
            now = asyncio.get_running_loop().time()
            if revision != last_revision and (now - last_sent_at) >= min_interval:
                await websocket.send_json(snapshot.model_dump(mode="json"))
                last_revision = revision
                last_sent_at = now
            await asyncio.sleep(0.03)
    except ValueError:
        await websocket.close(code=1008)
    except WebSocketDisconnect:
        return

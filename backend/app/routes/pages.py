from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

from app.config import get_settings

settings = get_settings()
templates = Jinja2Templates(directory=str(settings.templates_dir))

router = APIRouter(tags=["pages"])


@router.get("/", response_class=HTMLResponse)
def index(request: Request) -> HTMLResponse:
    static_version = str(int(settings.static_dir.joinpath("app.js").stat().st_mtime))
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={
            "app_name": settings.app_name,
            "camera_preview_transport": settings.camera_preview_transport,
            "camera_1_mjpeg_url": settings.camera_1_mjpeg_url,
            "camera_2_mjpeg_url": settings.camera_2_mjpeg_url,
            "camera_1_webrtc_embed_url": settings.camera_1_webrtc_embed_url,
            "camera_2_webrtc_embed_url": settings.camera_2_webrtc_embed_url,
            "camera_1_external_player_url": settings.camera_1_external_player_url,
            "camera_2_external_player_url": settings.camera_2_external_player_url,
            "camera_preview_max_fps": settings.camera_preview_max_fps,
            "camera_preview_poll_seconds": settings.camera_preview_poll_seconds,
            "static_version": static_version,
        },
    )

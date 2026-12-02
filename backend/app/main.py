from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.config import get_settings
from app.dependencies import (
    get_ros_camera_subscriber,
    get_ros_gesture_status_subscriber,
    get_ros_map_subscriber,
    get_ros_runtime_subscriber,
    get_ros_status_subscriber,
)
from app.routes.camera import router as camera_router
from app.routes.commands import router as commands_router
from app.routes.arm import router as arm_router
from app.routes.control_mode import router as control_mode_router
from app.routes.follow import router as follow_router
from app.routes.gesture_commands import router as gesture_commands_router
from app.routes.gesture_model import router as gesture_model_router
from app.routes.gesture_status import router as gesture_status_router
from app.routes.health import router as health_router
from app.routes.map import router as map_router
from app.routes.navigation import router as navigation_router
from app.routes.pages import router as pages_router
from app.routes.status import router as status_router
from app.routes.teleop import router as teleop_router
from app.routes.runtime import router as runtime_router

try:
    from app.routes.stool_classifier import router as stool_classifier_router
except Exception:
    stool_classifier_router = None

settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    debug=settings.debug,
)
app.mount("/static", StaticFiles(directory=str(settings.static_dir)), name="static")

app.include_router(pages_router)
app.include_router(health_router)
app.include_router(commands_router)
app.include_router(arm_router)
app.include_router(control_mode_router)
app.include_router(follow_router)
app.include_router(gesture_commands_router)
app.include_router(gesture_model_router)
app.include_router(gesture_status_router)
app.include_router(status_router)
app.include_router(map_router)
app.include_router(navigation_router)
app.include_router(camera_router)
if stool_classifier_router is not None:
    app.include_router(stool_classifier_router)
app.include_router(teleop_router)
app.include_router(runtime_router)


@app.on_event("startup")
def startup() -> None:
    try:
        get_ros_status_subscriber().start()
    except Exception:
        # Status subscription is non-fatal. Publish path still determines command success.
        pass
    try:
        get_ros_map_subscriber().start()
    except Exception:
        # Map subscription is also non-fatal so the rest of the UI can still operate.
        pass
    try:
        get_ros_camera_subscriber().start()
    except Exception:
        # Camera subscription is non-fatal; command and map flows should still work.
        pass
    try:
        get_ros_gesture_status_subscriber().start()
    except Exception:
        # Gesture status overlay is non-fatal.
        pass
    try:
        get_ros_runtime_subscriber().start()
    except Exception:
        pass


@app.on_event("shutdown")
def shutdown() -> None:
    try:
        get_ros_status_subscriber().stop()
    except Exception:
        pass
    try:
        get_ros_map_subscriber().stop()
    except Exception:
        pass
    try:
        get_ros_camera_subscriber().stop()
    except Exception:
        pass
    try:
        get_ros_gesture_status_subscriber().stop()
    except Exception:
        pass
    try:
        get_ros_runtime_subscriber().stop()
    except Exception:
        pass

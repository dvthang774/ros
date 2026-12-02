from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, status

from app.dependencies import get_ros_runtime_subscriber, get_runtime_publisher, get_runtime_status_store
from app.schemas import RuntimeFeatureRequest, RuntimeFeatureStatus, utc_now
from app.services.ros_client import InMemoryRosRuntimeSubscriber, RosRuntimePublisher, RuntimeStatusStore

router = APIRouter(prefix="/api/runtime", tags=["runtime"])
FEATURES = ("camera", "depth_scan", "mapping", "follow", "navigation")


def _empty_status(feature: str) -> RuntimeFeatureStatus:
    return RuntimeFeatureStatus(feature=feature)


@router.get("/status", response_model=dict[str, RuntimeFeatureStatus])
def runtime_status(
    subscriber: InMemoryRosRuntimeSubscriber = Depends(get_ros_runtime_subscriber),
    store: RuntimeStatusStore = Depends(get_runtime_status_store),
) -> dict[str, RuntimeFeatureStatus]:
    try:
        subscriber.start()
    except Exception:
        pass
    latest = store.latest()
    return {feature: latest.get(feature, _empty_status(feature)) for feature in FEATURES}


@router.post("/features/{feature}")
def runtime_action(
    feature: str,
    payload: RuntimeFeatureRequest,
    publisher: RosRuntimePublisher = Depends(get_runtime_publisher),
    subscriber: InMemoryRosRuntimeSubscriber = Depends(get_ros_runtime_subscriber),
) -> dict:
    feature = feature.strip().lower()
    if feature not in FEATURES:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Unsupported runtime feature")
    if payload.action == "status":
        try:
            subscriber.start()
        except Exception:
            pass
        current = get_runtime_status_store().latest().get(feature, _empty_status(feature))
        return {"accepted": True, "feature": feature, "action": "status", "status": current.model_dump()}

    command_id = "cmd-runtime-%s" % uuid4().hex[:12]
    queued = RuntimeFeatureStatus(
        feature=feature,
        state="queued",
        action=payload.action,
        command_id=command_id,
        message="Runtime %s request queued" % payload.action,
        updated_at=utc_now(),
    )
    try:
        subscriber.start()
        publish_result = publisher.publish(feature, payload.action, command_id)
    except RuntimeError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc
    return {
        "accepted": True,
        "feature": feature,
        "action": payload.action,
        "command_id": command_id,
        "publish_result": publish_result,
        "status": queued.model_dump(),
    }

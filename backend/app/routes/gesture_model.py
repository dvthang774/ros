import json

from fastapi import APIRouter, HTTPException, status

from app.config import get_settings

router = APIRouter(prefix="/api/gesture-model", tags=["gesture-model"])


@router.get("")
def get_gesture_model_manifest() -> dict:
    settings = get_settings()
    model_dir = settings.static_dir / "models" / "gesture"
    manifest_path = model_dir / "model_meta.json"
    labels_path = model_dir / "labels.json"
    model_path = model_dir / "best.onnx"

    if not manifest_path.exists() or not labels_path.exists() or not model_path.exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="gesture model artifact is not installed",
        )

    try:
        manifest = json.loads(manifest_path.read_text())
        labels = json.loads(labels_path.read_text())
    except json.JSONDecodeError as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="gesture model metadata is invalid",
        ) from exc

    manifest["model_url"] = "/static/models/gesture/best.onnx"
    manifest["labels_url"] = "/static/models/gesture/labels.json"
    manifest["metadata_url"] = "/static/models/gesture/model_meta.json"
    manifest["labels"] = labels
    return manifest

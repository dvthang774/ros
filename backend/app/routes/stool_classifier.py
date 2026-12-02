from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status

from app.dependencies import get_stool_classifier_service

router = APIRouter(prefix="/api/stool-classifier", tags=["stool-classifier"])


@router.post("/predict")
async def predict_stool_class(
    image: UploadFile = File(...),
    service=Depends(get_stool_classifier_service),
) -> dict:
    if image.content_type and not image.content_type.startswith("image/"):
        raise HTTPException(status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, detail="Upload must be an image")

    try:
        image_bytes = await image.read()
        return service.predict(image_bytes)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Prediction failed: {exc}") from exc

from fastapi import APIRouter, Depends

from app.dependencies import get_control_mode_store
from app.schemas import ControlModeSnapshot
from app.services.control_mode_service import InMemoryControlModeStore

router = APIRouter(prefix="/api/control-mode", tags=["control-mode"])


@router.get("", response_model=ControlModeSnapshot)
def get_control_mode(
    store: InMemoryControlModeStore = Depends(get_control_mode_store),
) -> ControlModeSnapshot:
    return store.get()

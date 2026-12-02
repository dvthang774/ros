from fastapi import APIRouter, Depends, HTTPException, status

from app.dependencies import get_control_mode_store, get_ros_publisher
from app.schemas import ArmJointGoalRequest, CommandIntent, ParsedCommand
from app.services.control_mode_service import InMemoryControlModeStore
from app.services.ros_client import RosBridgePublisher

router = APIRouter(prefix="/api/arm", tags=["arm"])


@router.post("/joint-goal")
def send_joint_goal(
    payload: ArmJointGoalRequest,
    publisher: RosBridgePublisher = Depends(get_ros_publisher),
    control_mode_store: InMemoryControlModeStore = Depends(get_control_mode_store),
) -> dict:
    if control_mode_store.is_teleop_active():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="teleop movement is active; release movement control before moving the arm",
        )
    command = ParsedCommand(
        intent=CommandIntent.MOVE_ARM_JOINT,
        parameters={"joint_values": payload.joint_values},
        source=payload.source,
    )
    try:
        publish_result = publisher.publish(command)
    except RuntimeError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc
    return {
        "accepted": True,
        "command": command.model_dump(mode="json"),
        "publish_result": publish_result,
    }

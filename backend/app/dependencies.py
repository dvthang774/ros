from functools import lru_cache

from app.config import Settings, get_settings
from app.services.command_service import CommandService
from app.services.control_mode_service import InMemoryControlModeStore
from app.services.follow_service import FollowService, FollowStateStore
from app.services.gesture_service import GestureCommandService
from app.services.health_service import HealthService
from app.services.llm_parser import CommandParser
from app.services.navigation_service import NavigationService, NavigationStateStore
from app.services.ollama_client import OllamaClient
from app.services.ros_client import (
    InMemoryRosCameraSubscriber,
    InMemoryRosGestureStatusSubscriber,
    InMemoryRosMapSubscriber,
    InMemoryRosStatusSubscriber,
    InMemoryRosRuntimeSubscriber,
    GestureStatusStore,
    RosBridgePublisher,
    RosInitialPosePublisher,
    RosTeleopPublisher,
    RosRuntimePublisher,
    RuntimeStatusStore,
)
from app.services.status_service import (
    CameraService,
    InMemoryCameraStore,
    InMemoryMapStore,
    InMemoryStatusStore,
    MapService,
    StatusService,
)

CAMERA_SLOTS = ("camera_1", "camera_2")


@lru_cache(maxsize=1)
def get_ollama_client() -> OllamaClient:
    settings = get_settings()
    return OllamaClient(
        base_url=settings.ollama_base_url,
        model=settings.ollama_model,
        timeout_seconds=settings.ollama_timeout_seconds,
    )


@lru_cache(maxsize=1)
def get_parser_service() -> CommandParser:
    return CommandParser(get_ollama_client(), get_settings())


@lru_cache(maxsize=1)
def get_ros_publisher() -> RosBridgePublisher:
    settings: Settings = get_settings()
    return RosBridgePublisher(
        host=settings.rosbridge_host,
        port=settings.rosbridge_port,
        motion_topic=settings.ros_motion_topic,
        navigation_topic=settings.ros_navigation_topic,
        mission_topic=settings.ros_mission_topic,
        follow_topic=settings.ros_follow_topic,
        vision_topic=settings.ros_vision_topic,
        manipulation_topic=settings.ros_manipulation_topic,
    )


@lru_cache(maxsize=1)
def get_teleop_publisher() -> RosTeleopPublisher:
    settings: Settings = get_settings()
    return RosTeleopPublisher(
        host=settings.rosbridge_host,
        port=settings.rosbridge_port,
        teleop_topic=settings.ros_teleop_topic,
    )


@lru_cache(maxsize=1)
def get_runtime_publisher() -> RosRuntimePublisher:
    settings = get_settings()
    return RosRuntimePublisher(
        host=settings.rosbridge_host,
        port=settings.rosbridge_port,
        command_topic=settings.ros_runtime_command_topic,
    )


@lru_cache(maxsize=1)
def get_runtime_status_store() -> RuntimeStatusStore:
    return RuntimeStatusStore()


@lru_cache(maxsize=1)
def get_ros_runtime_subscriber() -> InMemoryRosRuntimeSubscriber:
    settings = get_settings()
    return InMemoryRosRuntimeSubscriber(
        host=settings.rosbridge_host,
        port=settings.rosbridge_port,
        topic_name=settings.ros_runtime_status_topic,
        store=get_runtime_status_store(),
    )


@lru_cache(maxsize=1)
def get_initial_pose_publisher() -> RosInitialPosePublisher:
    settings: Settings = get_settings()
    return RosInitialPosePublisher(
        host=settings.rosbridge_host,
        port=settings.rosbridge_port,
        topic_name=settings.ros_initial_pose_topic,
    )


@lru_cache(maxsize=1)
def get_status_store() -> InMemoryStatusStore:
    return InMemoryStatusStore()


@lru_cache(maxsize=1)
def get_map_store() -> InMemoryMapStore:
    return InMemoryMapStore()


@lru_cache(maxsize=1)
def get_camera_store() -> InMemoryCameraStore:
    settings = get_settings()
    return InMemoryCameraStore(CAMERA_SLOTS, settings.ros_camera_topics or (settings.ros_camera_topic,))


@lru_cache(maxsize=1)
def get_ros_status_subscriber() -> InMemoryRosStatusSubscriber:
    settings: Settings = get_settings()
    return InMemoryRosStatusSubscriber(
        host=settings.rosbridge_host,
        port=settings.rosbridge_port,
        status_topics=settings.ros_status_topics,
        status_store=get_status_store(),
        control_mode_store=get_control_mode_store(),
    )


@lru_cache(maxsize=1)
def get_ros_map_subscriber() -> InMemoryRosMapSubscriber:
    settings: Settings = get_settings()
    return InMemoryRosMapSubscriber(
        host=settings.rosbridge_host,
        port=settings.rosbridge_port,
        map_topic=settings.ros_map_topic,
        map_store=get_map_store(),
    )


@lru_cache(maxsize=1)
def get_ros_camera_subscriber() -> InMemoryRosCameraSubscriber:
    settings: Settings = get_settings()
    return InMemoryRosCameraSubscriber(
        host=settings.rosbridge_host,
        port=settings.rosbridge_port,
        camera_slots=CAMERA_SLOTS,
        default_topics=settings.ros_camera_topics or (settings.ros_camera_topic,),
        camera_store=get_camera_store(),
    )


@lru_cache(maxsize=1)
def get_gesture_status_store() -> GestureStatusStore:
    return GestureStatusStore()


@lru_cache(maxsize=1)
def get_ros_gesture_status_subscriber() -> InMemoryRosGestureStatusSubscriber:
    settings: Settings = get_settings()
    return InMemoryRosGestureStatusSubscriber(
        host=settings.rosbridge_host,
        port=settings.rosbridge_port,
        topic_name=settings.ros_gesture_status_topic,
        store=get_gesture_status_store(),
    )


def get_command_service() -> CommandService:
    return CommandService(
        parser=get_parser_service(),
        publisher=get_ros_publisher(),
        status_store=get_status_store(),
        control_mode_store=get_control_mode_store(),
    )


def get_gesture_command_service() -> GestureCommandService:
    return GestureCommandService(
        publisher=get_ros_publisher(),
        status_store=get_status_store(),
        control_mode_store=get_control_mode_store(),
    )


@lru_cache(maxsize=1)
def get_control_mode_store() -> InMemoryControlModeStore:
    return InMemoryControlModeStore()


def get_health_service() -> HealthService:
    return HealthService(
        parser_probe=get_parser_service(),
        ros_probe=get_ros_publisher(),
    )


def get_status_service() -> StatusService:
    return StatusService(get_status_store())


def get_map_service() -> MapService:
    settings = get_settings()
    return MapService(
        get_map_store(),
        save_dir=settings.project_root / "saved_maps",
    )


def get_camera_service() -> CameraService:
    return CameraService(get_camera_store())


@lru_cache(maxsize=1)
def get_navigation_state_store() -> NavigationStateStore:
    settings = get_settings()
    return NavigationStateStore(settings.project_root / "data" / "navigation_state.json")


def get_navigation_service() -> NavigationService:
    return NavigationService(
        command_publisher=get_ros_publisher(),
        initial_pose_publisher=get_initial_pose_publisher(),
        status_store=get_status_store(),
        control_mode_store=get_control_mode_store(),
        state_store=get_navigation_state_store(),
    )


@lru_cache(maxsize=1)
def get_follow_state_store() -> FollowStateStore:
    settings = get_settings()
    return FollowStateStore(settings.project_root / "data" / "follow_state.json")


def get_follow_service() -> FollowService:
    return FollowService(
        command_publisher=get_ros_publisher(),
        status_store=get_status_store(),
        control_mode_store=get_control_mode_store(),
        state_store=get_follow_state_store(),
    )


@lru_cache(maxsize=1)
def get_stool_classifier_service():
    from app.services.stool_classifier_service import StoolClassifierService

    settings = get_settings()
    return StoolClassifierService(settings.stool_model_weights_path)

import os
from functools import lru_cache
from pathlib import Path

from pydantic import BaseModel, Field


class Settings(BaseModel):
    app_name: str = os.getenv("APP_NAME", "Kobuki Control")
    app_version: str = os.getenv("APP_VERSION", "0.1.0")
    debug: bool = os.getenv("APP_DEBUG", "false").lower() == "true"

    project_root: Path = Path(__file__).resolve().parents[2]
    templates_dir: Path = Path(__file__).resolve().parent / "templates"
    static_dir: Path = Path(__file__).resolve().parent / "static"

    ollama_base_url: str = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
    ollama_model: str = os.getenv("OLLAMA_MODEL", "qwen2.5:3b")
    ollama_timeout_seconds: float = float(os.getenv("OLLAMA_TIMEOUT_SECONDS", "15.0"))

    rosbridge_host: str = os.getenv("ROSBRIDGE_HOST", "127.0.0.1")
    rosbridge_port: int = int(os.getenv("ROSBRIDGE_PORT", "9090"))
    ros_motion_topic: str = os.getenv("ROS_MOTION_TOPIC", "/robot_task_cmd")
    ros_navigation_topic: str = os.getenv("ROS_NAVIGATION_TOPIC", "/navigation_cmd")
    ros_mission_topic: str = os.getenv("ROS_MISSION_TOPIC", "/mission_cmd")
    ros_follow_topic: str = os.getenv("ROS_FOLLOW_TOPIC", "/follow_cmd")
    ros_vision_topic: str = os.getenv("ROS_VISION_TOPIC", "/vision_cmd")
    ros_manipulation_topic: str = os.getenv("ROS_MANIPULATION_TOPIC", "/manipulation_cmd")
    ros_runtime_command_topic: str = os.getenv("ROS_RUNTIME_COMMAND_TOPIC", "/robot_runtime_cmd")
    ros_runtime_status_topic: str = os.getenv("ROS_RUNTIME_STATUS_TOPIC", "/robot_runtime_status")
    ros_teleop_topic: str = os.getenv("ROS_TELEOP_TOPIC", "/cmd_vel_mux/input/teleop")
    teleop_smoothing_enabled: bool = os.getenv("TELEOP_SMOOTHING_ENABLED", "true").lower() == "true"
    teleop_velocity_smoothing_alpha: float = float(os.getenv("TELEOP_VELOCITY_SMOOTHING_ALPHA", "0.45"))
    teleop_linear_accel_limit: float = float(os.getenv("TELEOP_LINEAR_ACCEL_LIMIT", "0.20"))
    teleop_angular_accel_limit: float = float(os.getenv("TELEOP_ANGULAR_ACCEL_LIMIT", "0.90"))
    teleop_velocity_epsilon: float = float(os.getenv("TELEOP_VELOCITY_EPSILON", "0.005"))
    ros_map_topic: str = os.getenv("ROS_MAP_TOPIC", "/map")
    ros_initial_pose_topic: str = os.getenv("ROS_INITIAL_POSE_TOPIC", "/initialpose")
    ros_camera_topic: str = os.getenv("ROS_CAMERA_TOPIC", "/camera/rgb/image_raw/compressed")
    ros_gesture_status_topic: str = os.getenv("ROS_GESTURE_STATUS_TOPIC", "/gesture/status")
    ros_camera_topics: tuple[str, ...] = tuple(
        topic.strip()
        for topic in os.getenv(
            "ROS_CAMERA_TOPICS",
            "/camera_01/rgb/image_raw/compressed,/camera_02/rgb/image_raw/compressed,/camera/rgb/image_raw/compressed",
        ).split(",")
        if topic.strip()
    )
    camera_preview_transport: str = os.getenv("CAMERA_PREVIEW_TRANSPORT", "mjpeg").strip().lower() or "mjpeg"
    camera_1_mjpeg_url: str = os.getenv("CAMERA_1_MJPEG_URL", "").strip()
    camera_2_mjpeg_url: str = os.getenv("CAMERA_2_MJPEG_URL", "").strip()
    camera_1_hls_url: str = os.getenv("CAMERA_1_HLS_URL", "").strip()
    camera_2_hls_url: str = os.getenv("CAMERA_2_HLS_URL", "").strip()
    camera_1_webrtc_embed_url: str = os.getenv("CAMERA_1_WEBRTC_EMBED_URL", "").strip()
    camera_2_webrtc_embed_url: str = os.getenv("CAMERA_2_WEBRTC_EMBED_URL", "").strip()
    camera_1_external_player_url: str = os.getenv("CAMERA_1_EXTERNAL_PLAYER_URL", "").strip()
    camera_2_external_player_url: str = os.getenv("CAMERA_2_EXTERNAL_PLAYER_URL", "").strip()
    camera_preview_max_fps: float = float(os.getenv("CAMERA_PREVIEW_MAX_FPS", "8.0"))
    camera_preview_poll_seconds: float = float(os.getenv("CAMERA_PREVIEW_POLL_SECONDS", "10.0"))
    camera_proxy_connect_timeout_seconds: float = float(os.getenv("CAMERA_PROXY_CONNECT_TIMEOUT_SECONDS", "5.0"))
    camera_hls_proxy_timeout_seconds: float = float(os.getenv("CAMERA_HLS_PROXY_TIMEOUT_SECONDS", "5.0"))
    ros_status_topics: tuple[str, ...] = tuple(
        topic.strip()
        for topic in os.getenv(
            "ROS_STATUS_TOPICS",
            "/robot_task_status,/navigation_status,/mission_status,/vision_status,/follow_status,/manipulation_status",
        ).split(",")
        if topic.strip()
    )

    command_history_limit: int = Field(default=int(os.getenv("COMMAND_HISTORY_LIMIT", "20")), ge=1, le=100)
    parser_max_text_length: int = Field(default=int(os.getenv("PARSER_MAX_TEXT_LENGTH", "500")), ge=1, le=5000)

    stool_model_weights_path: Path = Path(
        os.getenv(
            "STOOL_MODEL_WEIGHTS_PATH",
            str(project_root / "models" / "resnet50_expert_labels_fold1_stage2.weights.h5"),
        )
    )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()

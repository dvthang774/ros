import asyncio
import json
import time

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.config import get_settings
from app.dependencies import get_control_mode_store, get_ros_publisher, get_teleop_publisher
from app.schemas import CommandIntent, CommandPriority, ControlMode, ParsedCommand

router = APIRouter(tags=["teleop"])
_active_teleop_websocket: WebSocket | None = None
_teleop_socket_lock = asyncio.Lock()


class TeleopVelocityFilter:
    def __init__(
        self,
        *,
        enabled: bool,
        alpha: float,
        linear_accel_limit: float,
        angular_accel_limit: float,
        epsilon: float,
    ) -> None:
        self.enabled = enabled
        self.alpha = min(1.0, max(0.0, alpha))
        self.linear_accel_limit = max(0.0, linear_accel_limit)
        self.angular_accel_limit = max(0.0, angular_accel_limit)
        self.epsilon = max(0.0, epsilon)
        self.actual_linear_x = 0.0
        self.actual_angular_z = 0.0
        self.last_update_at = time.monotonic()

    @staticmethod
    def _limit_delta(current: float, target: float, max_delta: float) -> float:
        delta = target - current
        if delta > max_delta:
            return current + max_delta
        if delta < -max_delta:
            return current - max_delta
        return target

    def reset(self) -> tuple[float, float]:
        self.actual_linear_x = 0.0
        self.actual_angular_z = 0.0
        self.last_update_at = time.monotonic()
        return 0.0, 0.0

    def step(self, target_linear_x: float, target_angular_z: float) -> tuple[float, float]:
        if not self.enabled:
            return target_linear_x, target_angular_z

        if abs(target_linear_x) <= self.epsilon and abs(target_angular_z) <= self.epsilon:
            return self.reset()

        now = time.monotonic()
        dt = max(0.001, now - self.last_update_at)
        self.last_update_at = now

        ema_linear_x = self.alpha * target_linear_x + (1.0 - self.alpha) * self.actual_linear_x
        ema_angular_z = self.alpha * target_angular_z + (1.0 - self.alpha) * self.actual_angular_z
        linear_x = self._limit_delta(
            self.actual_linear_x,
            ema_linear_x,
            self.linear_accel_limit * dt,
        )
        angular_z = self._limit_delta(
            self.actual_angular_z,
            ema_angular_z,
            self.angular_accel_limit * dt,
        )

        if abs(linear_x) < self.epsilon:
            linear_x = 0.0
        if abs(angular_z) < self.epsilon:
            angular_z = 0.0

        self.actual_linear_x = linear_x
        self.actual_angular_z = angular_z
        return linear_x, angular_z


@router.websocket("/ws/teleop")
async def teleop_stream(websocket: WebSocket) -> None:
    global _active_teleop_websocket
    await websocket.accept()
    async with _teleop_socket_lock:
        previous_socket = _active_teleop_websocket
        _active_teleop_websocket = websocket
    if previous_socket is not None and previous_socket is not websocket:
        try:
            await previous_socket.close(code=4001, reason="replaced by a newer teleop session")
        except Exception:
            pass

    settings = get_settings()
    publisher = get_teleop_publisher()
    control_mode_store = get_control_mode_store()
    ros_publisher = get_ros_publisher()
    current_source = "web-ui-keyboard"
    velocity_filter = TeleopVelocityFilter(
        enabled=settings.teleop_smoothing_enabled,
        alpha=settings.teleop_velocity_smoothing_alpha,
        linear_accel_limit=settings.teleop_linear_accel_limit,
        angular_accel_limit=settings.teleop_angular_accel_limit,
        epsilon=settings.teleop_velocity_epsilon,
    )
    teleop_was_active = False

    try:
        while True:
            payload = await websocket.receive_text()
            decoded = json.loads(payload)
            linear_x = float(decoded.get("linear_x", 0.0))
            angular_z = float(decoded.get("angular_z", 0.0))
            source = str(decoded.get("source", "keyboard")).strip().lower()
            current_source = "web-ui-gesture-teleop" if source == "gesture" else "web-ui-keyboard"

            if abs(linear_x) > 0.0 or abs(angular_z) > 0.0:
                if not teleop_was_active or control_mode_store.is_autonomous_active():
                    ros_publisher.publish(
                        ParsedCommand(
                            intent=CommandIntent.STOP_ROBOT,
                            parameters={},
                            priority=CommandPriority.HIGH,
                            source=current_source,
                        )
                    )
                teleop_was_active = True
                control_mode_store.claim(
                    ControlMode.TELEOP_GESTURE if source == "gesture" else ControlMode.TELEOP_KEYBOARD,
                    current_source,
                    "Teleop stream is active",
                )
            else:
                teleop_was_active = False
                control_mode_store.release(source=current_source, message="Teleop stream is idle")

            filtered_linear_x, filtered_angular_z = velocity_filter.step(linear_x, angular_z)
            try:
                publisher.publish_twist(linear_x=filtered_linear_x, angular_z=filtered_angular_z)
            except RuntimeError as exc:
                # Keep the browser socket alive so a temporary rosbridge outage
                # can recover without requiring the operator to reload the page.
                await websocket.send_json({"type": "teleop_error", "message": "ROS bridge unavailable"})
            await asyncio.sleep(0)
    except WebSocketDisconnect:
        async with _teleop_socket_lock:
            is_current_socket = _active_teleop_websocket is websocket
            if is_current_socket:
                _active_teleop_websocket = None
        if is_current_socket:
            publisher.stop()
            control_mode_store.release(source=current_source, message="Teleop socket disconnected")
        return
    except Exception:
        async with _teleop_socket_lock:
            is_current_socket = _active_teleop_websocket is websocket
            if is_current_socket:
                _active_teleop_websocket = None
        if is_current_socket:
            publisher.stop()
            control_mode_store.release(source=current_source, message="Teleop socket closed after error")
        await websocket.close()

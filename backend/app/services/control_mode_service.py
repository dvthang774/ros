from __future__ import annotations

from threading import Lock

from app.schemas import ControlMode, ControlModeSnapshot


class InMemoryControlModeStore:
    def __init__(self) -> None:
        self._lock = Lock()
        self._snapshot = ControlModeSnapshot()

    def get(self) -> ControlModeSnapshot:
        with self._lock:
            return self._snapshot.model_copy(deep=True)

    def claim(self, mode: ControlMode, source: str, message: str) -> ControlModeSnapshot:
        with self._lock:
            self._snapshot = ControlModeSnapshot(
                mode=mode,
                source=source,
                active=mode != ControlMode.IDLE,
                message=message,
            )
            return self._snapshot.model_copy(deep=True)

    def release(self, source: str | None = None, message: str = "No active controller") -> ControlModeSnapshot:
        with self._lock:
            if source is not None and self._snapshot.source != source:
                return self._snapshot.model_copy(deep=True)
            self._snapshot = ControlModeSnapshot(
                mode=ControlMode.IDLE,
                source=source or "system",
                active=False,
                message=message,
            )
            return self._snapshot.model_copy(deep=True)

    def is_teleop_active(self) -> bool:
        with self._lock:
            return self._snapshot.mode in (ControlMode.TELEOP_KEYBOARD, ControlMode.TELEOP_GESTURE)

    def is_autonomous_active(self) -> bool:
        with self._lock:
            return self._snapshot.mode == ControlMode.AUTONOMOUS

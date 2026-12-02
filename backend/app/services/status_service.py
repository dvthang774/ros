import re
from pathlib import Path
from threading import Lock

from app.schemas import CameraSnapshot, CommandState, MapSaveResponse, MapSnapshot, RobotStatus
from app.services.contracts import CameraStore, MapStore, StatusStore

_MAP_NAME_RE = re.compile(r"[^a-zA-Z0-9._-]+")


class InMemoryStatusStore:
    def __init__(self) -> None:
        self._lock = Lock()
        self._latest = RobotStatus(
            command_id=None,
            state=CommandState.QUEUED,
            message="No commands submitted yet",
        )

    def set_latest(self, status: RobotStatus) -> None:
        with self._lock:
            self._latest = status

    def get_latest(self) -> RobotStatus:
        with self._lock:
            return self._latest.model_copy(deep=True)


class StatusService:
    def __init__(self, status_store: StatusStore) -> None:
        self._status_store = status_store

    def latest(self) -> RobotStatus:
        return self._status_store.get_latest()


class InMemoryMapStore:
    def __init__(self) -> None:
        self._lock = Lock()
        self._latest = MapSnapshot()

    def set_latest(self, snapshot: MapSnapshot) -> None:
        with self._lock:
            self._latest = snapshot

    def get_latest(self) -> MapSnapshot:
        with self._lock:
            return self._latest.model_copy(deep=True)


class MapService:
    def __init__(self, map_store: MapStore, save_dir: Path) -> None:
        self._map_store = map_store
        self._save_dir = save_dir

    def latest(self) -> MapSnapshot:
        return self._map_store.get_latest()

    def save(self, name: str | None = None) -> MapSaveResponse:
        snapshot = self.latest()
        width = snapshot.info.width
        height = snapshot.info.height
        data = snapshot.data

        if not snapshot.available or width <= 0 or height <= 0 or len(data) != width * height:
            raise ValueError("Map is not ready to save.")

        self._save_dir.mkdir(parents=True, exist_ok=True)
        base_name = self._resolve_name(name)
        image_path = self._save_dir / f"{base_name}.pgm"
        metadata_path = self._save_dir / f"{base_name}.yaml"

        image_path.write_bytes(self._build_pgm(snapshot))
        metadata_path.write_text(self._build_yaml(snapshot, image_path.name), encoding="utf-8")

        return MapSaveResponse(
            name=base_name,
            image_path=str(image_path),
            metadata_path=str(metadata_path),
            width=width,
            height=height,
            resolution=snapshot.info.resolution,
            message=f"Saved map to {image_path.name} and {metadata_path.name}",
        )

    def _resolve_name(self, requested_name: str | None) -> str:
        base_name = _MAP_NAME_RE.sub("-", requested_name or "").strip("-.")
        if not base_name:
            base_name = self.latest().updated_at.astimezone().strftime("map-%Y%m%d-%H%M%S")

        candidate = base_name
        suffix = 1
        while (self._save_dir / f"{candidate}.pgm").exists() or (self._save_dir / f"{candidate}.yaml").exists():
            candidate = f"{base_name}-{suffix}"
            suffix += 1
        return candidate

    def _build_pgm(self, snapshot: MapSnapshot) -> bytes:
        width = snapshot.info.width
        height = snapshot.info.height
        header = f"P5\n# CREATOR: Kobuki Control Web UI\n{width} {height}\n255\n".encode("ascii")
        pixels = bytearray()

        for y in range(height - 1, -1, -1):
            row_offset = y * width
            for x in range(width):
                value = snapshot.data[row_offset + x]
                if value < 0:
                    pixels.append(205)
                elif value >= 65:
                    pixels.append(0)
                elif value <= 19:
                    pixels.append(254)
                else:
                    pixels.append(205)

        return header + bytes(pixels)

    def _build_yaml(self, snapshot: MapSnapshot, image_name: str) -> str:
        return (
            f"image: {image_name}\n"
            f"resolution: {snapshot.info.resolution:.6f}\n"
            f"origin: [{snapshot.info.origin_x:.6f}, {snapshot.info.origin_y:.6f}, 0.000000]\n"
            "negate: 0\n"
            "occupied_thresh: 0.65\n"
            "free_thresh: 0.196\n"
        )


class InMemoryCameraStore:
    def __init__(self, slots: tuple[str, ...], default_topics: tuple[str, ...]) -> None:
        self._lock = Lock()
        self._slots = slots
        self._known_topics = {topic for topic in default_topics if topic}
        self._slot_topics: dict[str, str] = {}
        self._latest: dict[str, CameraSnapshot] = {}

        fallback_topics = list(default_topics) or ["/camera/rgb/image_raw/compressed"]
        for index, slot in enumerate(slots):
            topic = fallback_topics[min(index, len(fallback_topics) - 1)]
            self._slot_topics[slot] = topic
            self._latest[slot] = CameraSnapshot(
                topic=topic,
                message=f"Camera slot {slot} is waiting for frames",
            )

    def set_latest(self, slot: str, snapshot: CameraSnapshot) -> None:
        with self._lock:
            self._ensure_slot(slot)
            self._known_topics.add(snapshot.topic)
            self._latest[slot] = snapshot

    def get_latest(self, slot: str) -> CameraSnapshot:
        with self._lock:
            self._ensure_slot(slot)
            return self._latest[slot].model_copy(deep=True)

    def set_slot_topic(self, slot: str, topic: str) -> None:
        with self._lock:
            self._ensure_slot(slot)
            self._known_topics.add(topic)
            self._slot_topics[slot] = topic
            self._latest[slot] = CameraSnapshot(
                topic=topic,
                message=f"Camera slot {slot} is waiting for frames from {topic}",
            )

    def get_slot_topic(self, slot: str) -> str:
        with self._lock:
            self._ensure_slot(slot)
            return self._slot_topics[slot]

    def list_slot_topics(self) -> dict[str, str]:
        with self._lock:
            return dict(self._slot_topics)

    def list_known_topics(self) -> list[str]:
        with self._lock:
            return sorted(self._known_topics)

    def register_topic(self, topic: str) -> None:
        with self._lock:
            if topic:
                self._known_topics.add(topic)

    def _ensure_slot(self, slot: str) -> None:
        if slot not in self._slot_topics:
            raise ValueError(f"Unknown camera slot: {slot}")


class CameraService:
    def __init__(self, camera_store: CameraStore) -> None:
        self._camera_store = camera_store

    def latest(self, slot: str) -> CameraSnapshot:
        return self._camera_store.get_latest(slot)

    def assign_topic(self, slot: str, topic: str) -> None:
        self._camera_store.set_slot_topic(slot, topic)

    def list_topics(self) -> list[str]:
        return self._camera_store.list_known_topics()

    def list_slot_topics(self) -> dict[str, str]:
        return self._camera_store.list_slot_topics()

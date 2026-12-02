from app.schemas import HealthStatus
from app.services.contracts import HealthProbe, RobotPublisher


class HealthService:
    def __init__(self, parser_probe: HealthProbe, ros_probe: RobotPublisher) -> None:
        self._parser_probe = parser_probe
        self._ros_probe = ros_probe

    def get_status(self) -> HealthStatus:
        ollama_ok = self._parser_probe.reachable()
        ros_ok = self._ros_probe.reachable()

        overall = "ok" if ollama_ok and ros_ok else "degraded"
        return HealthStatus(
            status=overall,
            ollama="reachable" if ollama_ok else "unreachable",
            rosbridge="reachable" if ros_ok else "unreachable",
        )

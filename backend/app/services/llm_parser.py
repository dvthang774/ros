import re
from typing import Any

from app.config import Settings
from app.schemas import CommandIntent, CommandPriority, ParsedCommand
from app.services.ollama_client import OllamaClient


class CommandParser:
    def __init__(self, client: OllamaClient, settings: Settings) -> None:
        self._client = client
        self._settings = settings

    def reachable(self) -> bool:
        return self._client.reachable()

    def parse(self, text: str, source: str) -> tuple[ParsedCommand, str]:
        if len(text) > self._settings.parser_max_text_length:
            raise ValueError("command text is too long")

        emergency_command = self._parse_emergency(text, source)
        if emergency_command is not None:
            return emergency_command, "rule-based"

        linear_distance_command = self._parse_linear_distance(text, source)
        if linear_distance_command is not None:
            return linear_distance_command, "rule-based"

        return_home_command = self._parse_return_home(text, source)
        if return_home_command is not None:
            return return_home_command, "rule-based"

        go_to_waypoint_command = self._parse_waypoint(text, source)
        if go_to_waypoint_command is not None:
            return go_to_waypoint_command, "rule-based"

        fetch_object_command = self._parse_fetch_object(text, source)
        if fetch_object_command is not None:
            return fetch_object_command, "rule-based"

        arm_command = self._parse_arm_command(text, source)
        if arm_command is not None:
            return arm_command, "rule-based"

        payload = self._client.generate_json(self._build_prompt(text))
        command = self._command_from_payload(payload, source)
        return command, "ollama"

    def _parse_emergency(self, text: str, source: str) -> ParsedCommand | None:
        normalized = text.strip().lower()
        emergency_patterns = (
            r"\bdung lai ngay\b",
            r"\bdung lai\b",
            r"\bdung khan cap\b",
            r"\bstop\b",
        )
        if any(re.search(pattern, normalized) for pattern in emergency_patterns):
            return ParsedCommand(
                intent=CommandIntent.STOP_ROBOT,
                parameters={},
                priority=CommandPriority.HIGH,
                source=source,
            )
        return None

    def _parse_linear_distance(self, text: str, source: str) -> ParsedCommand | None:
        normalized = text.strip().lower().replace(",", ".")
        direction_sign = None
        if any(token in normalized for token in ("lui", "lùi")):
            direction_sign = -1.0
        elif any(token in normalized for token in ("tien", "tiến")):
            direction_sign = 1.0

        if direction_sign is None:
            return None

        match = re.search(r"(-?\d+(?:\.\d+)?)\s*(m|met|meter|metre|cm|centimet|centimeter)", normalized)
        if match is None:
            return None

        raw_distance = float(match.group(1))
        unit = match.group(2)
        distance_m = abs(raw_distance)
        if unit in ("cm", "centimet", "centimeter"):
            distance_m /= 100.0

        if distance_m <= 0.0:
            return None

        speed_mps = 0.1 if distance_m <= 0.3 else 0.15
        return ParsedCommand(
            intent=CommandIntent.MOVE_LINEAR,
            parameters={
                "target_distance_m": round(direction_sign * distance_m, 4),
                "speed_mps": round(speed_mps, 3),
            },
            priority=CommandPriority.NORMAL,
            source=source,
        )

    def _parse_return_home(self, text: str, source: str) -> ParsedCommand | None:
        normalized = text.strip().lower()
        patterns = (
            r"\bve nha\b",
            r"\bquay ve nha\b",
            r"\bquay ve home\b",
            r"\breturn home\b",
        )
        if not any(re.search(pattern, normalized) for pattern in patterns):
            return None

        return ParsedCommand(
            intent=CommandIntent.RETURN_HOME,
            parameters={},
            priority=CommandPriority.NORMAL,
            source=source,
        )

    def _parse_waypoint(self, text: str, source: str) -> ParsedCommand | None:
        normalized = text.strip().lower()
        waypoint_aliases = {
            "home": ("home", "nha", "điểm gốc", "diem goc"),
            "table_zone": ("ban", "ban an", "table", "table_zone"),
            "drop_zone": ("drop zone", "drop_zone", "diem dat", "điểm đặt"),
        }
        if not any(token in normalized for token in ("toi", "tới", "den", "đến", "go to")):
            return None

        for waypoint_name, aliases in waypoint_aliases.items():
            if any(alias in normalized for alias in aliases):
                return ParsedCommand(
                    intent=CommandIntent.GO_TO_WAYPOINT,
                    parameters={"waypoint": waypoint_name},
                    priority=CommandPriority.NORMAL,
                    source=source,
                )
        return None

    def _parse_fetch_object(self, text: str, source: str) -> ParsedCommand | None:
        normalized = text.strip().lower()
        fetch_tokens = ("lay", "lấy", "nhat", "nhặt", "mang", "mang ve", "mang về")
        if not any(token in normalized for token in fetch_tokens):
            return None

        target_object = "vat_the"
        object_aliases = {
            "coc": ("coc", "cốc", "ly"),
            "chai": ("chai", "bottle"),
            "hop": ("hop", "hộp", "box"),
        }
        for object_name, aliases in object_aliases.items():
            if any(alias in normalized for alias in aliases):
                target_object = object_name
                break

        location_hint = None
        if "tren ban" in normalized or "trên bàn" in normalized:
            location_hint = "tren ban"

        parameters: dict[str, Any] = {
            "target_object": target_object,
            "search_waypoint": "table_zone",
            "dropoff_waypoint": "home",
        }
        if location_hint is not None:
            parameters["target_location_hint"] = location_hint

        return ParsedCommand(
            intent=CommandIntent.FETCH_OBJECT,
            parameters=parameters,
            priority=CommandPriority.NORMAL,
            source=source,
        )

    def _parse_arm_command(self, text: str, source: str) -> ParsedCommand | None:
        normalized = text.strip().lower()

        if any(token in normalized for token in ("dung tay may", "dung canh tay", "stop arm")):
            return ParsedCommand(
                intent=CommandIntent.STOP_ARM,
                parameters={},
                priority=CommandPriority.HIGH,
                source=source,
            )

        if any(token in normalized for token in ("gap tay lai", "thu tay ve", "ve tu the stow", "stow arm")):
            return ParsedCommand(
                intent=CommandIntent.STOW_ARM,
                parameters={},
                priority=CommandPriority.NORMAL,
                source=source,
            )

        if any(token in normalized for token in ("dua tay ra san sang", "tu the san sang", "ready arm")):
            return ParsedCommand(
                intent=CommandIntent.READY_ARM,
                parameters={},
                priority=CommandPriority.NORMAL,
                source=source,
            )

        if any(token in normalized for token in ("mo kep", "mo gripper", "open gripper")):
            return ParsedCommand(
                intent=CommandIntent.OPEN_GRIPPER,
                parameters={},
                priority=CommandPriority.NORMAL,
                source=source,
            )

        if any(token in normalized for token in ("dong kep", "kep lai", "close gripper")):
            return ParsedCommand(
                intent=CommandIntent.CLOSE_GRIPPER,
                parameters={},
                priority=CommandPriority.NORMAL,
                source=source,
            )

        if any(token in normalized for token in ("gap vat", "pick object", "pick up")):
            target_object = "vat_the"
            if any(token in normalized for token in ("coc", "cốc", "ly")):
                target_object = "coc"
            elif any(token in normalized for token in ("chai", "bottle")):
                target_object = "chai"
            elif any(token in normalized for token in ("hop", "hộp", "box")):
                target_object = "hop"

            return ParsedCommand(
                intent=CommandIntent.PICK_OBJECT,
                parameters={
                    "target_object": target_object,
                    "grasp_type": "top_grasp",
                },
                priority=CommandPriority.NORMAL,
                source=source,
            )

        if any(token in normalized for token in ("dat vat", "tha vat", "place object")):
            return ParsedCommand(
                intent=CommandIntent.PLACE_OBJECT,
                parameters={},
                priority=CommandPriority.NORMAL,
                source=source,
            )

        return None

    def _build_prompt(self, text: str) -> str:
        return f"""
You convert Vietnamese robot commands into strict JSON.

Allowed intents:
- stop_robot
- stop_arm
- move_linear
- rotate
- go_to_pose
- go_to_waypoint
- fetch_object
- stow_arm
- ready_arm
- open_gripper
- close_gripper
- move_arm_joint
- move_arm_pose
- pick_object
- place_object
- cancel_task
- return_home

Rules:
- Return JSON only.
- Use fields: intent, parameters, priority.
- priority must be "high" or "normal".
- If the command is ambiguous, choose the safest matching intent.
- For move_linear distance commands, prefer target_distance_m over duration_sec.
- target_distance_m is signed: positive for forward, negative for backward.

Examples:
Input: "Dung lai ngay"
Output: {{"intent":"stop_robot","parameters":{{}},"priority":"high"}}

Input: "Tien len 20 centimet"
Output: {{"intent":"move_linear","parameters":{{"target_distance_m":0.2,"speed_mps":0.1}},"priority":"normal"}}

Input: "Lui 0.5 met"
Output: {{"intent":"move_linear","parameters":{{"target_distance_m":-0.5,"speed_mps":0.15}},"priority":"normal"}}

Input: "Xoay trai 30 do"
Output: {{"intent":"rotate","parameters":{{"angular_speed_rps":0.3,"duration_sec":1.7}},"priority":"normal"}}

Input: "Thu tay ve"
Output: {{"intent":"stow_arm","parameters":{{}},"priority":"normal"}}

Input: "Mo kep"
Output: {{"intent":"open_gripper","parameters":{{}},"priority":"normal"}}

Input: "Gap cai coc"
Output: {{"intent":"pick_object","parameters":{{"target_object":"coc","grasp_type":"top_grasp"}},"priority":"normal"}}

Input: "{text}"
Output:
""".strip()

    def _command_from_payload(self, payload: dict[str, Any], source: str) -> ParsedCommand:
        if "intent" not in payload:
            raise ValueError("parsed command missing intent")

        return ParsedCommand(
            intent=payload["intent"],
            parameters=payload.get("parameters", {}),
            priority=payload.get("priority", CommandPriority.NORMAL),
            source=source,
        )

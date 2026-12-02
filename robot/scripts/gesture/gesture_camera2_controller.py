#!/usr/bin/env python3
from __future__ import annotations

import argparse
import base64
import http.server
import json
import signal
import socketserver
import threading
import time
from html import escape
from collections import deque
from pathlib import Path
from typing import Any

import cv2
import mediapipe as mp
import numpy as np
import onnxruntime as ort
import roslibpy


HAND_CONNECTIONS = tuple((edge[0], edge[1]) for edge in mp.solutions.hands.HAND_CONNECTIONS)
DEBUG_WINDOW_NAME = "Jupiter Gesture Camera2"
DEBUG_STREAM_BOUNDARY = "gesture-frame"


class ThreadingHTTPServer(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True
    allow_reuse_address = True


class GestureDebugStreamHandler(http.server.BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        controller = self.server.controller  # type: ignore[attr-defined]
        if self.path in ("/", "/index.html"):
            if controller.args.debug_page_camera_url:
                self._serve_webrtc_overlay_page(controller)
                return
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(
                (
                    "<!doctype html><html><head><title>Jupiter Gesture Camera2</title>"
                    "<style>body{margin:0;background:#111;color:#eee;font-family:sans-serif;}"
                    ".wrap{display:grid;place-items:center;min-height:100vh;}"
                    "img{max-width:100vw;max-height:100vh;object-fit:contain;}</style></head>"
                    "<body><div class='wrap'><img src='/stream.mjpg'></div></body></html>"
                ).encode("utf-8")
            )
            return

        if self.path == "/status.json":
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            with controller.lock:
                payload = dict(controller.latest_status)
            self.wfile.write(json.dumps(payload, sort_keys=True).encode("utf-8"))
            return

        if self.path != "/stream.mjpg":
            self.send_error(404)
            return

        self.send_response(200)
        self.send_header("Content-Type", "multipart/x-mixed-replace; boundary=%s" % DEBUG_STREAM_BOUNDARY)
        self.send_header("Cache-Control", "no-cache, no-store, must-revalidate")
        self.send_header("Pragma", "no-cache")
        self.end_headers()

        last_frame_id = -1
        while controller.running:
            with controller.debug_frame_condition:
                controller.debug_frame_condition.wait(timeout=1.0)
                frame = controller.debug_jpeg
                frame_id = controller.debug_frame_id
            if frame is None or frame_id == last_frame_id:
                continue
            last_frame_id = frame_id
            try:
                self.wfile.write(("--%s\r\n" % DEBUG_STREAM_BOUNDARY).encode("ascii"))
                self.wfile.write(b"Content-Type: image/jpeg\r\n")
                self.wfile.write(("Content-Length: %d\r\n\r\n" % len(frame)).encode("ascii"))
                self.wfile.write(frame)
                self.wfile.write(b"\r\n")
            except (BrokenPipeError, ConnectionResetError):
                break

    def log_message(self, _format: str, *_args: Any) -> None:
        return

    def _serve_webrtc_overlay_page(self, controller: Any) -> None:
        camera_url = escape(controller.args.debug_page_camera_url, quote=True)
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(
            f"""<!doctype html>
<html>
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Jupiter Gesture Overlay</title>
  <style>
    html, body {{ margin: 0; height: 100%; background: #050505; overflow: hidden; font-family: Arial, sans-serif; }}
    iframe {{ position: fixed; inset: 0; width: 100vw; height: 100vh; border: 0; background: #000; }}
    .overlay {{ pointer-events: none; position: fixed; inset: 0; display: grid; place-items: center; }}
    .roi {{ width: min(52vw, 52vh); aspect-ratio: 1 / 1; border: 4px dashed rgba(255,255,255,.88); border-radius: 14px;
      box-shadow: 0 0 0 999px rgba(0,0,0,.06), 0 0 22px rgba(0,0,0,.35); }}
    .overlay.locked .roi {{ border-color: #29e3a2; box-shadow: 0 0 0 999px rgba(41,227,162,.08), 0 0 24px rgba(41,227,162,.42); }}
    .overlay.warn .roi {{ border-color: #ffb347; box-shadow: 0 0 0 999px rgba(255,179,71,.08), 0 0 24px rgba(255,179,71,.42); }}
    .hud {{ position: fixed; left: 18px; top: 18px; max-width: calc(100vw - 36px); padding: 10px 13px; border-radius: 10px;
      background: rgba(0,0,0,.72); color: #fff; font-size: 18px; font-weight: 700; line-height: 1.3; text-shadow: 0 1px 2px #000; }}
    .sub {{ display: block; margin-top: 3px; font-size: 13px; font-weight: 600; opacity: .88; }}
  </style>
</head>
<body>
  <iframe src="{camera_url}" allow="autoplay; fullscreen"></iframe>
  <div id="overlay" class="overlay warn"><div class="roi"></div></div>
  <div id="hud" class="hud">Gesture: waiting<span class="sub">place hand inside the box</span></div>
  <script>
    const overlay = document.getElementById("overlay");
    const hud = document.getElementById("hud");
    async function refreshStatus() {{
      try {{
        const response = await fetch("/status.json?ts=" + Date.now(), {{ cache: "no-store" }});
        const status = await response.json();
        const label = status.label || "none";
        const state = status.state || "idle";
        const confidence = Number(status.confidence || 0);
        const tvx = Number(status.target_linear_x || 0);
        const twz = Number(status.target_angular_z || 0);
        const avx = Number(status.actual_linear_x || 0);
        const awz = Number(status.actual_angular_z || 0);
        const locked = state === "stable" && !["none", "unknown", "outside_roi"].includes(label);
        const warn = ["no_hand", "outside_roi"].includes(state) || ["none", "unknown", "outside_roi"].includes(label);
        overlay.classList.toggle("locked", locked);
        overlay.classList.toggle("warn", warn);
        hud.innerHTML = `Gesture: ${{label}} | ${{state}} | conf ${{confidence.toFixed(2)}}<span class="sub">target ${{tvx.toFixed(2)}}/${{twz.toFixed(2)}} · actual ${{avx.toFixed(2)}}/${{awz.toFixed(2)}} · control ${{status.dry_run ? "DRY" : "ON"}}</span>`;
      }} catch (error) {{
        overlay.classList.remove("locked");
        overlay.classList.add("warn");
        hud.innerHTML = "Gesture: status unavailable<span class=\\"sub\\">waiting for sidecar</span>";
      }}
    }}
    refreshStatus();
    setInterval(refreshStatus, 120);
  </script>
</body>
</html>""".encode("utf-8")
        )


def decode_compressed_image(message: dict[str, Any]) -> np.ndarray | None:
    data = message.get("data")
    if data is None:
        return None
    if isinstance(data, str):
        raw = base64.b64decode(data)
    else:
        raw = bytes(data)
    encoded = np.frombuffer(raw, dtype=np.uint8)
    return cv2.imdecode(encoded, cv2.IMREAD_COLOR)


def softmax(values: np.ndarray) -> np.ndarray:
    shifted = values - np.max(values)
    exps = np.exp(shifted)
    return exps / np.sum(exps)


def render_skeleton(landmarks: list[Any], size: int = 224) -> np.ndarray:
    points = np.array([[landmark.x, landmark.y, landmark.z] for landmark in landmarks], dtype=np.float32)
    points -= points[0].copy()
    distances = np.linalg.norm(points[:, :2], axis=1)
    scale = float(np.max(distances))
    if scale > 1e-6:
        points /= scale

    center_x = size // 2
    center_y = size // 2
    drawing_scale = size * 0.35

    def project(index: int) -> tuple[int, int]:
        point = points[index]
        x = int(center_x + point[0] * drawing_scale)
        y = int(center_y + point[1] * drawing_scale)
        return max(0, min(size - 1, x)), max(0, min(size - 1, y))

    canvas = np.zeros((size, size, 3), dtype=np.uint8)
    for start, end in HAND_CONNECTIONS:
        cv2.line(canvas, project(start), project(end), (255, 255, 255), 2, cv2.LINE_AA)
    for index in range(len(points)):
        cv2.circle(canvas, project(index), 3, (255, 255, 255), -1, cv2.LINE_AA)
    return canvas


def image_to_bchw(image: np.ndarray) -> np.ndarray:
    rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB).astype(np.float32) / 255.0
    return np.transpose(rgb, (2, 0, 1))[None, :, :, :]


class GestureState:
    def __init__(self, stable_ms: int, cooldown_ms: int, min_frames: int) -> None:
        self.stable_sec = stable_ms / 1000.0
        self.cooldown_sec = cooldown_ms / 1000.0
        self.min_frames = min_frames
        self.history: deque[tuple[float, str]] = deque()
        self.cooldown_until = 0.0

    def observe(self, label: str, now: float) -> bool:
        while self.history and now - self.history[0][0] > self.stable_sec:
            self.history.popleft()
        self.history.append((now, label))
        if now < self.cooldown_until:
            return False
        if len(self.history) < self.min_frames:
            return False
        labels = [item[1] for item in self.history]
        ratio = labels.count(label) / float(len(labels))
        if label not in ("none", "unknown", "outside_roi") and ratio >= 0.8:
            self.cooldown_until = now + self.cooldown_sec
            return True
        return False


class GestureCamera2Controller:
    def __init__(self, args: argparse.Namespace) -> None:
        self.args = args
        self.labels = json.loads(Path(args.labels).read_text())
        self.session = ort.InferenceSession(args.model, providers=["CPUExecutionProvider"])
        self.input_name = self.session.get_inputs()[0].name
        self.output_name = self.session.get_outputs()[0].name
        self.ros = roslibpy.Ros(host=args.rosbridge_host, port=args.rosbridge_port)
        camera_throttle_ms = args.camera_throttle_ms
        if camera_throttle_ms <= 0 and args.max_fps > 0:
            camera_throttle_ms = max(1, int(1000.0 / args.max_fps))
        self.camera_topic = (
            roslibpy.Topic(
                self.ros,
                args.camera_topic,
                "sensor_msgs/CompressedImage",
                throttle_rate=camera_throttle_ms,
                queue_length=1,
            )
            if not args.camera_url
            else None
        )
        self.cmd_topic = roslibpy.Topic(self.ros, args.cmd_vel_topic, "geometry_msgs/Twist")
        self.status_topic = roslibpy.Topic(self.ros, args.status_topic, "std_msgs/String")
        self.debug_image_topic = (
            roslibpy.Topic(self.ros, args.debug_image_topic, "sensor_msgs/CompressedImage")
            if args.debug_image_topic
            else None
        )
        self.last_frame_at = 0.0
        self.last_cmd_at = 0.0
        self.last_label = "none"
        self.target_linear_x = 0.0
        self.target_angular_z = 0.0
        self.actual_linear_x = 0.0
        self.actual_angular_z = 0.0
        self.target_updated_at = 0.0
        self.latest_status: dict[str, Any] = {
            "label": "none",
            "confidence": 0.0,
            "state": "idle",
            "dry_run": args.dry_run,
            "cmd_vel_topic": args.cmd_vel_topic,
            "target_linear_x": 0.0,
            "target_angular_z": 0.0,
            "actual_linear_x": 0.0,
            "actual_angular_z": 0.0,
            "updated_at": time.time(),
        }
        self.running = False
        self.lock = threading.Lock()
        self.state = GestureState(args.stable_ms, args.cooldown_ms, args.min_stable_frames)
        self.mp_hands = mp.solutions.hands.Hands(
            static_image_mode=False,
            max_num_hands=1,
            min_detection_confidence=args.hand_detection_confidence,
            min_tracking_confidence=args.hand_tracking_confidence,
        )
        self.mp_draw = mp.solutions.drawing_utils
        self.mp_draw_styles = mp.solutions.drawing_styles
        self.debug_http_server: ThreadingHTTPServer | None = None
        self.debug_jpeg: bytes | None = None
        self.debug_frame_id = 0
        self.debug_frame_condition = threading.Condition()

    def start(self) -> None:
        self.running = True
        self.ros.run(timeout=5)
        if not self.ros.is_connected:
            raise RuntimeError("rosbridge is not connected")
        if self.camera_topic is not None:
            self.camera_topic.subscribe(self.on_camera)
        else:
            threading.Thread(target=self.camera_url_loop, daemon=True).start()
        threading.Thread(target=self.watchdog_loop, daemon=True).start()
        threading.Thread(target=self.command_loop, daemon=True).start()
        if self.args.debug_window:
            cv2.namedWindow(DEBUG_WINDOW_NAME, cv2.WINDOW_NORMAL)
            cv2.resizeWindow(DEBUG_WINDOW_NAME, self.args.debug_window_width, self.args.debug_window_height)
        if self.args.debug_stream_port > 0:
            self.start_debug_stream()
        print(
            "gesture_camera2_controller started "
            f"camera={self.args.camera_url or self.args.camera_topic} cmd={self.args.cmd_vel_topic} "
            f"dry_run={self.args.dry_run}"
        )
        while self.running:
            time.sleep(0.2)

    def stop(self) -> None:
        self.running = False
        self.publish_stop("shutdown")
        if self.camera_topic is not None:
            try:
                self.camera_topic.unsubscribe()
            except Exception:
                pass
        if self.ros.is_connected:
            self.ros.terminate()
        if self.args.debug_window:
            cv2.destroyWindow(DEBUG_WINDOW_NAME)
        if self.debug_http_server is not None:
            self.debug_http_server.shutdown()
            self.debug_http_server.server_close()

    def start_debug_stream(self) -> None:
        self.debug_http_server = ThreadingHTTPServer((self.args.debug_stream_host, self.args.debug_stream_port), GestureDebugStreamHandler)
        self.debug_http_server.controller = self  # type: ignore[attr-defined]
        threading.Thread(target=self.debug_http_server.serve_forever, daemon=True).start()
        print(
            "gesture debug stream: http://%s:%s/"
            % (self.args.debug_stream_host, self.args.debug_stream_port)
        )

    def on_camera(self, message: dict[str, Any]) -> None:
        frame = decode_compressed_image(message)
        if frame is None:
            self.publish_status("none", 0.0, "decode_failed")
            return
        self.process_frame(frame)

    def camera_url_loop(self) -> None:
        retry_delay_sec = 1.0
        while self.running:
            capture = cv2.VideoCapture(self.args.camera_url)
            try:
                capture.set(cv2.CAP_PROP_BUFFERSIZE, 1)
            except Exception:
                pass
            if not capture.isOpened():
                self.publish_status("none", 0.0, "camera_url_open_failed")
                time.sleep(retry_delay_sec)
                continue
            while self.running:
                ok, frame = capture.read()
                if not ok or frame is None:
                    self.publish_status("none", 0.0, "camera_url_read_failed")
                    break
                self.process_frame(frame)
            capture.release()
            if self.running:
                time.sleep(retry_delay_sec)

    def process_frame(self, frame: np.ndarray) -> None:
        now = time.monotonic()
        if now - self.last_frame_at < 1.0 / self.args.max_fps:
            return
        self.last_frame_at = now
        if self.args.mirror_input:
            frame = cv2.flip(frame, 1)
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        result = self.mp_hands.process(rgb)
        if not result.multi_hand_landmarks:
            self.last_label = "none"
            self.publish_status("none", 0.0, "no_hand")
            self.publish_stop("no_hand")
            self.show_debug_frame(frame, None, None, "none", 0.0, "no_hand")
            return

        landmarks = result.multi_hand_landmarks[0].landmark
        if not self.hand_inside_roi(landmarks, frame.shape):
            self.last_label = "outside_roi"
            skeleton = render_skeleton(landmarks)
            self.publish_status("outside_roi", 0.0, "outside_roi")
            self.publish_stop("outside_roi")
            self.show_debug_frame(frame, result.multi_hand_landmarks[0], skeleton, "outside_roi", 0.0, "outside_roi")
            return

        skeleton = render_skeleton(landmarks)
        label, confidence = self.classify(skeleton)
        self.last_label = label
        stable = self.state.observe(label, now)
        state = "stable" if stable else "tracking"
        self.publish_status(label, confidence, state)
        self.show_debug_frame(frame, result.multi_hand_landmarks[0], skeleton, label, confidence, state)

        if not stable:
            return

        if label in ("forward", "backward", "left", "right", "stop"):
            self.publish_motion(label, confidence)
        elif label in ("grasp", "release", "autonomous"):
            # Keep manipulation/mode labels as telemetry for now. Route them through backend later.
            if self.args.stop_on_discrete:
                self.publish_stop(f"discrete_{label}")
            else:
                print(f"discrete label={label} conf={confidence:.3f}")

    def hand_inside_roi(self, landmarks: list[Any], frame_shape: tuple[int, ...]) -> bool:
        height, width = frame_shape[:2]
        roi_size = min(width, height) * self.args.debug_roi_ratio
        roi_x1 = (width - roi_size) / 2.0
        roi_y1 = (height - roi_size) / 2.0
        roi_x2 = roi_x1 + roi_size
        roi_y2 = roi_y1 + roi_size
        xs = [landmark.x * width for landmark in landmarks]
        ys = [landmark.y * height for landmark in landmarks]
        center_x = sum(xs) / float(len(xs))
        center_y = sum(ys) / float(len(ys))
        return roi_x1 <= center_x <= roi_x2 and roi_y1 <= center_y <= roi_y2

    def show_debug_frame(
        self,
        frame: np.ndarray,
        hand_landmarks: Any | None,
        skeleton: np.ndarray | None,
        label: str,
        confidence: float,
        state: str,
    ) -> None:
        if not self.args.debug_window and self.args.debug_stream_port <= 0 and self.debug_image_topic is None:
            return

        view = frame.copy()
        height, width = view.shape[:2]
        roi_size = int(min(width, height) * self.args.debug_roi_ratio)
        roi_x1 = max(0, (width - roi_size) // 2)
        roi_y1 = max(0, (height - roi_size) // 2)
        roi_x2 = min(width - 1, roi_x1 + roi_size)
        roi_y2 = min(height - 1, roi_y1 + roi_size)

        cv2.rectangle(view, (roi_x1, roi_y1), (roi_x2, roi_y2), (0, 220, 255), 2)
        cv2.putText(
            view,
            "gesture ROI",
            (roi_x1, max(24, roi_y1 - 8)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (0, 220, 255),
            2,
            cv2.LINE_AA,
        )

        if hand_landmarks is not None:
            self.mp_draw.draw_landmarks(
                view,
                hand_landmarks,
                mp.solutions.hands.HAND_CONNECTIONS,
                self.mp_draw_styles.get_default_hand_landmarks_style(),
                self.mp_draw_styles.get_default_hand_connections_style(),
            )

        status_color = (40, 220, 40) if state == "stable" else (0, 190, 255)
        cv2.rectangle(view, (0, 0), (width, 72), (0, 0, 0), -1)
        cv2.putText(
            view,
            "label={} conf={:.2f} state={} control={}".format(
                label,
                confidence,
                state,
                "ON" if not self.args.dry_run else "DRY",
            ),
            (12, 46),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.75,
            status_color,
            2,
            cv2.LINE_AA,
        )

        if skeleton is not None:
            preview_size = max(112, int(height * 0.28))
            preview = cv2.resize(skeleton, (preview_size, preview_size), interpolation=cv2.INTER_NEAREST)
            px1 = width - preview_size - 12
            py1 = height - preview_size - 12
            view[py1 : py1 + preview_size, px1 : px1 + preview_size] = preview
            cv2.rectangle(view, (px1, py1), (px1 + preview_size, py1 + preview_size), (255, 255, 255), 1)
            cv2.putText(
                view,
                "CNN 224x224",
                (px1, max(24, py1 - 8)),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.55,
                (255, 255, 255),
                1,
                cv2.LINE_AA,
            )

        if self.args.debug_stream_port > 0:
            stream_view = view
            if self.args.debug_stream_width > 0 and view.shape[1] > self.args.debug_stream_width:
                stream_height = int(view.shape[0] * (self.args.debug_stream_width / float(view.shape[1])))
                stream_view = cv2.resize(
                    view,
                    (self.args.debug_stream_width, stream_height),
                    interpolation=cv2.INTER_AREA,
                )
            ok, encoded = cv2.imencode(".jpg", stream_view, [int(cv2.IMWRITE_JPEG_QUALITY), self.args.debug_jpeg_quality])
            if ok:
                with self.debug_frame_condition:
                    self.debug_jpeg = encoded.tobytes()
                    self.debug_frame_id += 1
                    self.debug_frame_condition.notify_all()

        self.publish_debug_image(view)

        if self.args.debug_window:
            cv2.imshow(DEBUG_WINDOW_NAME, view)
            key = cv2.waitKey(1) & 0xFF
            if key in (ord("q"), 27):
                self.running = False

    def publish_debug_image(self, view: np.ndarray) -> None:
        if self.debug_image_topic is None:
            return
        debug_view = view
        if self.args.debug_image_width > 0 and view.shape[1] > self.args.debug_image_width:
            debug_height = int(view.shape[0] * (self.args.debug_image_width / float(view.shape[1])))
            debug_view = cv2.resize(
                view,
                (self.args.debug_image_width, debug_height),
                interpolation=cv2.INTER_AREA,
            )
        ok, encoded = cv2.imencode(".jpg", debug_view, [int(cv2.IMWRITE_JPEG_QUALITY), self.args.debug_jpeg_quality])
        if not ok:
            return
        try:
            self.debug_image_topic.publish(
                roslibpy.Message(
                    {
                        "header": {"stamp": {"secs": 0, "nsecs": 0}, "frame_id": "gesture_camera2_debug"},
                        "format": "jpeg",
                        "data": base64.b64encode(encoded.tobytes()).decode("ascii"),
                    }
                )
            )
        except Exception:
            pass

    def classify(self, skeleton: np.ndarray) -> tuple[str, float]:
        outputs = self.session.run([self.output_name], {self.input_name: image_to_bchw(skeleton)})[0][0]
        scores = outputs.astype(np.float32)
        if not (scores.min() >= 0 and scores.max() <= 1.0001 and abs(float(scores.sum()) - 1.0) < 0.05):
            scores = softmax(scores)
        index = int(np.argmax(scores))
        label = self.labels[index] if index < len(self.labels) else "unknown"
        confidence = float(scores[index])
        threshold = self.args.turn_confidence if label in ("left", "right") else self.args.confidence
        if confidence < threshold:
            return "unknown", confidence
        return label, confidence

    def publish_motion(self, label: str, confidence: float) -> None:
        if label == "forward":
            linear_x, angular_z = self.args.linear_max, 0.0
        elif label == "backward":
            linear_x, angular_z = -self.args.linear_back_max, 0.0
        elif label == "left":
            linear_x, angular_z = 0.0, self.args.angular_max
        elif label == "right":
            linear_x, angular_z = 0.0, -self.args.angular_max
        else:
            linear_x, angular_z = 0.0, 0.0

        if label == "stop":
            self.publish_stop("gesture_stop")
            return

        self.last_cmd_at = time.monotonic()
        with self.lock:
            self.target_linear_x = linear_x
            self.target_angular_z = angular_z
            self.target_updated_at = self.last_cmd_at
        print(f"cmd label={label} conf={confidence:.3f} linear_x={linear_x:.3f} angular_z={angular_z:.3f}")

    def publish_twist(self, linear_x: float, angular_z: float) -> None:
        if self.args.dry_run:
            return
        self.cmd_topic.publish(
            roslibpy.Message(
                {
                    "linear": {"x": float(linear_x), "y": 0.0, "z": 0.0},
                    "angular": {"x": 0.0, "y": 0.0, "z": float(angular_z)},
                }
            )
        )

    def publish_stop(self, reason: str) -> None:
        with self.lock:
            self.target_linear_x = 0.0
            self.target_angular_z = 0.0
            self.actual_linear_x = 0.0
            self.actual_angular_z = 0.0
            self.target_updated_at = time.monotonic()
        self.publish_twist(0.0, 0.0)
        if reason not in ("no_hand",):
            print(f"stop reason={reason} label={self.last_label}")

    def publish_status(self, label: str, confidence: float, state: str) -> None:
        with self.lock:
            linear_x = self.target_linear_x
            angular_z = self.target_angular_z
            actual_linear_x = self.actual_linear_x
            actual_angular_z = self.actual_angular_z
        payload = {
            "label": label,
            "confidence": confidence,
            "state": state,
            "dry_run": self.args.dry_run,
            "cmd_vel_topic": self.args.cmd_vel_topic,
            "target_linear_x": linear_x,
            "target_angular_z": angular_z,
            "actual_linear_x": actual_linear_x,
            "actual_angular_z": actual_angular_z,
            "updated_at": time.time(),
        }
        with self.lock:
            self.latest_status = dict(payload)
        try:
            self.status_topic.publish(roslibpy.Message({"data": json.dumps(payload, sort_keys=True)}))
        except Exception:
            pass

    def watchdog_loop(self) -> None:
        while self.running:
            time.sleep(self.args.watchdog_period_ms / 1000.0)
            if time.monotonic() - self.last_frame_at > self.args.no_frame_timeout_ms / 1000.0:
                self.publish_stop("no_frame_timeout")

    def command_loop(self) -> None:
        period_sec = max(0.02, self.args.command_period_ms / 1000.0)
        hold_timeout_sec = max(period_sec, self.args.command_hold_timeout_ms / 1000.0)
        last_publish_at = time.monotonic()
        while self.running:
            time.sleep(period_sec)
            if self.args.dry_run:
                continue
            now = time.monotonic()
            dt = max(0.001, now - last_publish_at)
            last_publish_at = now
            with self.lock:
                target_linear_x = self.target_linear_x
                target_angular_z = self.target_angular_z
            if now - self.last_cmd_at > hold_timeout_sec:
                target_linear_x, target_angular_z = 0.0, 0.0
                with self.lock:
                    self.target_linear_x = 0.0
                    self.target_angular_z = 0.0
            linear_x, angular_z = self.smooth_velocity(target_linear_x, target_angular_z, dt)
            self.publish_twist(linear_x, angular_z)

    @staticmethod
    def limit_delta(current: float, target: float, max_delta: float) -> float:
        delta = target - current
        if delta > max_delta:
            return current + max_delta
        if delta < -max_delta:
            return current - max_delta
        return target

    def smooth_velocity(self, target_linear_x: float, target_angular_z: float, dt: float) -> tuple[float, float]:
        alpha = min(1.0, max(0.0, self.args.velocity_smoothing_alpha))
        with self.lock:
            ema_linear_x = alpha * target_linear_x + (1.0 - alpha) * self.actual_linear_x
            ema_angular_z = alpha * target_angular_z + (1.0 - alpha) * self.actual_angular_z
            linear_x = self.limit_delta(
                self.actual_linear_x,
                ema_linear_x,
                max(0.0, self.args.linear_accel_limit) * dt,
            )
            angular_z = self.limit_delta(
                self.actual_angular_z,
                ema_angular_z,
                max(0.0, self.args.angular_accel_limit) * dt,
            )
            if abs(linear_x) < self.args.velocity_epsilon:
                linear_x = 0.0
            if abs(angular_z) < self.args.velocity_epsilon:
                angular_z = 0.0
            self.actual_linear_x = linear_x
            self.actual_angular_z = angular_z
            return linear_x, angular_z


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--rosbridge-host", default="127.0.0.1")
    parser.add_argument("--rosbridge-port", type=int, default=9090)
    parser.add_argument("--camera-url", default="")
    parser.add_argument("--camera-topic", default="/camera_02/rgb/image_raw/compressed")
    parser.add_argument("--cmd-vel-topic", default="/cmd_vel_mux/input/teleop")
    parser.add_argument("--status-topic", default="/gesture/status")
    parser.add_argument("--debug-image-topic", default="")
    parser.add_argument("--debug-image-width", type=int, default=480)
    parser.add_argument("--camera-throttle-ms", type=int, default=0)
    parser.add_argument("--model", default=str(Path.home() / "robot/models/gesture_cnn/best.onnx"))
    parser.add_argument("--labels", default=str(Path.home() / "robot/models/gesture_cnn/labels.json"))
    parser.add_argument("--max-fps", type=float, default=8.0)
    parser.add_argument("--confidence", type=float, default=0.55)
    parser.add_argument("--turn-confidence", type=float, default=0.65)
    parser.add_argument("--stable-ms", type=int, default=250)
    parser.add_argument("--cooldown-ms", type=int, default=250)
    parser.add_argument("--min-stable-frames", type=int, default=3)
    parser.add_argument("--linear-max", type=float, default=0.10)
    parser.add_argument("--linear-back-max", type=float, default=0.06)
    parser.add_argument("--angular-max", type=float, default=0.28)
    parser.add_argument("--hand-detection-confidence", type=float, default=0.35)
    parser.add_argument("--hand-tracking-confidence", type=float, default=0.35)
    parser.add_argument("--mirror-input", action=argparse.BooleanOptionalAction, default=True)
    parser.add_argument("--debug-window", action="store_true")
    parser.add_argument("--debug-window-width", type=int, default=960)
    parser.add_argument("--debug-window-height", type=int, default=720)
    parser.add_argument("--debug-roi-ratio", type=float, default=0.72)
    parser.add_argument("--debug-stream-host", default="0.0.0.0")
    parser.add_argument("--debug-stream-port", type=int, default=0)
    parser.add_argument("--debug-stream-width", type=int, default=640)
    parser.add_argument("--debug-page-camera-url", default="")
    parser.add_argument("--debug-jpeg-quality", type=int, default=80)
    parser.add_argument("--watchdog-period-ms", type=int, default=50)
    parser.add_argument("--no-frame-timeout-ms", type=int, default=350)
    parser.add_argument("--command-period-ms", type=int, default=100)
    parser.add_argument("--command-hold-timeout-ms", type=int, default=450)
    parser.add_argument("--velocity-smoothing-alpha", type=float, default=0.45)
    parser.add_argument("--linear-accel-limit", type=float, default=0.20)
    parser.add_argument("--angular-accel-limit", type=float, default=0.90)
    parser.add_argument("--velocity-epsilon", type=float, default=0.005)
    parser.add_argument("--stop-on-discrete", action="store_true")
    parser.add_argument("--enable-control", action="store_true")
    args = parser.parse_args()
    args.dry_run = not args.enable_control
    return args


def main() -> None:
    controller = GestureCamera2Controller(parse_args())

    def handle_signal(_signum, _frame) -> None:
        controller.stop()

    signal.signal(signal.SIGINT, handle_signal)
    signal.signal(signal.SIGTERM, handle_signal)
    controller.start()


if __name__ == "__main__":
    main()

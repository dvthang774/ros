#!/usr/bin/env python
import json
import math
import os
import threading
import time

import rospy
try:
    import cv2
except ImportError:
    cv2 = None
try:
    import numpy as np
except ImportError:
    np = None
from sensor_msgs.msg import CompressedImage
from std_msgs.msg import String


class ObjectLocalizer(object):
    def __init__(self):
        self.command_topic = rospy.get_param("~command_topic", "/vision_cmd")
        self.status_topic = rospy.get_param("~status_topic", "/vision_status")
        self.target_pose_topic = rospy.get_param("~target_pose_topic", "/vision/target_pose")
        self.mock_enabled = rospy.get_param("~mock_enabled", True)
        self.mock_response_delay_sec = float(rospy.get_param("~mock_response_delay_sec", 1.0))
        self.default_frame_id = rospy.get_param("~default_frame_id", "base_link")
        self.default_target_object = rospy.get_param("~default_target_object", "ball")
        self.camera_topic = rospy.get_param("~camera_topic", "/camera_02/rgb/image_raw/compressed")
        self.detector_mode = rospy.get_param("~detector_mode", "color")
        self.assumed_target_width_m = float(rospy.get_param("~assumed_target_width_m", 0.20))
        self.min_contour_area_px = float(rospy.get_param("~min_contour_area_px", 1200.0))
        self.camera_horizontal_fov_deg = float(rospy.get_param("~camera_horizontal_fov_deg", 60.0))
        self.camera_forward_offset_m = float(rospy.get_param("~camera_forward_offset_m", 0.0))
        self.camera_lateral_offset_m = float(rospy.get_param("~camera_lateral_offset_m", 0.0))
        self.camera_vertical_offset_m = float(rospy.get_param("~camera_vertical_offset_m", 0.70))
        self.target_hold_timeout_sec = float(rospy.get_param("~target_hold_timeout_sec", 0.8))
        self.require_target_in_roi = rospy.get_param("~require_target_in_roi", False)
        self.show_debug_window = rospy.get_param("~show_debug_window", False)
        self.debug_window_name = rospy.get_param("~debug_window_name", "object_localizer")
        self.roi_center_x_ratio = float(rospy.get_param("~roi_center_x_ratio", 0.5))
        self.roi_center_y_ratio = float(rospy.get_param("~roi_center_y_ratio", 0.5))
        self.roi_width_ratio = float(rospy.get_param("~roi_width_ratio", 0.30))
        self.roi_height_ratio = float(rospy.get_param("~roi_height_ratio", 0.30))
        self.mock_follow_publish_rate_hz = float(rospy.get_param("~mock_follow_publish_rate_hz", 5.0))
        self.mock_follow_distance_m = float(rospy.get_param("~mock_follow_distance_m", 1.1))
        self.mock_follow_lateral_amplitude_m = float(rospy.get_param("~mock_follow_lateral_amplitude_m", 0.18))
        self.mock_follow_vertical_z_m = float(rospy.get_param("~mock_follow_vertical_z_m", 0.74))

        self._stream_lock = threading.Lock()
        self._stream_cancel_events = {}
        self._image_lock = threading.Lock()
        self._latest_image = None
        self._latest_image_stamp = 0.0
        self._last_detection_lock = threading.Lock()
        self._last_detection = None
        self._last_detection_at = 0.0
        self._last_debug_message = None
        self._window_initialized = False
        self._window_disabled_reason = None

        self.status_pub = rospy.Publisher(self.status_topic, String, queue_size=20)
        self.target_pose_pub = rospy.Publisher(self.target_pose_topic, String, queue_size=20)
        self.command_sub = rospy.Subscriber(self.command_topic, String, self._on_command, queue_size=20)
        self.image_sub = rospy.Subscriber(self.camera_topic, CompressedImage, self._on_image, queue_size=1)
        rospy.on_shutdown(self._shutdown_debug_window)

        if self.show_debug_window and not os.environ.get("DISPLAY"):
            self.show_debug_window = False
            self._window_disabled_reason = "missing_display"
            rospy.logwarn("object_localizer: debug window disabled because DISPLAY is not set")

        rospy.loginfo(
            "object_localizer ready: command_topic=%s status_topic=%s target_pose_topic=%s mock_enabled=%s camera_topic=%s detector_mode=%s",
            self.command_topic,
            self.status_topic,
            self.target_pose_topic,
            self.mock_enabled,
            self.camera_topic,
            self.detector_mode,
        )

    def _on_command(self, message):
        try:
            payload = json.loads(message.data)
        except ValueError:
            self._publish_status(None, "failed", "Invalid JSON vision command")
            return

        intent = payload.get("intent")
        parameters = payload.get("parameters", {})
        command_id = payload.get("command_id")
        target_object = (
            parameters.get("target_object")
            or payload.get("target_object")
            or self.default_target_object
        )

        if not command_id:
            self._publish_status(None, "failed", "Missing command_id")
            return

        if intent in ("stop_follow", "cancel_task", "stop_robot"):
            self._cancel_stream(None)
            self._publish_status(command_id, "cancelled", "Vision follow cancelled")
            return

        if intent == "follow_object" or parameters.get("stream_target_pose"):
            self._start_stream(command_id, target_object, parameters)
            return

        worker = threading.Thread(
            target=self._process_command,
            args=(command_id, target_object, parameters),
        )
        worker.daemon = True
        worker.start()

    def _process_command(self, command_id, target_object, parameters):
        self._publish_status(command_id, "running", "Searching for %s" % target_object)

        if not self.mock_enabled:
            detection = self._detect_target_once(target_object, parameters)
            if detection is None:
                self._publish_status(command_id, "failed", "Target not found in current frame")
                return
            self.target_pose_pub.publish(String(data=json.dumps(detection)))
            self._publish_status(command_id, "succeeded", "Object localized from camera")
            return

        rospy.sleep(self.mock_response_delay_sec)

        target_pose = {
            "command_id": command_id,
            "target_object": target_object,
            "frame_id": self.default_frame_id,
            "position": {
                "x": 0.52,
                "y": -0.08,
                "z": 0.74,
            },
            "confidence": 0.84,
            "updated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        }
        self.target_pose_pub.publish(String(data=json.dumps(target_pose)))
        self._publish_status(command_id, "succeeded", "Object localized")

    def _start_stream(self, command_id, target_object, parameters):
        self._cancel_stream(None)
        cancel_event = threading.Event()
        with self._stream_lock:
            self._stream_cancel_events[command_id] = cancel_event
        worker = threading.Thread(
            target=self._stream_target_pose,
            args=(command_id, target_object, parameters, cancel_event),
        )
        worker.daemon = True
        worker.start()

    def _stream_target_pose(self, command_id, target_object, parameters, cancel_event):
        self._publish_status(command_id, "running", "Streaming target pose for follow")
        sleep_sec = 1.0 / max(self.mock_follow_publish_rate_hz, 1.0)
        start_time = time.time()

        while not rospy.is_shutdown() and not cancel_event.is_set():
            if self.mock_enabled:
                elapsed = time.time() - start_time
                target_pose = {
                    "command_id": command_id,
                    "target_object": target_object,
                    "frame_id": self.default_frame_id,
                    "position": {
                        "x": self.mock_follow_distance_m + 0.12 * math.sin(elapsed * 0.6),
                        "y": self.mock_follow_lateral_amplitude_m * math.sin(elapsed * 0.9),
                        "z": self.mock_follow_vertical_z_m,
                    },
                    "confidence": 0.9,
                    "updated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                }
            else:
                target_pose = self._detect_target_once(target_object, parameters)
                if target_pose is None:
                    held_target_pose = self._get_recent_detection()
                    if held_target_pose is not None:
                        held_target_pose["command_id"] = command_id
                        held_target_pose["updated_at"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
                        self.target_pose_pub.publish(String(data=json.dumps(held_target_pose)))
                        self._publish_debug_status(
                            command_id,
                            "running",
                            "Target temporarily occluded; reusing recent detection",
                        )
                        rospy.sleep(sleep_sec)
                        continue
                    self._publish_debug_status(command_id, "running", "Target not visible in current frame")
                    rospy.sleep(sleep_sec)
                    continue
                target_pose["command_id"] = command_id
            self.target_pose_pub.publish(String(data=json.dumps(target_pose)))
            self._store_detection(target_pose)
            rospy.sleep(sleep_sec)

        self._publish_status(command_id, "cancelled", "Stopped streaming target pose")
        with self._stream_lock:
            self._stream_cancel_events.pop(command_id, None)

    def _cancel_stream(self, command_id):
        with self._stream_lock:
            if command_id is not None:
                cancel_event = self._stream_cancel_events.pop(command_id, None)
                if cancel_event is not None:
                    cancel_event.set()
                return
            events = list(self._stream_cancel_events.values())
            self._stream_cancel_events = {}
        for cancel_event in events:
            cancel_event.set()

    def _on_image(self, message):
        if cv2 is None or np is None:
            return
        try:
            buffer_array = np.frombuffer(message.data, dtype=np.uint8)
            image = cv2.imdecode(buffer_array, cv2.IMREAD_COLOR)
        except Exception:
            return
        if image is None:
            return
        if self.show_debug_window:
            self._render_debug_window(image, None, "waiting")
        with self._image_lock:
            self._latest_image = image
            self._latest_image_stamp = time.time()

    def _detect_target_once(self, target_object, parameters):
        if cv2 is None or np is None:
            rospy.logwarn_throttle(5.0, "object_localizer: cv2/numpy unavailable for real detection")
            return None

        with self._image_lock:
            image = None if self._latest_image is None else self._latest_image.copy()
            image_stamp = self._latest_image_stamp

        if image is None:
            rospy.logwarn_throttle(5.0, "object_localizer: waiting for camera image on %s", self.camera_topic)
            self._remember_debug_message("waiting_for_image")
            return None
        if time.time() - image_stamp > 1.5:
            rospy.logwarn_throttle(5.0, "object_localizer: latest camera frame is stale")
            self._remember_debug_message("stale_image")
            return None

        detection = self._detect_color_target(image, target_object, parameters)
        if detection is None:
            return None
        return detection

    def _detect_color_target(self, image, target_object, parameters):
        roi = self._build_roi(image)
        hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
        color_hint = parameters.get("target_color")
        profile = self._resolve_target_profile(target_object, color_hint)

        if profile["color"] == "yellow":
            mask = cv2.inRange(hsv, np.array([18, 80, 80]), np.array([40, 255, 255]))
        elif profile["color"] == "red":
            mask1 = cv2.inRange(hsv, np.array([0, 90, 70]), np.array([12, 255, 255]))
            mask2 = cv2.inRange(hsv, np.array([165, 90, 70]), np.array([179, 255, 255]))
            mask = cv2.bitwise_or(mask1, mask2)
        else:
            self._remember_debug_message("unsupported_color_profile")
            return None

        kernel = np.ones((5, 5), np.uint8)
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)

        if cv2.countNonZero(mask) == 0:
            self._remember_debug_message("no_%s_mask" % profile["color"])
            self._render_debug_window(image, None, "mask_empty", roi)
            return None

        contours_info = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        contours = contours_info[0] if len(contours_info) == 2 else contours_info[1]
        if not contours:
            self._remember_debug_message("no_contours_found")
            self._render_debug_window(image, None, "no_contours", roi)
            return None

        best = None
        for contour in contours:
            area = cv2.contourArea(contour)
            if area < self.min_contour_area_px:
                self._remember_debug_message("contour_too_small")
                continue
            x, y, w, h = cv2.boundingRect(contour)
            if w <= 0 or h <= 0:
                continue
            aspect_ratio = float(w) / float(h)
            shape_score = self._shape_score(profile["shape"], aspect_ratio)
            area_score = min(area / 5000.0, 3.0)
            score = shape_score + area_score
            candidate = {
                "bbox": {
                    "x": int(x),
                    "y": int(y),
                    "w": int(w),
                    "h": int(h),
                    "cx": int(x + (w / 2.0)),
                    "cy": int(y + (h / 2.0)),
                },
                "area": float(area),
                "score": float(score),
            }
            if best is None or candidate["score"] > best["score"]:
                best = candidate

        if best is None:
            self._remember_debug_message("all_contours_rejected")
            self._render_debug_window(image, None, "all_rejected", roi)
            return None

        image_height, image_width = image.shape[:2]
        bbox = best["bbox"]
        target_in_roi = self._bbox_center_in_roi(bbox, roi)
        normalized_x = ((float(bbox["cx"]) / float(image_width)) - 0.5) * 2.0
        heading_rad = normalized_x * math.radians(self.camera_horizontal_fov_deg * 0.5)
        estimated_distance_m = max(
            0.25,
            (self.assumed_target_width_m * float(image_width)) / max(float(bbox["w"]) * 2.0, 1.0),
        )
        lateral_m = math.tan(heading_rad) * estimated_distance_m
        confidence = min(0.99, max(0.35, best["score"] / 4.0))

        detection = {
            "target_object": target_object,
            "frame_id": self.default_frame_id,
            "position": {
                "x": estimated_distance_m + self.camera_forward_offset_m,
                "y": lateral_m + self.camera_lateral_offset_m,
                "z": self.camera_vertical_offset_m,
            },
            "bbox": {
                "cx": bbox["cx"],
                "cy": bbox["cy"],
                "w": bbox["w"],
                "h": bbox["h"],
            },
            "confidence": confidence,
            "debug": {
                "detected_color": profile["color"],
                "detected_shape": profile["shape"],
                "contour_area_px": best["area"],
                "aspect_ratio": float(bbox["w"]) / float(max(bbox["h"], 1)),
                "estimated_heading_rad": heading_rad,
                "target_in_roi": target_in_roi,
                "roi": roi,
            },
            "updated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        }
        if self.require_target_in_roi and not target_in_roi:
            self._clear_recent_detection()
            self._remember_debug_message("target_outside_roi")
            self._render_debug_window(image, detection, "outside_roi", roi)
            return None
        self._remember_debug_message("target_detected")
        self._render_debug_window(image, detection, "tracking", roi)
        return detection

    def _build_roi(self, image):
        image_height, image_width = image.shape[:2]
        roi_width = max(20, int(image_width * max(0.05, min(self.roi_width_ratio, 1.0))))
        roi_height = max(20, int(image_height * max(0.05, min(self.roi_height_ratio, 1.0))))
        center_x = int(image_width * max(0.0, min(self.roi_center_x_ratio, 1.0)))
        center_y = int(image_height * max(0.0, min(self.roi_center_y_ratio, 1.0)))
        x1 = max(0, center_x - (roi_width // 2))
        y1 = max(0, center_y - (roi_height // 2))
        x2 = min(image_width - 1, x1 + roi_width)
        y2 = min(image_height - 1, y1 + roi_height)
        return {
            "x1": int(x1),
            "y1": int(y1),
            "x2": int(x2),
            "y2": int(y2),
            "center_x": int((x1 + x2) / 2.0),
            "center_y": int((y1 + y2) / 2.0),
        }

    def _bbox_center_in_roi(self, bbox, roi):
        return (
            roi["x1"] <= bbox["cx"] <= roi["x2"]
            and roi["y1"] <= bbox["cy"] <= roi["y2"]
        )

    def _render_debug_window(self, image, detection, state, roi=None):
        if not self.show_debug_window or cv2 is None:
            return

        frame = image.copy()
        roi = roi or self._build_roi(frame)
        roi_color = (0, 165, 255)
        bbox_color = (0, 220, 0)
        status_color = (255, 255, 255)

        cv2.rectangle(frame, (roi["x1"], roi["y1"]), (roi["x2"], roi["y2"]), roi_color, 2)
        cv2.putText(
            frame,
            "FOLLOW ROI",
            (roi["x1"], max(24, roi["y1"] - 10)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            roi_color,
            2,
        )

        if detection is not None:
            bbox = detection["bbox"]
            in_roi = detection.get("debug", {}).get("target_in_roi", False)
            if self.require_target_in_roi and not in_roi:
                bbox_color = (0, 0, 255)
                status_color = (0, 0, 255)
            cv2.rectangle(
                frame,
                (bbox["cx"] - (bbox["w"] // 2), bbox["cy"] - (bbox["h"] // 2)),
                (bbox["cx"] + (bbox["w"] // 2), bbox["cy"] + (bbox["h"] // 2)),
                bbox_color,
                2,
            )
            cv2.circle(frame, (bbox["cx"], bbox["cy"]), 4, bbox_color, -1)
            label = "%s %.2f" % (detection.get("target_object", "target"), detection.get("confidence", 0.0))
            cv2.putText(
                frame,
                label,
                (max(8, bbox["cx"] - 50), max(24, bbox["cy"] - 12)),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                bbox_color,
                2,
            )

        overlay_text = "state=%s roi_required=%s" % (state, str(self.require_target_in_roi).lower())
        cv2.putText(frame, overlay_text, (12, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.7, status_color, 2)

        if detection is not None:
            position = detection.get("position", {})
            metric_text = "x=%.2f y=%.2f" % (position.get("x", 0.0), position.get("y", 0.0))
            cv2.putText(frame, metric_text, (12, 56), cv2.FONT_HERSHEY_SIMPLEX, 0.7, status_color, 2)

        try:
            if not self._window_initialized:
                cv2.namedWindow(self.debug_window_name, cv2.WINDOW_NORMAL)
                self._window_initialized = True
            cv2.imshow(self.debug_window_name, frame)
            cv2.waitKey(1)
        except Exception as exc:
            self.show_debug_window = False
            self._window_disabled_reason = "window_runtime_error"
            rospy.logwarn("object_localizer: disabling debug window after OpenCV GUI error: %s", exc)

    def _shutdown_debug_window(self):
        if not self.show_debug_window or cv2 is None or not self._window_initialized:
            return
        try:
            cv2.destroyWindow(self.debug_window_name)
        except Exception:
            pass

    def _resolve_target_profile(self, target_object, color_hint):
        object_text = (target_object or "").strip().lower()
        color_text = (color_hint or "").strip().lower()

        if "ball" in object_text or "bong" in object_text:
            if color_text in ("red", "do"):
                return {"color": "red", "shape": "circle"}
            return {"color": "yellow", "shape": "circle"}
        if "yellow_box" in object_text or "box_vang" in object_text or "hop" in object_text:
            return {"color": "yellow", "shape": "square"}
        if "red_flag" in object_text or "co_do" in object_text or "flag" in object_text or "co" in object_text:
            return {"color": "red", "shape": "flag"}
        if color_text in ("yellow", "vang"):
            return {"color": "yellow", "shape": "square"}
        if color_text in ("red", "do"):
            return {"color": "red", "shape": "flag"}
        return {"color": "yellow", "shape": "square"}

    def _shape_score(self, shape, aspect_ratio):
        if shape in ("square", "circle"):
            return max(0.0, 1.6 - abs(aspect_ratio - 1.0) * 2.0)
        if shape == "flag":
            if aspect_ratio >= 0.8:
                return 1.4
            return max(0.0, 1.0 - abs(aspect_ratio - 0.6) * 1.5)
        return 1.0

    def _store_detection(self, detection):
        with self._last_detection_lock:
            self._last_detection = dict(detection)
            self._last_detection_at = time.time()

    def _get_recent_detection(self):
        with self._last_detection_lock:
            if self._last_detection is None:
                return None
            if time.time() - self._last_detection_at > self.target_hold_timeout_sec:
                return None
            return dict(self._last_detection)

    def _clear_recent_detection(self):
        with self._last_detection_lock:
            self._last_detection = None
            self._last_detection_at = 0.0

    def _remember_debug_message(self, message):
        self._last_debug_message = message

    def _publish_debug_status(self, command_id, state, message):
        debug_message = message
        if self._last_debug_message:
            debug_message = "%s [%s]" % (message, self._last_debug_message)
        self._publish_status(command_id, state, debug_message)

    def _publish_status(self, command_id, state, message):
        payload = {
            "command_id": command_id,
            "state": state,
            "message": message,
            "updated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        }
        self.status_pub.publish(String(data=json.dumps(payload)))


def main():
    rospy.init_node("object_localizer")
    ObjectLocalizer()
    rospy.spin()


if __name__ == "__main__":
    main()

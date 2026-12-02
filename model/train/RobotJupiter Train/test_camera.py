import cv2
import mediapipe as mp
import numpy as np
from pathlib import Path
from ultralytics import YOLO

# ============================================================
# CONFIGURATION
# ============================================================
SCRIPT_DIR = Path(__file__).resolve().parents[2]
MODEL_PATH = SCRIPT_DIR / "yolo26n_cls_8_gestures" / "weights" / "best.pt"

# Fallback for running from a different checkout layout.
if not MODEL_PATH.exists():
    MODEL_PATH = Path.cwd() / "model" / "yolo26n_cls_8_gestures" / "weights" / "best.pt"
IMAGE_SIZE = 224
MIN_DETECTION_CONFIDENCE = 0.5
MIN_TRACKING_CONFIDENCE = 0.5


def normalize_landmarks(hand_landmarks):
    points = np.array(
        [[lm.x, lm.y, lm.z] for lm in hand_landmarks.landmark],
        dtype=np.float32
    )

    wrist = points[0].copy()
    points -= wrist

    distances = np.linalg.norm(points[:, :2], axis=1)
    scale = np.max(distances)

    if scale > 1e-6:
        points /= scale

    return points


def draw_normalized_skeleton(points, image_size=224):
    canvas = np.zeros((image_size, image_size, 3), dtype=np.uint8)
    center_x, center_y = image_size // 2, image_size // 2
    drawing_scale = image_size * 0.35

    mp_hands = mp.solutions.hands
    pixel_points = []

    # Chuyển đổi tọa độ chuẩn hóa sang tọa độ pixel
    for x, y, z in points:
        px = int(center_x + x * drawing_scale)
        py = int(center_y + y * drawing_scale)

        px = max(0, min(image_size - 1, px))
        py = max(0, min(image_size - 1, py))

        pixel_points.append((px, py))

    # Vẽ các đường nối khớp
    for start_idx, end_idx in mp_hands.HAND_CONNECTIONS:
        cv2.line(
            canvas, pixel_points[start_idx], pixel_points[end_idx],
            (255, 255, 255), 2, cv2.LINE_AA
        )

    # Vẽ 21 điểm khớp
    for point in pixel_points:
        cv2.circle(canvas, point, 3, (255, 255, 255), -1, cv2.LINE_AA)

    return canvas


def main():
    # Kiểm tra model YOLO
    if not MODEL_PATH.exists():
        raise FileNotFoundError(f"Không tìm thấy model:\n{MODEL_PATH}\nHãy chạy train_yolo.py trước.")

    print("=" * 60)
    print("JUPITER GESTURE REAL-TIME TEST")
    print("=" * 60)
    print(f"Loading model:\n{MODEL_PATH}")

    model = YOLO(str(MODEL_PATH))
    print(f"Classes: {model.names}")

    # Khởi tạo MediaPipe
    mp_hands = mp.solutions.hands
    mp_draw = mp.solutions.drawing_utils

    # Mở Camera
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        raise RuntimeError("Không thể mở webcam.")

    print("\nCamera đã mở.\nĐưa tay trước camera.\nQ = thoát")

    with mp_hands.Hands(
            static_image_mode=False,
            max_num_hands=1,
            min_detection_confidence=MIN_DETECTION_CONFIDENCE,
            min_tracking_confidence=MIN_TRACKING_CONFIDENCE
    ) as hands:

        while True:
            ret, frame = cap.read()
            if not ret:
                print("Không đọc được camera.")
                break

            # Lật ảnh để có hiệu ứng gương
            frame = cv2.flip(frame, 1)
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            results = hands.process(rgb)

            # Khung xương mặc định (trống) khi không phát hiện tay
            skeleton = np.zeros((IMAGE_SIZE, IMAGE_SIZE, 3), dtype=np.uint8)
            predicted_class = "No hand"
            confidence = 0.0

            # Xử lý khi phát hiện bàn tay
            if results.multi_hand_landmarks:
                hand_landmarks = results.multi_hand_landmarks[0]

                # Vẽ skeleton lên frame thực tế
                mp_draw.draw_landmarks(frame, hand_landmarks, mp_hands.HAND_CONNECTIONS)

                # Chuẩn hóa và tạo ảnh skeleton cho YOLO
                normalized = normalize_landmarks(hand_landmarks)
                skeleton = draw_normalized_skeleton(normalized, IMAGE_SIZE)

                # Dự đoán bằng YOLO
                prediction = model.predict(source=skeleton, imgsz=IMAGE_SIZE, verbose=False)[0]

                if prediction.probs is not None:
                    class_id = int(prediction.probs.top1)
                    confidence = float(prediction.probs.top1conf)
                    predicted_class = model.names[class_id]

            # Hiển thị kết quả lên màn hình
            display_text = "Prediction: No hand" if predicted_class == "No hand" else f"Prediction: {predicted_class} ({confidence * 100:.1f}%)"

            cv2.putText(frame, display_text, (10, 35), cv2.FONT_HERSHEY_SIMPLEX, 0.75, (0, 255, 0), 2, cv2.LINE_AA)
            cv2.putText(frame, "Q: quit", (10, 70), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1, cv2.LINE_AA)

            cv2.imshow("Camera - MediaPipe", frame)
            cv2.imshow("Skeleton - Model Input", skeleton)

            if cv2.waitKey(1) & 0xFF == ord("q"):
                break

    cap.release()
    cv2.destroyAllWindows()
    print("\nĐã kết thúc test.")


if __name__ == "__main__":
    main()

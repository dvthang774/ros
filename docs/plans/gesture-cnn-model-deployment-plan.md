# Gesture CNN Model Deployment Plan

## 1. Muc tieu

Trien khai model `yolo26n_cls_8_gestures` vao moi truong dieu khien robot Kobuki/Jupyter theo huong an toan:

`model checkpoint -> ONNX deploy artifact -> WebUI inference -> FastAPI policy gate -> ROS control`

Model hien tai:

- Source: `model/yolo26n_cls_8_gestures/weights/best.pt`
- Task: image classification
- Input: `224x224`
- Output: `1x8`
- Best top-1 accuracy: `94.375%`
- Best epoch: `54`

## 2. Class order bat buoc

Thu tu class nhung trong checkpoint `best.pt` la:

```text
0 autonomous
1 backward
2 forward
3 grasp
4 left
5 release
6 right
7 stop
```

Day la contract bat buoc khi decode output vector cua model. Khong duoc dung thu tu ghi tay khac nhu `forward, backward, left, right, stop, grasp, release, autonomous`, vi se lam sai mapping lenh robot.

## 3. Chien luoc deploy

### Huong chon cho MVP

Dung Browser-side inference:

```text
Operator webcam
  -> MediaPipe HandLandmarker
  -> Skeleton canvas 224x224
  -> ONNX Runtime Web
  -> Gesture state machine
  -> FastAPI policy gate
  -> rosbridge / ROS
```

Ly do:

- Khong gui video webcam operator qua network.
- Do tre inference thap.
- Backend van giu vai tro policy gate va watchdog.
- Phu hop voi yeu cau teleop do tre duoi 1 giay.

### Khong chon cho MVP

- Khong chay model truc tiep trong ROS Kinetic Python 2 node.
- Khong publish `/cmd_vel` truc tiep tu frontend.
- Khong dua output raw model vao robot khi chua qua debounce/watchdog.

## 4. Phase 0: Dong goi artifact va metadata

**Trang thai:** Done on `2026-09-29`.

### Muc tieu

Tao artifact co the load on dinh trong browser/backend.

### Cong viec

1. [x] Export `best.pt` sang ONNX.
2. [x] Tao metadata di kem:
   - `labels.json`
   - `model_meta.json`
3. [x] Ghi ro preprocessing:
   - canvas `224x224`
   - nen den
   - skeleton trang
   - RGB tensor
   - normalize theo runtime cua Ultralytics/ONNX pipeline
4. [x] Copy artifact vao backend static assets:
   - `backend/app/static/models/gesture/best.onnx`
   - `backend/app/static/models/gesture/labels.json`
   - `backend/app/static/models/gesture/model_meta.json`
5. [x] Them endpoint manifest:
   - `GET /api/gesture-model`

### Artifact de xuat

```text
model/yolo26n_cls_8_gestures/
  weights/
    best.pt
    best.onnx
  deploy/
    labels.json
    model_meta.json
```

### Lenh export

```bash
YOLO_CONFIG_DIR=.cache/ultralytics \
PYENV_VERSION=dcai_env \
yolo export \
  model=model/yolo26n_cls_8_gestures/weights/best.pt \
  format=onnx \
  imgsz=224 \
  opset=17 \
  simplify=True
```

### Ket qua da tao

```text
model/yolo26n_cls_8_gestures/weights/best.onnx
backend/app/static/models/gesture/best.onnx
backend/app/static/models/gesture/labels.json
backend/app/static/models/gesture/model_meta.json
```

ONNX export:

```text
opset: 17
input: images [1, 3, 224, 224]
output: output0 [1, 8]
onnx.checker: ok
```

### Runtime deployment

**Trang thai:** Done on `2026-09-29`.

Da sync model/backend vao container dang chay `ros-backend` va restart runtime.

Runtime URLs:

```text
GET http://localhost:8000/api/gesture-model
GET http://localhost:8000/static/models/gesture/best.onnx
GET http://localhost:8000/static/models/gesture/labels.json
GET http://localhost:8000/static/models/gesture/model_meta.json
```

Verification:

```text
/api/gesture-model -> HTTP 200
/static/models/gesture/best.onnx -> HTTP 200, content-length 6191783
```

Ghi chu van hanh: full Docker rebuild bi cham do image backend dang cai TensorFlow tu `requirements.txt`. Da dung hot deploy bang `docker cp` de dua model/code vao container hien tai. Khi co thoi gian nen toi uu Docker dependency de rebuild nhanh hon.

## 5. Phase 1: Offline validation

**Trang thai:** Partial.

### Muc tieu

Dam bao ONNX cho ket qua giong `best.pt` truoc khi noi vao robot.

### Cong viec

1. [x] Load/check `best.onnx` bang ONNX checker.
2. [ ] Load `best.onnx` bang `onnxruntime`.
3. [ ] Chay lai mot tap anh validation hoac anh skeleton mau.
4. [ ] So sanh:
   - top-1 label
   - confidence
   - confusion left/right
5. [x] Xac nhan class decode dung thu tu checkpoint.

### Tieu chi dat

- Top-1 accuracy ONNX khong giam qua `1-2%` so voi checkpoint.
- `stop` khong bi nham sang lenh chuyen dong.
- `left/right` duoc danh dau la class can threshold cao hon.

## 6. Phase 2: WebUI inference sandbox

**Trang thai:** Not started.

### Muc tieu

Chay model tren tab Gesture ma chua gui lenh robot.

### Cong viec

1. Them ONNX Runtime Web vao frontend.
2. Render skeleton vao `OffscreenCanvas(224, 224)`.
3. Load:
   - `model.onnx`
   - `labels.json`
4. Hien thi:
   - predicted label
   - confidence
   - inference latency
   - FPS
5. Luu sample skeleton tu WebUI de so voi training sample.

### Tieu chi dat

- Inference p95 duoi `30 ms` tren may operator.
- UI khong bi khung khi inference dang chay.
- Label on dinh khi giu cung mot cu chi.

## 7. Phase 3: Gesture state machine

**Trang thai:** Not started.

### Muc tieu

Bien output model thanh intent an toan.

### Cong viec

1. Dung sliding time window thay vi dem frame.
2. Yeu cau label on dinh it nhat `350 ms`.
3. Cooldown lenh roi rac `1500 ms`.
4. Khi confidence thap hon nguong thi route ve safe stop.
5. Them threshold rieng:
   - `stop`: `0.75`
   - `forward/backward`: `0.80`
   - `left/right`: `0.85`
   - `grasp/release/autonomous`: `0.80`

### Mapping

| Label | Loai | Action |
| --- | --- | --- |
| `stop` | priority | publish zero Twist + stop intent |
| `forward` | teleop | linear x positive |
| `backward` | teleop | linear x negative |
| `left` | teleop | angular z positive |
| `right` | teleop | angular z negative |
| `grasp` | command | close gripper / pick intent |
| `release` | command | open gripper / place intent |
| `autonomous` | mode | enter autonomous / return-home intent |

## 8. Phase 4: Backend policy gate

**Trang thai:** Partial.

### Muc tieu

Cap nhat backend de nhan 8 class moi ma van giu fail-safe.

### Cong viec

1. [x] Cap nhat `GestureLabel` enum trong `backend/app/schemas.py`.
2. [x] Cap nhat `GestureCommandService` trong `backend/app/services/gesture_service.py`.
3. [x] Them static deployment endpoint `GET /api/gesture-model`.
4. [x] Deploy hot vao container `ros-backend` dang chay.
5. [x] Lazy-load stool classifier route/dependencies de backend khoi dong duoc tren image cu thieu `numpy/python-multipart`.
6. [ ] Tach route:
   - command roi rac qua `POST /api/gesture-commands`
   - teleop lien tuc qua `/ws/teleop`
7. [x] Them source `gesture`.
8. [ ] Ap dung:
   - watchdog `250 ms`
   - publish zero Twist khi timeout
   - EMA smoothing
   - acceleration limit
   - atomic control-mode ownership

### Tieu chi dat

- Mat websocket hoac an tab: robot dung trong duoi `300 ms`.
- Khong co hai source cung giu quyen dieu khien.
- `stop` co priority cao hon moi mode khac.

## 9. Phase 5: ROS/Jupyter integration test

### Muc tieu

Noi model vao robot that theo muc rui ro tang dan.

### Thu tu test

1. Dry-run WebUI: chi hien label, khong gui lenh.
2. Backend dry-run: gui payload nhung khong publish ROS.
3. ROS sim: publish vao simulator hoac fake base.
4. Real Kobuki tethered: toc do cuc thap.
5. Real Kobuki untethered: chi sau khi watchdog va stop latency dat.

### Gioi han ban dau

```ini
GESTURE_LINEAR_MAX=0.10
GESTURE_ANGULAR_MAX=0.30
GESTURE_TELEOP_SEND_MS=80
GESTURE_TELEOP_TIMEOUT_MS=250
TELEOP_WATCHDOG_PERIOD_MS=50
```

## 10. Rui ro hien tai cua model

Confusion matrix cho thay `left` va `right` con nham lan dang ke. Khi deploy:

- Khong cho phep `left/right` chay neu confidence thap.
- Nen yeu cau on dinh theo time window.
- UI phai hien thi vector dieu khien truoc khi gui.
- Khi label dao dong giua `left` va `right`, gui `stop` hoac giu `angular_z=0`.

## 11. Ket qua mong doi

Sau khi hoan tat cac phase:

- `best.onnx` duoc tao va version trong repo.
- WebUI co the load model va decode dung 8 class.
- Backend chi nhan lenh da qua state machine.
- ROS chi nhan Twist/command da qua policy gate.
- Robot dung an toan khi mat tracking, mat tab, mat websocket, hoac model confidence thap.

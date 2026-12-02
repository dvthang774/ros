# Gesture AI Control Architecture - CNN 8-Class Edition

Tai lieu nay mo ta cach trien khai mot model AI nhan dien cu chi tay de dieu khien robot Kobuki/ROS trong repo hien tai. Muc tieu la bien webcam frame thanh gesture on dinh, sau do chuyen gesture thanh command hoac velocity message mot cach an toan.

Ban cap nhat hien tai gia dinh model CNN da duoc train tren anh skeleton/hand landmarks voi tap nhan 8 class:

```text
forward, backward, left, right, stop, grasp, release, autonomous
```

Tap nhan nay khac voi tap MediaPipe gesture mac dinh (`fist`, `thumbs_up`, `victory`, `open_palm`). Vi vay kien truc runtime nen duoc hieu la:

```text
MediaPipe HandLandmarker
  -> Skeleton image renderer
  -> CNN gesture classifier
  -> Gesture state machine
  -> Backend policy gate
  -> ROS command / Twist
```

Trong repo hien tai da co cac thanh phan nen tang:

- Web UI co tab `Gesture`, webcam canvas, ROI box va MediaPipe gesture runtime.
- Backend co `GestureCommandRequest`, `GestureLabel`, `GestureCommandService`.
- Backend co endpoint `POST /api/gesture-commands`.
- Backend co WebSocket teleop `/ws/teleop`, chap nhan payload `source=gesture`.
- ROS teleop topic dang dung la `/cmd_vel_mux/input/teleop`.
- Control mode co `teleop_keyboard`, `teleop_gesture`, `autonomous`, `idle`.

Vi vay gesture control khong nen tao mot duong ROS rieng bo qua backend. Gesture nen la mot input modality moi di qua policy gate hien co.

## 1. Muc tieu

He thong can ho tro hai kieu dieu khien:

1. Gesture command roi rac:
   - vi du `stop`, `grasp`, `release`, `autonomous`
   - map thanh intent nhu `stop_robot`, `pick_object`, `place_object`, `return_home` hoac mot mission/autonomous intent
   - gui qua `POST /api/gesture-commands`

2. Gesture teleop lien tuc:
   - vi du `forward`, `backward`, `left`, `right`
   - map thanh `geometry_msgs/Twist`
   - gui qua `/ws/teleop` voi `source=gesture`
   - backend publish xuong `/cmd_vel_mux/input/teleop`

Hai che do nay can tach ro trong UI de tranh mot gesture vua tao mission vua dieu khien base.

## 2. Kien truc tong the

Kien truc de xuat cho MVP:

```text
Operator webcam
  -> Browser Gesture AI runtime
  -> ROI/debounce/state machine
  -> Gesture mapper
  -> FastAPI backend
  -> rosbridge
  -> ROS topics
  -> robot runtime
```

Chi tiet theo che do command:

```text
Webcam frame
  -> MediaPipe HandLandmarker
  -> 21 landmarks
  -> Skeleton image 224x224
  -> CNN classifier
  -> label + confidence
  -> stable gesture
  -> POST /api/gesture-commands
  -> GestureCommandService
  -> ParsedCommand
  -> RosBridgePublisher
  -> /robot_task_cmd, /navigation_cmd, /mission_cmd...
```

Chi tiet theo che do teleop:

```text
Webcam frame
  -> HandLandmarker
  -> Skeleton image
  -> CNN label
  -> velocity mapper
  -> WebSocket /ws/teleop
  -> RosTeleopPublisher
  -> /cmd_vel_mux/input/teleop
  -> mobile base controller
```

## 3. Vi tri chay model AI

Co ba cach trien khai model.

### 3.1. Browser-side inference

Day la huong nen dung cho MVP.

```text
Browser webcam -> MediaPipe HandLandmarker -> skeleton image -> CNN result -> backend
```

Uu diem:

- khong stream webcam operator ve backend
- giam latency giua camera va UI feedback
- giam tai CPU robot
- de debug bang overlay landmarks
- phu hop voi Web UI hien tai

Nhuoc diem:

- phu thuoc browser/WebAssembly/WebGL
- model va frontend logic nam o client
- can dam bao HTTPS hoac localhost de browser cho phep webcam

### 3.2. Backend-side inference

```text
Browser webcam -> frame upload/WebRTC -> backend model -> gesture result
```

Chi nen dung neu can kiem soat model tap trung. Khong phu hop cho MVP vi tang bandwidth va tang do tre.

### 3.3. Robot-side inference

```text
Robot RGB camera -> ROS image topic -> model node -> gesture topic -> controller
```

Chi phu hop neu camera robot nhin thay tay nguoi dieu khien trong moi truong that. Voi teleop qua Internet, operator webcam nam tren may operator nen browser-side inference hop ly hon.

## 4. Model AI de xuat

### 4.1. CNN skeleton model hien tai

Model CNN hien tai nen duoc xem la classifier chinh. MediaPipe khong con la classifier gesture cuoi cung, ma dong vai tro trich xuat landmarks.

Input:

- 21 hand landmarks tu MediaPipe `HandLandmarker`
- skeleton image render tu landmarks
- kich thuoc image giong training, vi du `224x224`

Output:

- mot trong cac class:
  - `forward`
  - `backward`
  - `left`
  - `right`
  - `stop`
  - `grasp`
  - `release`
  - `autonomous`
- confidence score

Mapping dieu khien de xuat:

| Label CNN | Loai | Y nghia | Runtime route |
| --- | --- | --- | --- |
| `stop` | priority override | dung robot ngay | `POST /api/gesture-commands` -> `stop_robot` va/hoac zero Twist |
| `forward` | teleop | tien cham | `/ws/teleop` -> positive `linear_x` |
| `backward` | teleop | lui cham | `/ws/teleop` -> negative `linear_x` |
| `left` | teleop | quay trai | `/ws/teleop` -> positive `angular_z` |
| `right` | teleop | quay phai | `/ws/teleop` -> negative `angular_z` |
| `grasp` | discrete task | gap/dong gripper/pick | command topic manipulation/mission |
| `release` | discrete task | tha/mo gripper/place | command topic manipulation/mission |
| `autonomous` | mode/task | vao che do autonomous/return home/mission | command topic navigation/mission |

### 4.2. Skeleton image preprocessing

Preprocessing phai giong training. Neu training dung `val_batch2_labels.jpg` dang hien skeleton 21 diem noi khop, frontend phai render lai dung quy cach do.

Pipeline de xuat:

```text
webcam frame
  -> MediaPipe HandLandmarker
  -> normalize landmarks theo ROI/palm bbox
  -> render skeleton canvas 224x224 nen den
  -> draw hand edges mau trang/xam
  -> draw joint nodes mau trang
  -> tensor normalize
  -> CNN predict
```

Yeu cau chi tiet:

- canvas input co nen den hoan toan;
- kich thuoc canvas dung input shape cua CNN, vi du `224x224`;
- thu tu landmarks va edges phai dung MediaPipe hand topology;
- line width, radius, mau sac phai giong training;
- `lineCap` va `lineJoin` phai khop training, khuyen nghi `round`;
- ma mau phai la gia tri pixel chinh xac, vi du `#000000` cho background va `#FFFFFF` cho skeleton;
- bounding box padding phai co dinh, vi du `10%`, va duoc ghi trong `model_meta.json`;
- neu training dung grayscale thi inference cung grayscale;
- neu training dung RGB 3 kenh thi skeleton image phai la RGB;
- normalize pixel phai giong training, vi du `[0, 1]` hoac `[-1, 1]`;
- neu UI mirror webcam, skeleton dua vao CNN phai mirror theo dung cach da train.

Rui ro lon nhat khi dua CNN vao runtime la train/inference preprocessing lech nhau. Khi do model co the dung tren validation batch nhung sai tren WebUI.

Quy trinh validate preprocessing:

1. Luu mot skeleton image render tu WebUI thanh PNG.
2. Lay mot anh validation tu pipeline training voi cung landmarks neu co.
3. So sanh pixel-level hoac SSIM.
4. Chi chap nhan runtime renderer khi sai lech nam trong nguong da chot.

Thong tin can log khi debug:

```text
input_size
channels
pixel_range
line_width
node_radius
line_cap
line_join
mirror_input
bbox_padding
```

### 4.2.a. Browser model packaging

Model nen duoc dong goi vao mot trong cac runtime browser:

```text
Option A: ONNX Runtime Web
  model.onnx
  labels.json
  execution provider: webgpu -> webgl -> wasm

Option B: TensorFlow.js
  model.json
  group shard weights
  backend: webgl/wasm

Option C: TFLite Web
  model.tflite
  wasm delegate
```

Thu muc de xuat:

```text
backend/app/static/models/gesture_cnn/
  model.onnx
  labels.json
  model_meta.json
```

`labels.json` phai giu dung thu tu output cua model:

```json
["forward", "backward", "left", "right", "stop", "grasp", "release", "autonomous"]
```

`model_meta.json` nen ghi ro preprocessing:

```json
{
  "input_size": 224,
  "channels": 3,
  "pixel_range": "0_1",
  "background": "#000000",
  "edge_color": "#FFFFFF",
  "node_color": "#FFFFFF",
  "edge_width": 2,
  "node_radius": 3,
  "mirror_input": false
}
```

### 4.2.b. OffscreenCanvas va Web Worker

De tranh UI giat khi inference, nen chuyen skeleton rendering va CNN inference sang Web Worker:

```text
main thread:
  webcam video + overlay + UI
  -> send landmarks to worker

worker:
  OffscreenCanvas 224x224
  -> render skeleton
  -> model.run()
  -> return label/confidence/latency
```

Main thread chi giu state machine, UI feedback va dispatch control. Neu browser khong ho tro `OffscreenCanvas`, fallback la render tren hidden canvas voi inference FPS gioi han.

### 4.3. Huong nang cap model

Neu CNN skeleton image chua on dinh, co the chuyen sang classifier tren landmarks raw:

```text
HandLandmarker
  -> 21 landmarks moi ban tay
  -> feature extractor
  -> custom classifier
  -> gesture label
```

Feature nen gom:

- toa do normalized cua 21 landmarks
- khoang cach dau ngon tay den co tay
- goc ngon tay
- trang thai duoi/gap cua tung ngon
- handedness
- palm center trong ROI

Classifier co the la:

- CNN skeleton image nhu model hien tai
- small MLP tren landmarks raw
- ONNX/TFLite model chay browser neu can cross-platform

Khuyen nghi: giu CNN skeleton image neu preprocessing da on dinh; chuyen sang landmarks raw neu latency hoac sai lech render anh skeleton qua lon.

## 5. Frontend runtime

Frontend nen co cac module logic rieng:

```text
GestureCamera
  -> xin webcam permission
  -> quan ly video stream

GestureModel
  -> load MediaPipe HandLandmarker
  -> load CNN runtime
  -> render skeleton input
  -> chay CNN predict()

GestureOverlay
  -> ve webcam mirrored frame
  -> ve ROI box
  -> ve hand landmarks

GestureStateMachine
  -> normalize label
  -> kiem tra ROI
  -> debounce stable frames
  -> cooldown

GestureDispatcher
  -> command mode: POST /api/gesture-commands
  -> teleop mode: send /ws/teleop
```

Trong repo hien tai cac hang so quan trong dang nam o `backend/app/static/app.js`:

- `GESTURE_MODEL_URL`
- `GESTURE_ROI`
- `GESTURE_STABLE_FRAMES_REQUIRED`
- `GESTURE_COOLDOWN_MS`
- `GESTURE_TELEOP_SEND_MS`

## 6. ROI va debounce

Khong duoc dispatch command khi chi nhan dien duoc mot frame.

State machine de xuat:

```text
idle
  -> hand_detected
  -> inside_roi
  -> candidate(label)
  -> stable(label, N frames)
  -> dispatch
  -> cooldown
  -> idle
```

Dieu kien dispatch:

- co 1 ban tay hop le
- palm center nam trong ROI
- confidence >= nguong, vi du `0.70`
- cung label lien tiep it nhat 8-15 frames
- khong dang cooldown
- tab gesture dang active
- backend control mode cho phep

Neu tay ra ngoai ROI:

- reset stable counter
- khong dispatch command
- neu dang gesture teleop thi gui Twist zero

## 7. Contract command roi rac

Frontend gui:

```json
{
  "gesture": "grasp",
  "confidence": 0.91,
  "source": "web-ui-gesture"
}
```

Backend schema hien co:

```python
class GestureCommandRequest(BaseModel):
    gesture: GestureLabel
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    source: str = Field(default="web-ui-gesture", min_length=1, max_length=50)
```

Endpoint:

```text
POST /api/gesture-commands
```

Mapping CNN can ho tro:

| Gesture | ParsedCommand intent | Priority | Parameters |
| --- | --- | --- | --- |
| `stop` | `stop_robot` | `high` | `{}` |
| `grasp` / `gasp` | `move_arm_joint` | `normal` | `{"joint_values": {"hand": 0.0}, "preserve_current": true}` |
| `release` | `place_object` hoac `open_gripper` | `normal` | `{}` |
| `autonomous` | `return_home`, `go_to_waypoint`, hoac `fetch_object` | `normal` | tuy mission profile |

Backend tao `ParsedCommand`:

```json
{
  "command_id": "cmd-...",
  "intent": "pick_object",
  "parameters": {},
  "priority": "normal",
  "source": "web-ui-gesture",
  "timestamp": "..."
}
```

Sau do `RosBridgePublisher` publish command JSON vao topic tuong ung voi intent.

Gap can sua trong code hien tai: `backend/app/schemas.py` dang chi co `GestureLabel` cu:

```text
fist, thumbs_up, victory, open_palm
```

De dung CNN edition, can cap nhat enum thanh:

```text
stop, forward, backward, left, right, grasp, release, autonomous
```

Hoac tao enum moi `CnnGestureLabel` de khong pha compatibility voi MediaPipe baseline. `GestureCommandService._command_from_gesture()` cung can map cac label moi sang `ParsedCommand`.

## 8. Contract gesture teleop

Gesture teleop khong dung `POST /api/gesture-commands`. No dung chung socket voi keyboard teleop:

```text
WebSocket /ws/teleop
```

Payload:

```json
{
  "linear_x": 0.10,
  "angular_z": 0.00,
  "source": "gesture"
}
```

Backend route:

```text
/ws/teleop
  -> source == "gesture"
  -> ControlMode.TELEOP_GESTURE
  -> RosTeleopPublisher.publish_twist()
  -> /cmd_vel_mux/input/teleop
```

ROS message:

```yaml
geometry_msgs/Twist:
  linear:
    x: 0.10
    y: 0.0
    z: 0.0
  angular:
    x: 0.0
    y: 0.0
    z: 0.00
```

Mapping gesture teleop de xuat:

| CNN label | `linear_x` | `angular_z` | Ghi chu |
| --- | ---: | ---: | --- |
| no hand/outside ROI/low confidence | `0.0` | `0.0` | fail-safe |
| `stop` | `0.0` | `0.0` | stop |
| `forward` | `+0.10` | `0.0` | tien cham |
| `backward` | `-0.08` | `0.0` | lui cham hon tien |
| `left` | `0.0` hoac `+0.04` | `+0.35` | quay/re trai |
| `right` | `0.0` hoac `+0.04` | `-0.35` | quay/rẽ phai |
| `grasp`, `release`, `autonomous` | `0.0` | `0.0` | khong dung trong teleop continuous |

Tan so gui:

- 10-20 Hz khi co lenh non-zero
- gui zero ngay khi mat tay, `stop`, tab hidden, hoac low confidence
- khong spam khi state khong doi va da idle

## 9. Arbitration va safety

Gesture layer phai ton trong control mode hien co.

Quy tac de xuat:

- `stop_robot` luon duoc chap nhan voi priority `high`.
- Gesture command roi rac bi tu choi neu `teleop_keyboard` dang active.
- Gesture command roi rac bi tu choi neu `teleop_gesture` dang active, tru `stop`.
- Khi gesture teleop phat non-zero Twist, backend claim `teleop_gesture`.
- Khi gesture teleop ve zero, backend release mode.
- Khi autonomous mission dang chay va gesture teleop non-zero xuat hien, backend publish `stop_robot` truoc khi claim teleop.
- Khi WebSocket disconnect, backend publish zero Twist.

Repo hien tai da co logic gan voi nhung quy tac nay trong:

- `backend/app/routes/teleop.py`
- `backend/app/services/gesture_service.py`
- `backend/app/services/control_mode_service.py`

Luu y van hanh: cac quy tac tren chua du an toan cho robot that neu thieu watchdog theo thoi gian. Disconnect handler chi bat duoc truong hop socket dong sach; no khong bat kip truong hop browser freeze, tab bi treo, Wi-Fi mat tam thoi, hoac TCP half-open.

## 10. Safety hardening bat buoc cho robot that

Phan nay la lop bat buoc truoc khi cho phep gesture teleop dieu khien robot that. Khong nen dua gesture teleop vao moi truong co nguoi/vat can neu chua co cac co che nay.

### 10.1. Backend teleop watchdog

Backend phai co watchdog rieng, doc lap voi trang thai WebSocket.

Yeu cau:

- moi payload teleop phai cap nhat `last_seen_at`;
- neu qua `GESTURE_TELEOP_TIMEOUT_MS` ma khong co payload moi, backend phai publish zero Twist;
- watchdog phai chay ke ca WebSocket van "open";
- watchdog phai release `teleop_gesture` sau khi da stop;
- watchdog phai uu tien stop hon moi command khac.

Gia tri de xuat:

```text
GESTURE_TELEOP_TIMEOUT_MS=250
KEYBOARD_TELEOP_TIMEOUT_MS=300
TELEOP_WATCHDOG_PERIOD_MS=50
```

Pseudocode backend cho FastAPI async:

```python
import asyncio
import time


class TeleopWatchdog:
    def __init__(self, timeout_ms=250, period_ms=50):
        self.timeout_sec = timeout_ms / 1000.0
        self.period_sec = period_ms / 1000.0
        self.last_seen = 0.0
        self.active_source = None
        self._lock = asyncio.Lock()
        self._task = None

    async def start(self, publish_zero, release_mode):
        if self._task is not None:
            return
        self._task = asyncio.create_task(self._run(publish_zero, release_mode))

    async def feed(self, source):
        async with self._lock:
            self.last_seen = time.monotonic()
            self.active_source = source

    async def _run(self, publish_zero, release_mode):
        while True:
            await asyncio.sleep(self.period_sec)
            async with self._lock:
                source = self.active_source
                age = time.monotonic() - self.last_seen if source else 0.0
                expired = source is not None and age > self.timeout_sec
                if expired:
                    self.active_source = None
            if expired:
                publish_zero()
                release_mode(source)
```

Trong code hien tai, `backend/app/routes/teleop.py` da publish zero khi socket disconnect, nhung chua thay watchdog timeout theo thoi gian. Day la gap can bo sung neu gesture teleop duoc dung ngoai demo.

### 10.2. ROS-side timeout

Backend watchdog van chua du. ROS layer cung phai co timeout.

Yeu cau:

- `cmd_vel_mux` hoac node tuong duong phai co timeout ngan cho input teleop;
- neu khong co `Twist` moi, mux phai tu dong ngat input cu;
- timeout ROS nen doc lap voi backend de phong truong hop backend/rosbridge treo.

Gia tri de xuat:

```text
cmd_vel_mux teleop timeout: 0.3 - 0.5 s
```

Kiem tra van hanh:

```bash
rostopic hz /cmd_vel_mux/input/teleop
rostopic echo /cmd_vel_mux/input/teleop
```

Test fail-safe:

1. cho robot chay cham bang gesture teleop;
2. kill browser tab hoac tat Wi-Fi operator;
3. robot phai dung trong < 0.5 s;
4. lap lai voi backend container bi restart;
5. lap lai voi rosbridge bi ngat.

### 10.3. Velocity smoothing va ramping

Khong nen publish truc tiep velocity raw tu vi tri ban tay.

Can co bo loc:

```text
actual = alpha * target + (1 - alpha) * previous
```

Hoac gioi han gia toc:

```text
actual = previous + clamp(target - previous, -max_delta, +max_delta)
```

Gia tri de xuat cho Kobuki:

```text
GESTURE_LINEAR_MAX=0.10 m/s
GESTURE_ANGULAR_MAX=0.45 rad/s
GESTURE_LINEAR_ACCEL_LIMIT=0.20 m/s^2
GESTURE_ANGULAR_ACCEL_LIMIT=0.90 rad/s^2
GESTURE_SMOOTHING_ALPHA=0.35
```

Vi tri bo loc:

- frontend co the smooth de UI cam giac tot hon;
- backend van nen smooth/ramp lan nua vi backend la policy gate;
- ROS layer van nen co mux timeout.

### 10.4. Atomic arbitration

Khi mission autonomous dang chay ma gesture teleop xuat hien, backend khong duoc de command xen ke theo kieu:

```text
autonomous cmd_vel
gesture stop
autonomous cmd_vel
gesture cmd_vel
```

Yeu cau:

- claim control mode va publish stop phai nam trong mot critical section;
- command source phai co epoch/token;
- command cu hon epoch hien tai bi drop;
- `stop_robot` priority high phai flush hoac supersede command normal;
- neu dang `teleop_gesture`, autonomous command moi phai bi reject hoac queue, khong publish truc tiep.

Pseudocode:

```python
with control_lock:
    if autonomous_active and gesture_nonzero:
        current_epoch += 1
        publish_stop_robot(epoch=current_epoch)
        claim(TELEOP_GESTURE, epoch=current_epoch)
    publish_twist_if_epoch_current(epoch=current_epoch)
```

Repo hien tai co `InMemoryControlModeStore` dung `Lock`, nhung arbitration giua publish stop, claim mode va publish Twist van can duoc xem nhu mot atomic transaction neu chay robot that.

### 10.5. Time-based debounce thay vi frame-based only

`GESTURE_STABLE_FRAMES_REQUIRED` bi phu thuoc FPS cua may operator. Neu CNN/MediaPipe tut tu 30 FPS xuong 10 FPS, 10 stable frames se tu 333 ms thanh 1000 ms.

Yeu cau:

- stable gesture nen dua tren thoi gian thuc, khong chi so frame;
- van co the dung frame count nhu dieu kien phu;
- UI phai hien FPS/inference latency de operator biet he thong dang cham.
- nen dung sliding time window thay vi chi dem frame lien tiep.

Gia tri de xuat:

```text
GESTURE_STABLE_MIN_MS=350
GESTURE_STABLE_MAX_MS=900
GESTURE_MIN_EFFECTIVE_FPS=12
GESTURE_STABLE_RATIO=0.80
GESTURE_STABLE_MIN_SAMPLES=4
```

Sliding window de xuat:

```javascript
const history = [];

function updateGestureWindow(label, confidence, nowMs) {
  history.push({ label, confidence, t: nowMs });
  while (history.length && nowMs - history[0].t > GESTURE_STABLE_MIN_MS) {
    history.shift();
  }
}

function getStableLabel() {
  if (history.length < GESTURE_STABLE_MIN_SAMPLES) return "none";
  const counts = new Map();
  for (const item of history) {
    if (item.confidence < GESTURE_CONFIDENCE_MIN) continue;
    counts.set(item.label, (counts.get(item.label) || 0) + 1);
  }
  const [label, count] = [...counts.entries()].sort((a, b) => b[1] - a[1])[0] || ["none", 0];
  return count / history.length >= GESTURE_STABLE_RATIO ? label : "none";
}
```

Neu FPS < nguong:

- command roi rac: hien warning, tang confidence threshold;
- teleop: chuyen ve safe stop hoac yeu cau operator xac nhan;
- khong duoc giu last velocity khi inference bi cham.

### 10.5.a. Confidence decay va ghosting stop

Khi operator rut tay khoi frame dot ngot, model co the van giu label cu trong 100-200 ms do frame blur hoac MediaPipe chua xac nhan mat tay. Khong duoc giu last velocity trong khoang ghosting nay.

Yeu cau:

- neu confidence < `GESTURE_CONFIDENCE_MIN`, gui zero Twist ngay;
- neu hand landmarks mat qua `GESTURE_HAND_LOST_MS`, gui zero Twist ngay;
- neu inference latency p95 cao hon nguong, ha velocity max hoac safe stop;
- khong dispatch command roi rac khi confidence dang decay.

Gia tri de xuat:

```text
GESTURE_CONFIDENCE_MIN=0.75
GESTURE_HAND_LOST_MS=120
GESTURE_LOW_CONFIDENCE_STOP_MS=80
```

### 10.6. Mirror va ROI calibration

Webcam UI thuong mirror frame de operator thay truc quan. Neu model landmarks va canvas mirror khong dong bo, trai/phai se bi dao.

Yeu cau:

- dinh nghia ro toa do dieu khien dua tren frame da mirror hay frame raw;
- calibration step: dua tay sang trai/phai va UI hien robot se quay huong nao;
- cho phep invert steering trong config neu can;
- log `palm_x_raw`, `palm_x_display`, `angular_z` khi debug.

Config de xuat:

```text
GESTURE_MIRROR_DISPLAY=true
GESTURE_CONTROL_COORDINATE=display
GESTURE_INVERT_ANGULAR=false
```

### 10.7. Chromium background throttling va phantom burst

Browser co the throttle `requestAnimationFrame`, timers va worker khi tab bi an. Neu khong xu ly, he thong co the:

- cham gui zero Twist;
- tich luy state cu;
- gui burst lenh cu khi tab quay lai foreground;
- lam watchdog backend phai stop lien tuc.

Yeu cau frontend:

```javascript
document.addEventListener("visibilitychange", () => {
  if (document.hidden) {
    sendTeleopState({ linear_x: 0.0, angular_z: 0.0, source: "gesture" });
    resetGestureStateMachine();
    pauseGestureInference();
  } else {
    resetGestureStateMachine();
    resumeGestureInference();
  }
});
```

Yeu cau backend:

- khong chap nhan command co timestamp qua cu;
- moi teleop packet nen co `client_time_ms` hoac sequence number;
- drop packet cu hon sequence hien tai;
- watchdog van la lop chinh de stop khi browser freeze.

### 10.8. Network jitter va latency budget

Latency chain cua gesture teleop:

```text
webcam exposure
  -> model inference
  -> debounce/smoothing
  -> WebSocket browser->backend
  -> backend smoothing/watchdog
  -> rosbridge
  -> ROS mux
  -> base controller
```

Budget muc tieu:

| Segment | Target |
| --- | ---: |
| Webcam + inference | 30-80 ms |
| Frontend state machine | 0-30 ms |
| Browser -> backend WS | 10-80 ms LAN, 30-200 ms Tailscale/Internet |
| Backend -> rosbridge | 5-30 ms |
| ROS mux/base response | 20-80 ms |
| End-to-end stop | < 300 ms preferred, < 500 ms hard limit |

Neu khong dat duoc stop latency < 500 ms, gesture teleop chi nen chay o toc do rat thap hoac chi dung command roi rac.

### 10.9. UI health va AIOps telemetry

Tab Gesture phai hien du cac tin hieu van hanh:

- model FPS;
- inference latency p50/p95;
- WebSocket status;
- age cua teleop command cuoi;
- watchdog state: `active`, `safe_stop`, `timeout`;
- control owner hien tai;
- dropped frame count;
- cooldown con lai;
- ROI state;
- mirror/invert status.

Status badge de xuat:

| Badge | Xanh | Vang | Do |
| --- | ---: | ---: | ---: |
| Inference latency | `< 30 ms` | `30-70 ms` | `> 70 ms` |
| Effective FPS | `>= 20` | `12-20` | `< 12` |
| Command age | `< 100 ms` | `100-250 ms` | `> 250 ms` |
| Watchdog | `active` | `armed` | `safe_stop/timeout` |

Nen ve them safety vector tren canvas:

```text
center of ROI
  -> arrow direction = angular_z + linear_x
  -> color = green/yellow/red theo command age va confidence
```

Vector nay giup operator nhin thay robot sap nhan huong di nao truoc khi lenh di qua backend.

Backend nen log structured events:

```json
{
  "event": "gesture_teleop_timeout",
  "source": "web-ui-gesture",
  "age_ms": 312,
  "last_linear_x": 0.08,
  "last_angular_z": -0.12,
  "action": "publish_zero_twist"
}
```

Metric nen theo doi:

- `gesture_inference_fps`
- `gesture_inference_latency_ms`
- `gesture_ws_command_age_ms`
- `gesture_watchdog_stop_count`
- `gesture_false_dispatch_count`
- `teleop_owner_switch_count`
- `cmd_vel_publish_rate`

## 11. ROS message va topic

### 11.1. Teleop velocity

Topic:

```text
/cmd_vel_mux/input/teleop
```

Type:

```text
geometry_msgs/Twist
```

Publisher:

```text
FastAPI backend -> roslibpy -> rosbridge -> ROS
```

Subscriber:

```text
mobile_base_nodelet_manager / cmd_vel mux
```

### 11.2. Command JSON

Command roi rac khong publish Twist truc tiep. No publish `std_msgs/String` chua JSON command vao cac topic command cua subsystem.

Vi du:

```text
/robot_task_cmd
/navigation_cmd
/mission_cmd
/follow_cmd
/vision_cmd
```

Mot command `go_to_waypoint` co the di vao navigation/mission layer, khong di truc tiep vao base controller.

## 12. Training va evaluation

Neu dung model co san:

- khong can training ban dau
- can tap test theo nguoi dung, anh sang, background, webcam

Neu train custom classifier:

1. Thu thap landmarks thay vi anh raw.
2. Moi gesture can it nhat 300-1000 mau tu nhieu goc tay.
3. Luu them negative samples:
   - tay ngoai ROI
   - tay dang di chuyen
   - tay che khuong
   - background co nguoi
4. Train classifier nho.
5. Export sang TFLite hoac ONNX.
6. Chay benchmark tren browser operator.

Metric can theo doi:

- precision theo gesture
- recall theo gesture
- false trigger per minute
- latency camera-to-command
- latency camera-to-stop
- watchdog timeout count
- command age p95/p99
- inference FPS p50/p95
- ty le mat tracking
- thoi gian den khi stop command duoc publish

Muc tieu MVP:

- `stop -> stop_robot` false negative gan 0 trong dieu kien demo
- command roi rac khong dispatch lap lai khi giu tay yen
- gesture teleop stop trong < 300 ms khi mat tay hoac `stop`
- gesture teleop timeout stop trong < 500 ms khi browser/network freeze

## 13. Deployment plan

### Phase 1: CNN offline validation

- Dong goi model CNN sang format runtime: ONNX Runtime Web, TensorFlow.js, hoac TFLite Web.
- Tao skeleton renderer 224x224 giong training.
- Them `labels.json` va `model_meta.json`.
- Chay inference trong Web Worker neu browser ho tro.
- Test tung label:
  - `forward`
  - `backward`
  - `left`
  - `right`
  - `stop`
  - `grasp`
  - `release`
  - `autonomous`
- So sanh output WebUI voi validation image pipeline.
- Log confusion matrix tren webcam thuc.

Exit criteria:

- preprocessing WebUI khop training;
- confidence on dinh voi anh sang demo;
- `stop` co recall rat cao;
- confusion matrix chap nhan duoc tren webcam thuc.

### Phase 2: Safety foundation truoc teleop

- Them backend teleop watchdog.
- Them ROS-side cmd_vel timeout.
- Them velocity smoothing/ramping.
- Them UI health: FPS, command age, watchdog state.
- Test kill browser, mat Wi-Fi, restart backend, restart rosbridge.
- Cap nhat backend enum/service de nhan label CNN moi.
- Them `visibilitychange` safe stop va reset state.

Exit criteria:

- robot dung trong < 0.5 s khi mat command stream
- khong co stale velocity sau browser freeze
- mode arbitration khong bi xen command autonomous/teleop

### Phase 3: Gesture teleop

- Them/kiem tra mode selector `command` vs `teleop`.
- Trong teleop mode, map CNN label thanh Twist.
- Gui `/ws/teleop` voi `source=gesture`.
- Gui zero Twist khi mat tay/outside ROI.
- Ap dung smoothing/ramping va watchdog da co tu Phase 2.

Exit criteria:

- robot di chuyen muot trong ROI
- release tay la dung
- keyboard teleop va gesture teleop khong tranh nhau
- stop latency p95 < 500 ms

### Phase 4: Model iteration

- Log skeleton images + labels tu WebUI.
- Train lai CNN neu false positive cao.
- Them version model va config nguong.
- Can nhac chuyen sang landmarks raw MLP neu skeleton image render lam latency cao.

Exit criteria:

- false trigger giam ro so voi baseline
- khong tang latency qua muc chap nhan

## 14. Failure modes

| Failure | Nguyen nhan | Xu ly |
| --- | --- | --- |
| Gesture nhay label | tracking rung, anh sang xau | tang stable frames, tang confidence threshold |
| Robot tiep tuc chay khi mat tay | khong gui zero | bat buoc stop on no-hand/outside ROI/tab hidden |
| Robot tiep tuc chay khi browser freeze | TCP half-open, khong co watchdog | backend watchdog + ROS cmd_vel timeout |
| Robot giat khi latency/jitter cao | publish raw Twist | smoothing/ramping + low speed limit |
| Autonomous va teleop tranh quyen | arbitration khong atomic | control lock + epoch/token + priority stop |
| Gesture command spam | cooldown thap | cooldown 1-2 giay cho command roi rac |
| Backend nhan command khi teleop active | thieu arbitration | check `ControlMode` va tra `409` |
| Web UI lag | inference tren main thread | giam FPS infer, dung Web Worker neu can |
| Stable frames cham bat thuong | FPS client thap | time-based debounce + FPS warning |
| Sai trai/phai do mirror | canvas mirrored nhung landmarks chua normalize | chuan hoa toa do theo frame hien thi |
| False trigger tu nguoi khac | khong co ROI | bat buoc palm center nam trong ROI |

## 15. Cau hinh de xuat

```text
GESTURE_CONFIDENCE_MIN=0.70
GESTURE_CNN_INPUT_SIZE=224
GESTURE_CNN_LABELS=forward,backward,left,right,stop,grasp,release,autonomous
GESTURE_STABLE_FRAMES_REQUIRED=10
GESTURE_STABLE_MIN_MS=350
GESTURE_COOLDOWN_MS=1500
GESTURE_TELEOP_SEND_MS=80
GESTURE_TELEOP_TIMEOUT_MS=250
TELEOP_WATCHDOG_PERIOD_MS=50
GESTURE_ROI=x=0.30,y=0.20,width=0.40,height=0.55
GESTURE_TELEOP_LINEAR_MAX=0.10
GESTURE_TELEOP_ANGULAR_MAX=0.45
GESTURE_LINEAR_ACCEL_LIMIT=0.20
GESTURE_ANGULAR_ACCEL_LIMIT=0.90
GESTURE_SMOOTHING_ALPHA=0.35
GESTURE_MIN_EFFECTIVE_FPS=12
GESTURE_MIRROR_DISPLAY=true
GESTURE_CONTROL_COORDINATE=display
GESTURE_INVERT_ANGULAR=false
```

Voi dieu khien robot that, uu tien toc do cham va dung nhanh hon la gesture phong phu.

## 16. Ket luan

Huong trien khai tot nhat cho repo hien tai la:

```text
Browser MediaPipe model
  -> ROI + debounce + gesture state machine
  -> FastAPI policy gate
  -> backend watchdog + smoothing + atomic arbitration
  -> rosbridge
  -> ROS cmd_vel timeout
  -> command topics hoac /cmd_vel_mux/input/teleop
```

Khong nen de frontend publish ROS truc tiep. Frontend chi nen nhan dien va de xuat y dinh dieu khien; backend phai giu quyen validation, arbitration, watchdog, smoothing va routing. ROS layer van phai co timeout rieng. Cach nay giu gesture control an toan hon, de debug hon, va tuong thich voi keyboard teleop, mission stack, navigation va future manipulation.

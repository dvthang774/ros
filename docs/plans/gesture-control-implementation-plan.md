# Gesture Control Implementation Plan

## 1. Muc tieu

Xay dung he thong dieu khien robot bang cu chi tay ngay tren trinh duyet cua may operator, theo kien truc:

`Webcam -> MediaPipe -> gesture classifier -> backend validation -> rosbridge -> ROS runtime`

He thong nay phai giu dung triet ly da co cua repo:

- Web UI la `deliberation layer`
- backend la `policy gate`
- ROS la `execution layer`

Muc tieu khong phai la tao mot duong dieu khien moi bo qua command contract, ma la them **mot input modality moi** cho he thong hien tai.

## 2. Pham vi

### 2.1. Must-have

- Nhan webcam tren browser.
- Ve wireframe tay tren canvas.
- Phat hien on dinh 4 cu chi:
  - `fist`
  - `thumbs_up`
  - `victory`
  - `open_palm`
- Map sang command hop le:
  - `stop_robot`
  - `return_home`
  - `go_to_waypoint`
  - `fetch_object`
- Validate command tai backend truoc khi route sang ROS.
- Co cooldown va debounce de tranh spam command.

### 2.2. Nice-to-have

- Hien confidence, handedness, stable counter tren UI.
- Web Worker cho inference de giam block UI.
- Gesture mode lock de tranh xung dot voi keyboard teleop.

### 2.3. Out of scope cho ban dau

- Custom model huan luyen rieng.
- Multi-hand interaction.
- Direct ROS publishing tu frontend.

## 3. Kien truc de xuat

### 3.1. Control flow

`Browser camera frame -> MediaPipe task -> gesture label -> gesture payload -> backend -> ParsedCommand -> ROS topic`

### 3.2. Thanh phan

- `frontend-web`
  - xin webcam permission
  - chay MediaPipe
  - ve wireframe
  - phat hien cu chi on dinh
  - goi API gesture

- `backend-api`
  - nhan gesture payload
  - map gesture -> `ParsedCommand`
  - validate bang schema hien co
  - route sang topic ROS dung subsystem

- `robot-runtime`
  - khong doi execution path
  - tiep tuc dung:
    - `task_dispatcher.py`
    - `navigator_adapter.py`
    - `mission_orchestrator.py`
    - `manipulation_adapter.py`

## 4. Lua chon cong nghe

### 4.1. MediaPipe task

Co 2 lua chon:

- `GestureRecognizer`
- `HandLandmarker`

Khuyen nghi cho MVP:

- uu tien `GestureRecognizer`

Ly do:

- co san gesture categories
- tra ve landmarks de ve wireframe
- giam logic heuristic tu viet

Khuyen nghi cho ban nang cao:

- dung `HandLandmarker` neu can viet logic gesture dac thu hoac can kiem soat rat chat vi tri ngon tay

### 4.2. Wireframe rendering

- `canvas`
- `DrawingUtils`
- overlay len webcam stream

### 4.3. Backend contract

Khong dung raw JSON tu frontend de publish ROS.

Payload gesture de xuat:

```json
{
  "gesture": "thumbs_up",
  "confidence": 0.91,
  "source": "web-ui-gesture"
}
```

Backend map noi bo thanh:

```json
{
  "command_id": "cmd-gest-001",
  "intent": "return_home",
  "parameters": {},
  "priority": "normal",
  "source": "web-ui-gesture",
  "timestamp": "2026-07-25T10:00:00Z"
}
```

## 5. Gesture set chuan hoa

| Gesture | Label frontend | Intent backend | Parameters |
| --- | --- | --- | --- |
| Nam dam | `fist` | `stop_robot` | `{}` |
| Ngon cai len | `thumbs_up` | `return_home` | `{}` |
| Hai ngon | `victory` | `go_to_waypoint` | `{"waypoint":"table_zone"}` |
| Ban tay mo | `open_palm` | `fetch_object` | `{"target_object":"coc","search_waypoint":"table_zone","dropoff_waypoint":"home"}` |

## 6. Quy tac an toan

- `stop_robot` co priority `high`
- `return_home`, `go_to_waypoint`, `fetch_object` chi duoc gui sau khi gesture on dinh
- moi command gesture phai co cooldown
- khi keyboard teleop dang active, gesture command phai bi khoa hoac doi mode
- khi mission dang chay, frontend khong nen tiep tuc spam gesture moi

## 7. Phase 0: Chot contract va UX

### Muc tieu

Thong nhat ro:

- tap cu chi
- mapping intent
- cooldown
- debounce
- mode lock voi teleop

### Cong viec

- chot 4 gesture ban dau
- chot payload `POST /api/gesture-commands`
- chot quy tac UI:
  - webcam panel
  - wireframe
  - detected gesture
  - stable counter
  - last dispatched command

### Deliverable

- tai lieu contract gesture
- mockup logic UI va state machine

### Exit criteria

- ca frontend va backend thong nhat mot tap gesture huu han

## 8. Phase 1: Webcam + wireframe tren browser

### Muc tieu

Mo duoc webcam va ve duoc khung xuong tay tren giao dien.

### Cong viec

- them panel webcam vao `index.html`
- them `video` va `canvas`
- nap MediaPipe Tasks Vision
- render live frame
- ve landmarks va connectors

### Deliverable

- panel webcam hoat dong
- wireframe ve dung tren hand landmarks

### Test

- webcam mo tren Chrome/Edge
- dua tay vao frame, thay khung xuong va diem moc

### Exit criteria

- frame rate UI van chap nhan duoc
- wireframe cap nhat on dinh khi tay di chuyen

## 9. Phase 2: Nhan dang cu chi co ban

### Muc tieu

Phan loai duoc 4 gesture muc tieu tren frontend.

### Cong viec

- tich hop `GestureRecognizer` hoac `HandLandmarker`
- map ket qua sang label noi bo:
  - `fist`
  - `thumbs_up`
  - `victory`
  - `open_palm`
- hien:
  - gesture hien tai
  - confidence
  - handedness

### Deliverable

- classifier frontend cho 4 gesture

### Test

- 20 lan thu moi gesture
- ghi nhan false positive va gesture nham

### Exit criteria

- moi gesture nhan dung trong dieu kien anh sang tot o muc chap nhan duoc cho demo

## 10. Phase 3: Debounce, cooldown, va gesture state machine

### Muc tieu

Khong gui command ngay khi thay gesture 1 frame.

### Cong viec

- them `stable_frames`
- them `cooldown_ms`
- them `ROI box` tren canvas va chi chap nhan gesture trong vung nay
- them state:
  - `idle`
  - `tracking`
  - `confirmed`
  - `cooldown`
- reset state khi mat tay hoac doi gesture

### Deliverable

- gesture chi duoc xac nhan khi on dinh

### Test

- di chuyen tay nhanh -> khong gui command
- giu gesture 0.5-1.0 giay -> gui 1 command duy nhat

### Exit criteria

- khong con spam command khi hand tracking rung nhe
- gesture ngoai ROI box khong the kich hoat command

## 11. Phase 4: Backend gesture endpoint + validation

### Muc tieu

Them API rieng cho gesture ma van dung he thong validation hien co.

### Cong viec

- them schema `GestureCommandRequest`
- them route `POST /api/gesture-commands`
- map `gesture` -> `ParsedCommand`
- validate `intent`, `parameters`, `priority`
- route qua `CommandService` hoac mot adapter tuong duong

### Deliverable

- endpoint gesture chay duoc
- backend khong can tin raw JSON tu frontend

### Test

- gui payload hop le -> backend tra `accepted: true`
- gui gesture la -> backend tra loi 4xx co cau truc

### Exit criteria

- khong co payload frontend nao publish truc tiep sang ROS ma bo qua validation

## 12. Phase 5: Tich hop Web UI -> backend -> ROS

### Muc tieu

Gesture tren browser tao ra command that trong ROS runtime.

### Cong viec

- frontend goi `POST /api/gesture-commands`
- hien parsed command va status tren UI
- test lan luot:
  - `stop_robot`
  - `return_home`
  - `go_to_waypoint`
  - `fetch_object`

### Deliverable

- luong gesture end-to-end hoat dong

### Test

- `fist` -> `/robot_task_status` hoac subsystem lien quan bao dung
- `thumbs_up` -> `/navigation_status` tra home
- `victory` -> robot di den `table_zone`
- `open_palm` -> `mission_orchestrator` xu ly `fetch_object`

### Exit criteria

- 4 gesture deu tao duoc command hop le end-to-end

## 13. Phase 6: Arbitration voi keyboard teleop va mode manager

### Muc tieu

Loai bo xung dot giua:

- keyboard teleop qua WebSocket
- gesture control
- text command / LLM command

### Cong viec

- them `control_mode`:
  - `idle`
  - `teleop_keyboard`
  - `teleop_gesture`
  - `autonomous`
- khi teleop active:
  - khoa gesture command
- khi gesture o `teleop mode`:
  - khong gui intent roi rac
  - gui `Twist` lien tuc qua WebSocket backend voi `source=gesture`
- khi gesture command vua dispatch:
  - co the tam khoa teleop
- `stop_robot` phai reset duoc ca mode state

### Deliverable

- UI hien control mode
- backend co mode gate co ban
- frontend co 2 gesture behavior:
  - `command mode`
  - `teleop mode`

### Test

- dang teleop thi gesture khong chen lenh
- dang mission thi teleop/gsture bi khoa theo rule da chot
- trong `gesture teleop mode`, ban tay mo dieu khien van toc lien tuc va `fist` dua van toc ve 0

### Exit criteria

- khong con 2 control plane danh nhau tren robot

## 14. Phase 7: Toi uu hoa hieu nang va UX

### Muc tieu

Lam cho trai nghiem su dung thuc te hon tren Mac M3.

### Cong viec

- neu can, dua inference sang Web Worker
- giam tan so infer neu browser nong
- them guidance tren UI:
  - dua tay vao vung detect
  - anh sang khuyen nghi
  - gesture duoc ho tro
- them am thanh hoac badge xac nhan command

### Deliverable

- giao dien su dung muot hon
- gesture panel duoc tach ro theo workflow tren Web UI, khong bi chon lan voi command text, teleop, va perception

### Exit criteria

- UI khong lag ro rang trong qua trinh infer va stream camera
- operator co the chuyen nhanh giua `Command`, `Teleop`, `Gesture`, va `Perception` ma khong can cuon trang dai

## 15. Thu tu implement de xuat

1. Phase 0
2. Phase 1
3. Phase 2
4. Phase 3
5. Phase 4
6. Phase 5
7. Phase 6
8. Phase 7

Khong nen nhay thang vao backend truoc khi wireframe va gesture detection chua on dinh, va cung khong nen mo `fetch_object` truoc khi arbitration voi teleop chua ro.

## 16. Tieu chi xac thuc toan bo

He thong gesture control duoc coi la dat muc MVP khi:

- webcam + wireframe chay on dinh tren browser
- 4 gesture duoc nhan biet o muc demo chap nhan duoc
- backend validate va route command dung
- khong co raw publish bo qua command contract
- khong co xung dot nghiem trong voi keyboard teleop
- gesture co the chay o 2 che do:
  - discrete command
  - continuous teleop
- `stop_robot` luon uu tien va dung duoc he thong

## 18. Trang thai hien tai

- `Phase 0`: DONE
- `Phase 1`: DONE
- `Phase 2`: DONE
- `Phase 3`: DONE
- `Phase 4`: DONE
- `Phase 5`: DONE
- `Phase 6`: IN_PROGRESS
- `Phase 7`: TODO

`Phase 6` hien tap trung vao arbitration day du giua:

- text / voice command qua LLM
- keyboard teleop qua WebSocket
- gesture command va gesture teleop lien tuc

## 17. Huong nang cap sau MVP

- them gesture de dieu khien arm:
  - `open_gripper`
  - `close_gripper`
  - `stow_arm`
  - `ready_arm`
- them profile gesture theo mode:
  - navigation mode
  - manipulation mode
- them gesture calibration theo nguoi dung
- them browser-side logging cho false positive

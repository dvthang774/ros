# Plan: Camera-Based Object Following

## 1. Muc tieu

Tai lieu nay dinh nghia bai toan:

- camera xac dinh mot vat the muc tieu
- robot uoc luong vi tri tuong doi cua vat the
- robot di chuyen de giu vat the trong tam nhin va bam theo vat the do

Day la bai toan `visual following` hoac `target following`, khac voi:

- `fetch_object`: di den vung tim kiem, dinh vi vat, roi gap
- `go_to_waypoint`: di den mot diem co toa do da biet truoc
- `gesture teleop`: nguoi dung dieu khien truc tiep

Trong bai toan nay, muc tieu co the di chuyen, va goal cua robot duoc cap nhat lien tuc theo camera feed.

## 2. Dinh nghia bai toan

### 2.1. Dau vao

- RGB image hoac RGB-D image tu camera gan tren robot
- ten vat the can bam theo:
  - vi du: `coc`
  - `chai`
  - `nguoi`
- optional:
  - mau sac muc tieu
  - kich thuoc du kien
  - class label

### 2.2. Dau ra

- trang thai perception:
  - `target_detected`
  - `target_lost`
  - `target_too_close`
  - `target_out_of_range`
- target estimate trong he toa do robot:
  - `frame_id`
  - `x`
  - `y`
  - `z`
  - `confidence`
- lenh van toc local cho mobile base:
  - linear velocity
  - angular velocity

### 2.3. Tieu chi thanh cong

He thong duoc xem la dat bai toan neu:

- robot phat hien dung vat the muc tieu
- robot quay dung huong ve phia vat the
- robot tien toi khi vat the o xa hon khoang cach mong muon
- robot dung lai hoac chi vi chinh nho khi vat the da nam trong vung bam theo muc tieu
- khi mat muc tieu, robot dung an toan hoac chuyen sang che do tim lai

## 3. Pham vi

### 3.1. Trong pham vi

- 1 camera phia truoc hoac camera tren cao nhin ve phia truoc
- 1 muc tieu tai mot thoi diem
- bam theo trong khong gian cuc bo quanh robot
- local control dua tren camera va khoang cach depth

### 3.2. Ngoai pham vi o phase dau

- multi-object tracking day du
- re-identification khi vat the bi che khuat lau
- navigation global tren map de duoi theo muc tieu o khoang xa
- grasping vat the
- prediction chuyen dong phuc tap

## 4. Kien truc de xuat

### 4.1. Quan diem kien truc

`Object following` khong nen di qua `move_base` o loop trong cung. Ly do:

- `move_base` hop voi goal 2D tuong doi on dinh hon la goal thay doi lien tuc moi frame
- bai toan follow can response nhanh
- can local feedback loop theo image va depth

Vi vay, nhanh va dung hon la tach thanh 2 lop:

- lop perception:
  - phat hien vat the
  - tracking qua frame
  - uoc luong target pose
- lop follower controller:
  - doi target pose thanh `cmd_vel`
  - xu ly mat muc tieu
  - xu ly nguong dung

### 4.2. Node de xuat

- `object_localizer.py`
  - nang cap tu mock thanh detector that
  - xuat object pose lien tuc
- `target_follower.py`
  - node moi
  - nhan target pose
  - publish `cmd_vel` hoac gui command qua `task_dispatcher`
- optional `follow_manager.py`
  - node nho de nhan lenh `start_follow` va `stop_follow`
  - quan ly state machine

## 5. Luong du lieu de xuat

```text
camera RGB/RGB-D
  -> detector + tracker
  -> target pose in camera frame
  -> TF transform sang base_link
  -> target_follower
  -> /cmd_vel
  -> mobile base
```

Neu can giu dung style contract hien co cua repo:

```text
backend/Web UI
  -> /mission_cmd hoac /follow_cmd
  -> follow manager
  -> /vision_cmd
  -> /vision/target_pose
  -> target_follower
  -> /cmd_vel_mux/input/teleop
```

## 6. Contract de xuat

### 6.1. Follow command topic

Nen them topic moi:

- `/follow_cmd`
- `/follow_status`

Ly do:

- tranh tron logic voi `fetch_object`
- de tach `follow` khoi `navigation`
- de giam phuc tap trong `mission_orchestrator.py`

### 6.2. Payload cho `/follow_cmd`

```json
{
  "command_id": "follow-001",
  "intent": "follow_object",
  "parameters": {
    "target_object": "coc",
    "target_color": "red",
    "desired_distance_m": 0.8,
    "max_linear_speed": 0.15,
    "max_angular_speed": 0.8,
    "lost_timeout_sec": 2.0
  },
  "priority": "normal",
  "source": "web-ui",
  "timestamp": "2026-07-25T10:00:00Z"
}
```

### 6.3. Payload cho `/vision/target_pose`

Co the mo rong contract hien co thanh:

```json
{
  "command_id": "vision-follow-001",
  "target_object": "coc",
  "frame_id": "base_link",
  "position": {
    "x": 1.15,
    "y": -0.10,
    "z": 0.72
  },
  "bbox": {
    "cx": 402,
    "cy": 201,
    "w": 96,
    "h": 124
  },
  "tracking_id": "track-7",
  "confidence": 0.91,
  "updated_at": "2026-07-25T10:00:01Z"
}
```

### 6.4. Payload cho `/follow_status`

```json
{
  "command_id": "follow-001",
  "state": "running",
  "message": "tracking target",
  "target_visible": true,
  "distance_m": 1.15,
  "bearing_rad": -0.08,
  "updated_at": "2026-07-25T10:00:01Z"
}
```

## 7. Thuat toan perception

### 7.1. Phase dau: detector don gian

Neu can MVP nhanh, co 3 muc:

1. Mau sac + contour
2. Zero-shot detector hoac model object detection co san
3. RGB-D detector + depth sampling

Voi stack hien tai, huong hop ly nhat la:

- nhan bbox tu detector tren RGB
- lay khoang cach depth tai tam bbox
- suy ra target pose trong frame camera
- doi sang `base_link`

### 7.2. Uoc luong target pose

Can toi thieu:

- `bbox center x`
- `bbox center y`
- `depth z`
- camera intrinsics
- TF `camera_link -> base_link`

Tu do tinh:

- `object_pose_camera`
- `object_pose_base_link`

Robot follow nen uu tien:

- `x`: khoang cach phia truoc
- `y`: do lech trai/phai

Co the bo qua `z` o phase mobile-base-only.

### 7.3. Tracking qua frame

De tranh detector nhay bbox tung frame, nen co tracker:

- ByteTrack
- SORT
- tracker nhe dua tren bbox gan nhat

MVP co the dung logic don gian:

- neu frame moi co bbox cung class va tam bbox gan bbox cu nhat
- thi xem do la cung 1 target

## 8. Thuat toan control follow

### 8.1. Bien dieu khien

Tu target pose trong `base_link`:

- `distance_error = x - desired_distance_m`
- `heading_error = atan2(y, x)`

### 8.2. Luat dieu khien co ban

```text
linear_x = k_linear * distance_error
angular_z = k_angular * heading_error
```

Sau do clamp:

- `linear_x` vao `[-max_linear_speed, max_linear_speed]`
- `angular_z` vao `[-max_angular_speed, max_angular_speed]`

### 8.3. Vung chet

Can co deadband de robot khong rung:

- neu `abs(distance_error) < distance_tolerance`
  - dat `linear_x = 0`
- neu `abs(heading_error) < heading_tolerance`
  - dat `angular_z = 0`

### 8.4. Rule uu tien quay truoc

Neu vat the lech goc lon, khong nen vua lao toi vua quay manh. Nen them rule:

- neu `abs(heading_error) > heading_large_threshold`
  - giam `linear_x`
  - hoac dat `linear_x = 0`
  - uu tien quay can chinh lai

### 8.5. Dieu kien dung

Robot dung bam theo khi:

- operator gui `stop_follow`
- target bi mat qua `lost_timeout_sec`
- khoang cach nho hon `min_safe_distance_m`
- confidence duoi nguong qua nhieu frame

## 9. State machine de xuat

```text
idle
  -> searching
  -> tracking
  -> aligned
  -> following
  -> lost
  -> reacquiring
  -> stopped
```

### 9.1. Y nghia

- `idle`
  - chua co lenh follow
- `searching`
  - da nhan lenh, dang doi detector thay target
- `tracking`
  - target dang visible
- `aligned`
  - goc lech da nho
- `following`
  - robot dang gui velocity de bam theo
- `lost`
  - target bien mat tam thoi
- `reacquiring`
  - quay nhe hoac dung cho detector tim lai
- `stopped`
  - ket thuc hoac fail-safe

## 10. Safety

### 10.1. Bat buoc

- gioi han toc do thap o phase dau
- neu khong co target moi trong `lost_timeout_sec` thi dung robot
- neu depth nho hon `min_safe_distance_m` thi dung robot
- neu camera feed mat hoac depth invalid thi dung robot
- `stop_robot` phai override tat ca

### 10.2. Khong duoc bo qua

- vat the muc tieu co the dung sat robot
- bbox dung nhung depth sai
- depth dung nhung bbox nham class
- target ra khoi frame
- target bi che mot phan

## 11. Tich hop voi repo hien tai

### 11.1. Thanh phan co the tai su dung

- `object_localizer.py`
  - giu vai tro perception node
- `task_dispatcher.py`
  - co the tai su dung neu phase dau muon publish velocity qua command layer
- Web UI camera panel
  - dung de debug detector
- `control_mode_service.py`
  - dung de arbitration voi teleop

### 11.2. Thanh phan can them

- `target_follower.py`
- contract `follow_object`
- `follow_cmd` va `follow_status`
- endpoint backend:
  - `POST /api/follow/start`
  - `POST /api/follow/stop`
  - optional `GET /api/follow/status`

### 11.3. Khuyen nghi thuc te

Cho phase robot that, nen de `target_follower.py` publish thang `Twist` vao topic teleop mux hien tai thay vi ep no di qua `move_base`.

## 12. Lo trinh xay dung

### Phase 1: Mock follow

Muc tieu:

- khong can detector that
- object pose gia lap thay doi theo kich ban

Can lam:

- tao `target_follower.py`
- publish target pose mock vao `/vision/target_pose`
- follower doi target pose thanh `cmd_vel`
- verify robot quay va tien/lui dung logic

Tieu chi dat:

- robot quay ve huong target
- robot dung khi target nam trong desired distance

### Phase 2: Single-frame detection

Muc tieu:

- dung camera that
- detect mot class object trong tung frame

Can lam:

- thay mock trong `object_localizer.py` bang detector that
- publish bbox + depth + pose
- chua can tracker tot

Tieu chi dat:

- target pose publish on dinh o tan so toi thieu chap nhan duoc

### Phase 3: Tracking + smoothing

Muc tieu:

- giam rung bbox
- giam giat lenh velocity

Can lam:

- them tracker
- them low-pass filter cho pose hoac velocity
- them deadband va rate limit

Tieu chi dat:

- robot follow mem hon
- khong giat manh khi bbox dao nhe

### Phase 4: Backend and UI

Muc tieu:

- operator bat/tat follow tu Web UI
- thay status ro rang

Can lam:

- them route backend
- them panel follow:
  - target object
  - desired distance
  - stop button
  - status

Tieu chi dat:

- operator bat follow va dung follow an toan tu Web UI

### Phase 5: Safety and field test

Muc tieu:

- test trong khong gian that
- kiem tra arbitration voi keyboard/gesture teleop

Can lam:

- gioi han speed
- emergency stop
- lost-target behavior
- log lai cac case fail

Tieu chi dat:

- khong co va cham trong test co giam sat

## 13. Test cases can co

### T-1. Target o chinh giua frame

Mong doi:

- robot tien thang

### T-2. Target lech trai

Mong doi:

- robot quay trai
- neu lech lon thi uu tien quay truoc

### T-3. Target lech phai

Mong doi:

- robot quay phai

### T-4. Target qua gan

Mong doi:

- robot dung
- optional lui nhe neu vuot `min_safe_distance_m`

### T-5. Target bien mat

Mong doi:

- robot dung trong `lost_timeout_sec`
- state chuyen `lost`

### T-6. Depth invalid

Mong doi:

- robot khong tien toi mu

### T-7. Teleop takeover

Mong doi:

- keyboard hoac gesture teleop co the cat follow ngay

## 14. KPI de danh gia

- detection rate
- target pose update rate
- follow latency end-to-end
- so lan mat target trong 1 phut
- do lech khoang cach trung binh so voi `desired_distance_m`
- do lech goc trung binh so voi tam camera

## 15. Ket luan

Bai toan nay nen duoc trien khai nhu mot `local visual servoing loop`, khong nen dong khung nhu navigation den goal co dinh.

Huong dung cho repo hien tai la:

1. nang `object_localizer.py` tu mock thanh detector xuat pose lien tuc
2. them `target_follower.py` de doi target pose thanh `cmd_vel`
3. them command contract va backend route rieng cho `follow_object`
4. sau khi local follow on dinh moi tinh den viec ghep voi mission cap cao hon

Neu lam theo thu tu nay, bai toan se de test, de co lap loi, va khop voi kien truc ROS hien co cua repo.

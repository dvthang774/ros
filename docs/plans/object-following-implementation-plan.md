# Implementation Plan: Camera-Based Object Following

## 1. Muc tieu

Tai lieu nay chuyen hoa ban design `Camera-Based Object Following` thanh ke hoach trien khai theo tung phase, de co the lap trinh, test, va nghiem thu tren repo hien tai.

Muc tieu ky thuat:

- phat hien mot vat the muc tieu bang camera
- uoc luong vi tri tuong doi cua vat the trong `base_link`
- dieu khien mobile base bam theo vat the o toc do thap, an toan
- dung an toan khi mat target, depth loi, hoac operator takeover

## 2. Nguyen tac trien khai

### 2.1. Nguyen tac kien truc

- khong dua loop follow qua `move_base`
- follower publish local velocity truc tiep
- perception va control tach thanh hai node rieng
- command contract rieng cho `follow_object`
- moi phase phai demo doc lap duoc

### 2.2. Nguyen tac dieu khien

- phase dau dung `P-controller`
- phase sau nang cap len `PD-controller` cho `angular_z`
- ap dung `rotate-first priority`
- co deadband, speed clamp, timeout, va rate limit

### 2.3. Nguyen tac perception

- phase dau co the mock target pose
- sau do moi them detector that
- tracking phai co smoothing; khong dung bbox nearest-neighbor lau dai
- phase on dinh nen uu tien `SORT` + `Kalman Filter`

## 3. Hien trang repo

Da co:

- `robot/scripts/perception/object_localizer.py`
- `robot/scripts/bridge/task_dispatcher.py`
- `backend/app/routes/camera.py`
- `backend/app/services/control_mode_service.py`
- camera stream qua backend/Web UI
- command contract dang theo `std_msgs/String` JSON envelope

Chua co:

- `target_follower.py`
- `follow_cmd` / `follow_status`
- backend route cho follow
- tracker that
- detector that cho object following

## 4. Definition of Done

Use case duoc xem la dat khi:

1. Operator bat `follow_object` tu Web UI hoac API.
2. Perception xac dinh duoc target pose lien tuc trong `base_link`.
3. Robot quay dung huong va giu khoang cach mong muon voi target.
4. Robot khong lao mu khi mat target hoac depth invalid.
5. Keyboard teleop hoac `stop_robot` co the cat follow ngay lap tuc.
6. Follow loop chay on dinh tren robot that o toc do da gioi han.

## 5. Phase 0: Baseline va instrumentation

Status hien tai: `completed`

### Muc tieu

Chot baseline ky thuat truoc khi viet follower.

### Cong viec

- xac minh topic camera that dang dung:
  - compressed RGB
  - depth image
  - camera info
- xac minh TF:
  - `base_link` hoac `base_footprint`
  - `camera_link` hoac frame camera that dung
- xac minh topic velocity ma robot nhan:
  - thuong la `/cmd_vel_mux/input/teleop`
- chot tan so loop mong muon:
  - perception: `10-15 Hz` MVP
  - follower: `15-30 Hz`
- them logging field co cau truc cho:
  - target visible
  - target distance
  - heading error
  - velocity output

### File du kien dong vao

- [docs/plans/camera-object-following-plan.md](/Users/admin/Desktop/ROS/docs/plans/camera-object-following-plan.md:1)
- [robot/scripts/perception/object_localizer.py](/Users/admin/Desktop/ROS/robot/scripts/perception/object_localizer.py:1)

### Deliverable

- bang xac nhan sensor/topic/frame
- profile tan so muc tieu cho loop

### Exit criteria

- camera, depth, TF, va cmd_vel path deu da ro rang

## 6. Phase 1: Mock follow loop

Status hien tai: `completed`

### Muc tieu

Dung target pose mock de xac minh control loop truoc khi dua detector that vao.

### Cong viec

- tao `robot/scripts/navigation/target_follower.py`
- follower subscribe:
  - `/follow_cmd`
  - `/vision/target_pose`
- follower publish:
  - `/follow_status`
  - `Twist` vao topic velocity da chot
- them state machine toi thieu:
  - `idle`
  - `searching`
  - `tracking`
  - `lost`
  - `stopped`
- cho `object_localizer.py` hoac script test publish target pose mock thay doi theo kich ban
- implement P-controller co:
  - `distance_error`
  - `heading_error`
  - speed clamp
  - deadband
  - lost timeout
- implement `rotate-first priority`

### Pham vi ky thuat

Chua can backend route moi. Co the test bang `rostopic pub`.

### Test scenario

- target chinh giua va xa
- target lech trai
- target lech phai
- target qua gan
- target bien mat

### Deliverable

- [robot/scripts/navigation/target_follower.py](/Users/admin/Desktop/ROS/robot/scripts/navigation/target_follower.py:1)
- launch test cho mock follow

### Exit criteria

- robot hoac simulator quay/di dung theo target pose mock
- mat target thi dung trong `lost_timeout_sec`

## 7. Phase 2: Contract va route backend

Status hien tai: `completed`

### Muc tieu

Day follow thanh mot capability chinh thuc trong stack.

### Cong viec

- mo rong [robot/config/contracts/command_contract.yaml](/Users/admin/Desktop/ROS/robot/config/contracts/command_contract.yaml:1)
  - them `follow_transport`
  - them `follow_status_transport`
  - them intent `follow_object`
  - them intent `stop_follow`
- them backend schemas cho follow request
- them service backend de publish `/follow_cmd`
- them route:
  - `POST /api/follow/start`
  - `POST /api/follow/stop`
  - optional `GET /api/follow/status`
- noi voi `control_mode_service.py` de arbitration voi:
  - keyboard teleop
  - gesture teleop
  - mission khac

### File du kien dong vao

- [backend/app/schemas.py](/Users/admin/Desktop/ROS/backend/app/schemas.py:1)
- [backend/app/routes](/Users/admin/Desktop/ROS/backend/app/routes:1)
- [backend/app/services](/Users/admin/Desktop/ROS/backend/app/services:1)
- [robot/config/contracts/command_contract.yaml](/Users/admin/Desktop/ROS/robot/config/contracts/command_contract.yaml:1)

### Deliverable

- API follow co the goi duoc tu backend

### Exit criteria

- goi API tao duoc command envelope dung contract
- follower nhan lenh bat/dung that

## 8. Phase 3: Detector that tren camera RGB-D

Status hien tai: `completed_baseline`

### Muc tieu

Thay target pose mock bang target pose that.

### Cong viec

- nang cap `object_localizer.py` tu mock sang detector that
- phase nay co the chon 1 trong 2 huong:
  - detector don gian theo color + contour cho `coc do`
  - MobileNet SSD / detector co class `cup`, `bottle`, `person`
- lay depth tai tam bbox hoac median depth trong ROI
- dung camera intrinsics de suy ra `object_pose_camera`
- transform sang `object_pose_base_link`
- publish them metadata:
  - bbox
  - confidence
  - target_object

### Khuyen nghi ky thuat

Neu muc tieu phase nay la demo nhanh tren lab:

- `red cup`: uu tien color segmentation + contour

Neu muc tieu la general object following:

- uu tien detector class-based

### Deliverable

- `object_localizer.py` xuat target pose that trong `base_link`

### Exit criteria

- target pose update deu trong test scene don gian
- robot khong con phu thuoc pose mock

### Xac nhan ngay 2026-07-31

- `yellow_box` da di duoc het chuoi:
  - `POST /api/follow/start`
  - `/follow_cmd`
  - `/vision_cmd`
  - `object_localizer.py` detect target that
  - `target_follower.py` nhan `/vision/target_pose`
- Da quan sat duoc `Tracking target x=1.78 y=0.58 vx=0.15 wz=0.44` tren Ubuntu ROS runtime.
- Van con mat target sau vai giay, nen Phase 4 tiep tuc la uu tien tiep theo.

## 9. Phase 4: Tracking va smoothing

Status hien tai: `in_progress`

### Muc tieu

Lam cho target pose va motion output mem, it giat.

### Cong viec

- them tracker cho bbox:
  - uu tien `SORT`
- dung `Kalman Filter` cua SORT de:
  - du doan bbox frame ke tiep
  - bridge cac khoang occlusion ngan
- them target selection rule:
  - dung `tracking_id`
  - giu target dang follow thay vi chon bbox gan nhat
- them pose smoothing:
  - low-pass filter tren `x`, `y`
  - hoac low-pass tren `linear_x`, `angular_z`
- them stale-data rule:
  - neu target pose cu qua `stale_timeout_sec`
  - xem nhu lost

### Luu y

Day la phase nen dua feedback cua anh vao thuc te:

- nearest bbox matching khong du on dinh
- `SORT` la diem can bang hop ly giua chat luong va tai nguyen CPU

### Deliverable

- perception + tracking on dinh trong scene co nhieu object gan nhau

### Exit criteria

- target khong nhay lung tung giua hai object cung class
- occlusion ngan khong lam robot dung giat ngay

### Tien do ngay 2026-07-31

- Da them `target_hold_timeout_sec` trong `object_localizer.py` de giu detection ngan han khi target bi che mat trong khoang ngan.
- Da them detector profile cho:
  - `yellow_box`
  - `red_flag`
- Da xac nhan `/vision/target_pose` publish target that voi metadata:
  - `bbox`
  - `confidence`
  - `debug.detected_color`
  - `debug.detected_shape`
- Da them ROI gating va debug camera window:
  - ROI mau cam
  - chi publish detection de follower dieu khien khi tam bbox nam trong ROI
  - co the bat tren Ubuntu bang `FOLLOW_SHOW_DEBUG_WINDOW=true` va `FOLLOW_REQUIRE_TARGET_IN_ROI=true`
- Van chua co `SORT` / `Kalman Filter`, nen phase nay van tiep tuc o muc `in_progress`.

## 10. Phase 5: Nang cap control tu P len PD

Status hien tai: `partially_completed`

### Muc tieu

Giam overshoot va giam lac lu khi robot that di chuyen.

### Cong viec

- bo sung dao ham cho `heading_error`
- optional bo sung dao ham cho `distance_error`
- them smooth derivative:
  - dung filtered derivative
  - tranh noise lam `angular_z` rung
- them anti-oscillation rule:
  - giam `linear_x` khi `abs(heading_error)` lon
  - clamp derivative kick
- tune gain:
  - `Kp_heading`
  - `Kd_heading`
  - `Kp_distance`
- do log:
  - heading error
  - d(error)/dt
  - output command

### Khuyen nghi ky thuat

Tren Kobuki, uu tien:

- `PD` cho quay
- `P` hoac `PI` rat nhe cho tien/lui

Khong nen tang do phuc tap som qua cho linear loop neu depth noise con cao.

### Deliverable

- bo dieu khien on dinh hon tren robot that

### Exit criteria

- giam ro overshoot
- robot it lac trai/phai hon phase 1

## 11. Phase 6: UI va operational workflow

Status hien tai: `completed_minimal`

### Muc tieu

Cho operator bat/tat follow va theo doi state ro rang.

### Cong viec

- them panel follow tren Web UI:
  - target object
  - desired distance
  - max speed
  - start
  - stop
  - live status
- hien:
  - target visible
  - distance
  - bearing
  - state
- optional:
  - overlay bbox len camera panel
  - hien `tracking_id`
- log conflict voi teleop tren UI

### File du kien dong vao

- [backend/app/templates/index.html](/Users/admin/Desktop/ROS/backend/app/templates/index.html:1)
- [backend/app/static/app.js](/Users/admin/Desktop/ROS/backend/app/static/app.js:1)
- [backend/app/static/app.css](/Users/admin/Desktop/ROS/backend/app/static/app.css:1)

### Deliverable

- workflow operator day du tu browser

### Exit criteria

- khong can `rostopic pub` de demo follow nua

## 12. Phase 7: Safety hardening

Status hien tai: `completed_baseline`

### Muc tieu

Lam cho he thong an toan truoc khi test dai hon tren robot that.

### Cong viec

- stop ngay khi:
  - target lost qua timeout
  - depth invalid
  - camera stream fail
  - stale target pose
- arbitration voi:
  - keyboard teleop
  - gesture teleop
  - `stop_robot`
- gioi han:
  - max linear speed
  - max angular speed
  - max command age
- them watchdog:
  - neu follower khong co fresh target pose thi publish zero Twist
- them startup rule:
  - khong bat follow neu camera/depth/TF chua ready

### Deliverable

- checklist an toan va watchdog da co

### Exit criteria

- tat ca fail path deu dua robot ve zero velocity

### Tien do ngay 2026-07-31

- Da co rule:
  - mat target qua timeout thi dung
  - stale image thi reject detection
  - target ngoai ROI thi khong cho follower nhan target pose moi
- Da them operational session script tren Ubuntu de bat runtime theo profile va tham so an toan ma khong can sua tay node launch.

## 13. Phase 8: Field test tren robot that

Status hien tai: `pending`

### Muc tieu

Validate he thong ngoai simulator va ngoai kich ban mock.

### Bai test can co

1. target dung yen giua frame
2. target di cham trai -> phai
3. target di cham ra xa -> lai gan
4. target bi che mot phan trong thoi gian ngan
5. target bien mat hoan toan
6. operator takeover bang teleop
7. do sang thay doi nhe

### KPI

- tan so detect on dinh
- tan so target pose
- latency end-to-end
- sai so khoang cach trung binh
- so lan mat target/phut
- so lan stop safety kich hoat

### Deliverable

- bang ket qua test va gain da tune

### Exit criteria

- demo follow that lap lai duoc nhieu lan khong va cham

## 14. Thu tu implement de xuat

Neu muc tieu la co ket qua nhanh nhat:

1. Phase 0
2. Phase 1
3. Phase 2
4. Phase 3
5. Phase 7
6. Phase 8

Neu muc tieu la chat luong motion tot hon:

1. Phase 0
2. Phase 1
3. Phase 3
4. Phase 4
5. Phase 5
6. Phase 7
7. Phase 8

Khuyen nghi thuc te cho repo nay:

1. Phase 0
2. Phase 1
3. Phase 2
4. Phase 3
5. Phase 4
6. Phase 7
7. Phase 8
8. Phase 5 tune sau khi da co du lieu that
9. Phase 6 sau khi core loop da on dinh

Ly do:

- khong nen viet UI som hon control loop
- khong nen tune PD truoc khi target pose that chua on dinh

## 15. Risk register

### R-1. Depth rung

Anh huong:

- linear control dao dong

Huong giam thieu:

- median depth ROI
- low-pass filter
- deadband

### R-2. TF sai

Anh huong:

- target pose lech, robot follow sai huong

Huong giam thieu:

- verify `tf_echo`
- do lai extrinsic camera

### R-3. Hai object cung class

Anh huong:

- target nhay object

Huong giam thieu:

- tracking id
- SORT
- explicit target locking

### R-4. Derivative noise

Anh huong:

- angular velocity rung

Huong giam thieu:

- filtered derivative
- clamp `angular_z`

### R-5. Teleop conflict

Anh huong:

- tranh quyen dieu khien

Huong giam thieu:

- control mode arbitration
- stop and handover rule

## 16. Ket luan

Ke hoach trien khai hop ly nhat cho repo hien tai la:

- dung Python ROS node tieu chuan cho `target_follower.py`
- giu control loop don gian o phase dau
- dua perception that vao som
- sau do moi them `SORT`, `Kalman`, va `PD tuning`

No vua khop kien truc repo, vua giam rui ro, va de debug theo dung tung lop perception -> control -> backend/UI -> field test.

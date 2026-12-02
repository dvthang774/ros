# Jupyter Robot + Navigation + Computer Vision Integration Plan

## 1. Muc tieu

Trong tai lieu nay, `Jupyter` la ten robot Kobuki cua anh, khong phai Jupyter Notebook.

Muc tieu la xay workflow cho robot `Jupyter` thuc hien kich ban:

`Lenh ngon ngu tu nhien -> mission planning -> front depth-scan mapping/localization -> navigation -> computer vision -> grasp orchestration -> return home`

Kich ban muc tieu:

1. User ra lenh: `Lay cai coc tren ban`
2. FastAPI/Ollama parse intent thanh `fetch_object`
3. Robot `Jupyter` di toi khu vuc ban
4. He thong vision tim coc va uoc luong vi tri 3D
5. Canh tay thuc hien reach + grasp
6. Robot quay ve vi tri goc
7. Dat vat va ket thuc task

## 2. Dinh nghia he thong

### 2.1. Thanh phan chinh

- `Web UI`
- `FastAPI backend`
- `Ollama intent parser`
- `ROS bridge`
- `task_dispatcher.py`
- `mission_orchestrator.py`
- `navigator_adapter.py`
- `object_localizer.py`
- `arm controller`

### 2.2. Vai tro cua robot Jupyter

Robot `Jupyter` la robot mobile base trung tam cua he thong:

- nhan command qua ROS
- hien tai dung front depth-scan tu camera de lap map va localization co ban
- dieu huong den search zone
- dung camera/depth + vision de tim vat
- dua pose vat cho arm grasping
- quay ve diem `home`

## 3. Kien truc tong the

### 3.1. Control plane

- `Web UI`
- `FastAPI backend`
- `Ollama parser`
- `ROS bridge`
- `Task dispatcher / mission orchestrator`

### 3.2. Navigation plane

- front depth-scan
- map building
- localization
- route goals / named waypoints
- `move_base` hoac navigator runtime
- return-home logic

### 3.3. Vision plane

- RGB/depth stream
- object detection
- depth-to-3D lifting
- transform object pose vao `base_link`
- optional `LingBot-Map` / foundation model branch

### 3.4. Manipulation plane

- pre-grasp alignment
- arm IK
- trajectory generation
- gripper close
- lift/stow

## 4. Nguyen tac thiet ke

- Tach `mission intent`, `navigation`, `vision`, `arm control` thanh cac module rieng.
- `task_dispatcher.py` giu vai tro low-level executor.
- Full mission `fetch_object` nen nam trong `mission_orchestrator.py`.
- Nguon `/scan` hien tai la front depth-scan tu camera, khong phai LiDAR 360 do.
- Vision la nguon chinh cho object pose.
- Moi subsystem phai co fallback neu subsystem khac fail.
- Khong dua `LingBot-Map` vao critical path ban dau neu baseline vision chua on.

## 5. Kich ban he thong de xay

## 5.1. Mission command

Command JSON de xuat:

```json
{
  "command_id": "cmd-fetch-001",
  "intent": "fetch_object",
  "parameters": {
    "target_object": "coc",
    "target_location_hint": "tren ban",
    "search_waypoint": "table_zone",
    "dropoff_waypoint": "home"
  },
  "priority": "normal",
  "source": "web-ui"
}
```

## 5.2. State machine fetch_object

Trang thai de xuat:

1. `accepted`
2. `navigating_to_search_zone`
3. `searching_object`
4. `localizing_object_pose`
5. `transforming_target_pose`
6. `pregrasping`
7. `grasping`
8. `lifting_object`
9. `returning_home`
10. `placing_object`
11. `completed`
12. `failed`

## 6. Front depth-scan, map va navigation plan

## 6.1. Muc tieu

Robot `Jupyter` can:

- dung front depth-scan de xay map o muc co ban
- localization on dinh tren map da co
- nhan waypoint / pose command
- di den vi tri muc tieu
- quay ve `home`

## 6.2. Nguon scan trong he thong

`/scan` hien tai duoc tao tu camera depth phia truoc, khong phai LiDAR 360 do.

Nguon scan nay co the dung cho:

- SLAM khi tao map ban dau
- localization khi robot dang chay
- obstacle awareness phia truoc cho navigation

Nhung no co han che:

- chi thay tot phia truoc robot
- de tao vung mu o hai ben va phia sau
- do tin cay thap hon LiDAR 360 do that su cho navigation rong

Neu can he thong on dinh hon trong khong gian lon hoac route phuc tap, nen nang cap len LiDAR 360 do that su.

## 6.3. Du lieu va topics can co

- scan topic, vi du:
  - `/scan`
- odometry:
  - `/odom`
- TF:
  - `map -> odom -> base_link`
- velocity output:
  - `/mobile_base/commands/velocity`

## 6.4. Pipeline navigation de xuat

### Buoc 1: Tao map bang front depth-scan

- chay slam package phu hop voi ROS Kinetic
- dieu khien robot di quanh khong gian
- luu map thanh:
  - `map.yaml`
  - `map.pgm`

Luu y:

- can di chuyen cham
- can doi huong robot nhieu de camera depth quet duoc nhieu huong
- khong ky vong chat luong map ngang LiDAR 360 do

### Buoc 2: Localization

- nap `map.yaml`
- chay `amcl`
- xac minh pose cua robot tren map

### Buoc 3: Route va navigator

- chot named waypoints:
  - `home`
  - `table_zone`
  - `drop_zone`
- adapter route doi tu ten waypoint sang pose
- gui goal sang `move_base`

### Buoc 4: Return-home

- luu waypoint `home`
- sau khi mission xong hoac fail, robot quay ve `home`

## 6.5. Interface navigation de xuat

### Command input

- `go_to_pose`
- `go_to_waypoint`
- `return_home`

### Status output

```json
{
  "command_id": "cmd-nav-001",
  "state": "running",
  "phase": "navigating_to_search_zone",
  "message": "Moving to waypoint table_zone"
}
```

## 6.6. Cong viec

- Xac minh topic `/scan` that su cua robot va nguon tao scan.
- Xac minh co `map`, `amcl`, `move_base`.
- Tao file waypoint config.
- Viet `navigator_adapter.py`:
  - nhan waypoint name
  - doi thanh pose
  - gui goal sang navigator
- Them timeout va cancel.
- Them `return_home` command.

## 7. Computer vision plan

## 7.1. Muc tieu

Tim vat the muc tieu va sinh ra pose 3D dung duoc cho pre-grasp.

## 7.2. Hai tang vision

### Baseline path

- detect vat the trong anh RGB
- lay depth tai bbox center hoac mask center
- tinh `object_pose_camera`
- transform sang `object_pose_base_link`
- optional: transform them sang `object_pose_map` neu can luu semantic vi tri tren ban do

### Advanced path

- `LingBot-Map` hoac foundation model 3D
- semantic query theo text
- object grounding + scene reasoning

## 7.3. Interface de xuat

### Topic / service output

```json
{
  "target_object": "coc",
  "frame_id": "base_link",
  "position": {
    "x": 0.52,
    "y": -0.08,
    "z": 0.74
  },
  "confidence": 0.84
}
```

Y nghia he toa do:

- `map`: dung cho localization va route cua mobile base
- `camera_link`: he trung gian cua sensor
- `base_link`: he muc tieu cho manipulation va IK

Luong dung la:

1. navigation biet `robot_pose_map`
2. vision suy ra `object_pose_camera`
3. TF transform ra `object_pose_base_link`
4. neu can semantic memory, tiep tuc suy ra `object_pose_map`
5. manipulation chi nen dung `object_pose_base_link`

## 7.4. Cong viec

- Chot camera topics that su.
- Chot TF chain:
  - `camera_link -> base_link`
- Viet baseline detector bridge.
- Viet object pose publisher.
- Them mode `vision_debug` de visualize bbox, depth, object pose.

## 8. Runtime decomposition de xuat

## 8.1. FastAPI

FastAPI chi nen:

- parse natural language
- validate command
- publish command
- expose status/history cho Web UI

## 8.2. Task dispatcher

`task_dispatcher.py` hien tai nen giu cho:

- stop
- cancel
- move_linear
- rotate

va lam low-level executor thay vi om full mission `fetch_object`.

## 8.3. Mission orchestrator

Can them mot node moi:

- `mission_orchestrator.py`

Node nay se:

- nhan `fetch_object`
- goi navigator
- doi vision target
- goi arm controller
- goi return-home
- publish mission status

## 8.4. Vision node

- `object_localizer.py`
- input:
  - RGB/depth
  - target object name
- output:
  - object pose trong `base_link`

## 8.5. Navigation adapter

- `navigator_adapter.py`
- input:
  - waypoint name / pose
- output:
  - active route status
  - success/failure

## 9. Phase implementation

Trang thai phase:

- `DONE`: da hoan thanh hoac da co implementation co ban
- `IN_PROGRESS`: dang co nen tang, can mo rong them
- `PENDING`: chua implement

## Phase 0: Existing foundation

### Status

`DONE`

### Muc tieu

Co command path co ban tu Web UI/FastAPI/Ollama sang ROS cua robot `Jupyter`.

### Da co

- Web UI
- FastAPI backend
- Ollama intent parser
- ROS bridge connectivity
- `task_dispatcher.py`
- low-level commands:
  - `stop_robot`
  - `move_linear`
  - `rotate`
- odometry-based distance movement

### Deliverable

- text command -> parsed JSON -> ROS topic -> motion/status

## Phase 1: Front depth-scan mapping foundation

### Status

`IN_PROGRESS`

### Muc tieu

Co map su dung duoc cho khu vuc robot `Jupyter` van hanh bang nguon `/scan` tu camera depth phia truoc.

### Cong viec implement

- Xac minh topic `/scan` that su va xac dinh no den tu camera depth
- Chon slam package phu hop voi ROS Kinetic
- Chay mapping session cho khu test
- Luu file:
  - `map.yaml`
  - `map.pgm`
- Tao launch file cho mapping neu can
- Tao script health-check cho `/scan`, `/odom`, `/map`
- Xac minh map hien thi duoc tren RViz

### Deliverable

- `map.yaml`
- `map.pgm`
- mo ta cach tao map
- `lidar_mapping.launch`
- `check_lidar_mapping_health.sh`

### Exit criteria

- Robot co map co the nap lai duoc
- map du dung cho khu test `home -> table_zone -> drop_zone`
- team da chap nhan day la front depth-scan mapping, khong phai LiDAR 360 do

## Phase 2: Localization + navigation stack

### Status

`IN_PROGRESS`

### Muc tieu

Robot localization on dinh va co the di toi waypoint dat ten san.

### Cong viec implement

- Nap `map.yaml`
- Chay `amcl`
- Xac minh TF:
  - `map -> odom -> base_link`
- Chay `move_base`
- Tao `waypoints.yaml`
- Them waypoint:
  - `home`
  - `table_zone`
  - `drop_zone`

### Deliverable

- localization launch
- navigation bringup launch
- `waypoints.yaml`

### Exit criteria

- Robot di toi `table_zone`
- Robot quay ve `home`
- trang thai navigation co the theo doi duoc

## Phase 3: Navigation adapter

### Status

`IN_PROGRESS`

### Muc tieu

Co mot node trung gian nhan lenh route cap cao va goi navigator.

### Cong viec implement

- Viet `navigator_adapter.py`
- Input:
  - `go_to_waypoint`
  - `go_to_pose`
  - `return_home`
- Output:
  - `/navigation_status`
- Them timeout va cancel

### Deliverable

- `navigator_adapter.py`
- route status topic
- config doc waypoint

### Exit criteria

- FastAPI/ROS co the goi waypoint theo ten
- adapter tra ve success/failure ro rang

## Phase 4: Computer vision baseline

### Status

`IN_PROGRESS`

### Muc tieu

He thong co the lay object pose 3D cho `coc`.

### Cong viec implement

- Xac minh camera RGB/depth topics
- Xac minh TF:
  - `camera_link -> base_link`
- Viet `object_localizer.py`
- Detect target object
- Lay depth
- Tinh pose 3D trong `base_link`
- Publish:
  - `/vision/target_pose`
  - `/vision_status`

### Deliverable

- detector bridge
- object pose topic
- debug mode cho vision

### Exit criteria

- Co object pose 3D hop le cho `coc`
- Vision co confidence va status ro rang

## Phase 5: Mission orchestrator

### Status

`IN_PROGRESS`

### Muc tieu

Co state machine `fetch_object` ghep navigation va vision, chua can gap vat.

### Cong viec implement

- Viet `mission_orchestrator.py`
- Nhan lenh `fetch_object`
- Chuyen sang `table_zone`
- Kich hoat vision search
- Nhan target pose
- Publish `/mission_status`

### Deliverable

- `mission_orchestrator.py`
- mission state machine
- mission status topic

### Exit criteria

- Co the chay tu `accepted` den `approaching_object`
- Co xu ly fail neu khong tim thay object

## Phase 6: Arm integration

### Status

`PENDING`

### Muc tieu

Thuc hien reach/grasp/stow theo object pose da tim duoc.

### Cong viec implement

- Xac minh arm ROS interface
- Tao arm adapter
- Them IK bridge
- Them publisher `trajectory_msgs/JointTrajectory`
- Them feedback `/joint_states`
- Them pre-grasp -> grasp -> stow sequence
- Publish `/arm_status`

### Deliverable

- arm command adapter
- IK bridge
- `JointTrajectory` command path
- `joint_states` feedback path
- grasp status

### Exit criteria

- Canh tay thuc hien duoc cycle grasp co ban

## Phase 7: Return-home full loop

### Status

`PENDING`

### Muc tieu

Fetch mission hoan thanh full loop.

### Cong viec implement

- Sau grasp, goi `return_home`
- Thuc hien place object
- Ket thuc mission thanh `completed`

### Deliverable

- object pickup
- return home
- place object

### Exit criteria

- Full flow chay xong trong khu test kiem soat

## Phase 8: Advanced vision branch

### Status

`PENDING`

### Muc tieu

Thu `LingBot-Map` hoac foundation model 3D sau khi baseline da on.

### Cong viec implement

- Xac minh artifact `LingBot-Map`
- Benchmark voi baseline
- Dinh nghia fallback

### Deliverable

- benchmark report
- decision giu hoac bo `LingBot-Map`

### Exit criteria

- Chi dua vao main path neu no tot hon baseline ro rang

## 10. Topic va service de xuat

### Commands

- `/robot_task_cmd`
- `/mission_cmd`

### Status

- `/robot_task_status`
- `/mission_status`
- `/navigation_status`
- `/vision_status`
- `/arm_status`

### Vision outputs

- `/vision/target_pose`
- `/vision/object_candidates`

### Navigation helpers

- `/navigation/goal_pose`
- `/navigation/current_waypoint`
- `/scan`
- `/odom`

## 11. File cau hinh de xuat

```text
robot/
  config/
    command_contract.yaml
    waypoints.yaml
    mission_params.yaml
    map.yaml
  scripts/
    task_dispatcher.py
    mission_orchestrator.py
    navigator_adapter.py
    object_localizer.py
  launch/
    kobuki_bridge_and_dispatcher.launch
    mission_stack.launch
    localization.launch
```

## 12. Rui ro chinh

### Rui ro 1: front depth-scan map chua sach hoac localization khong on dinh

- Tac dong:
  - robot khong toi dung search zone
- Giam thieu:
  - tach rieng milestone mapping
  - chot khu test nho
  - validate `amcl` truoc khi ghep fetch mission
  - neu can, nang cap len LiDAR 360 do that su

### Rui ro 2: object pose khong dung cho grasp

- Tac dong:
  - gap hut hoac miss target
- Giam thieu:
  - baseline pose validation
  - pre-grasp alignment

### Rui ro 3: mission node om qua nhieu logic

- Tac dong:
  - kho test va kho debug
- Giam thieu:
  - tach navigation adapter, vision node, arm adapter rieng

### Rui ro 4: LingBot-Map kho deploy

- Tac dong:
  - block toan bo nhanh vision
- Giam thieu:
  - co baseline detector + depth path truoc

## 13. Thu tu khuyen nghi

1. Hoan thanh Phase 1: front depth-scan mapping.
2. Hoan thanh Phase 2: localization + `move_base`.
3. Hoan thanh Phase 3: `waypoints.yaml` + `navigator_adapter.py`.
4. Hoan thanh Phase 4: baseline object localization bang RGB + depth.
5. Hoan thanh Phase 5: `mission_orchestrator.py`.
6. Hoan thanh Phase 6: arm grasp integration.
7. Hoan thanh Phase 7: return-home full loop.
8. Sau cung moi lam Phase 8: `LingBot-Map`.

## 14. Danh dau phase hien tai

- `Phase 0`: `DONE`
- `Phase 1`: `IN_PROGRESS`
- `Phase 2`: `IN_PROGRESS`
- `Phase 3`: `IN_PROGRESS`
- `Phase 4`: `IN_PROGRESS`
- `Phase 5`: `IN_PROGRESS`
- `Phase 6`: `PENDING`
- `Phase 7`: `PENDING`
- `Phase 8`: `PENDING`

## 15. Ket luan

De ket hop `route/navigator`, `computer vision`, va dieu khien robot `Jupyter`, can coi nguon `/scan` hien tai la front depth-scan cho map va navigation co ban, vision la nen tang cho target pose, va `mission_orchestrator.py` la runtime trung tam. Kien truc hop ly nhat la xay `front depth-scan mapping -> localization -> navigation adapter -> vision baseline -> mission state machine`, roi moi ghep foundation vision va arm grasp de hoan thanh kich ban `lay cai coc tren ban`.

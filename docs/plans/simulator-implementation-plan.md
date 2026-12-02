# Simulator Implementation Plan

## 1. Muc tieu

Dung simulator de chay va xac thuc toan bo project truoc khi dua len robot that. Huong di cua repo nay la:

- giu nguyen `Web UI -> FastAPI -> Command Contract -> rosbridge`
- thay robot that bang mot ROS simulation stack

Simulator duoc chia thanh 3 phase tang dan:

1. `Phase A`: contract simulator
2. `Phase B`: navigation simulator
3. `Phase C`: full mission simulator

Trong lan cap nhat nay, repo da duoc trien khai **Phase A**.

## 2. Nguyen tac thiet ke

- Khong doi backend va Web UI de phuc vu simulator.
- Simulator phai publish cung topic va cung message type nhu runtime that.
- Moi phase phai giu cho command contract va status contract khong thay doi.
- Chi nang cap do chan thuc khi phase truoc da pass.

## 3. Phase A: Contract Simulator

### 3.1. Muc tieu

Chay duoc toan bo luong sau ma khong can robot that va khong can Gazebo:

`Web UI -> FastAPI -> parser -> rosbridge -> task_dispatcher / navigator / mission / manipulation -> status / map / camera`

### 3.2. Thanh phan da duoc trien khai

- [robot/launch/sim_stack.launch](/Users/admin/Desktop/ROS/robot/launch/sim_stack.launch)
- [robot/scripts/sim_base_driver.py](/Users/admin/Desktop/ROS/robot/scripts/sim_base_driver.py)
- [robot/scripts/fake_move_base.py](/Users/admin/Desktop/ROS/robot/scripts/fake_move_base.py)
- [robot/scripts/sim_map_publisher.py](/Users/admin/Desktop/ROS/robot/scripts/sim_map_publisher.py)
- [robot/scripts/sim_camera_publisher.py](/Users/admin/Desktop/ROS/robot/scripts/sim_camera_publisher.py)

### 3.3. Vai tro tung node

- `sim_base_driver.py`
  - subscribe `/cmd_vel_mux/input/teleop`
  - publish `/odom`
  - update pose gia lap theo `Twist`
  - nhay den goal pose khi nhan `/navigation/goal_pose`

- `fake_move_base.py`
  - tao action server `move_base`
  - nhan goal tu `navigator_adapter.py`
  - tra `succeeded` sau mot khoang tre ngan

- `sim_map_publisher.py`
  - publish occupancy grid tinh len `/map`

- `sim_camera_publisher.py`
  - publish `sensor_msgs/CompressedImage` mau len topic camera

- `sim_stack.launch`
  - start rosbridge
  - start `task_dispatcher.py`
  - start toan bo simulator node
  - include `mission_stack.launch`

### 3.4. Cach chay

Tren may ROS:

```bash
source /opt/ros/kinetic/setup.bash
source ~/catkin_ws/devel/setup.bash
roslaunch turtlebot sim_stack.launch
```

Neu package cua ban khong phai `turtlebot`, override:

```bash
roslaunch turtlebot sim_stack.launch robot_pkg:=<ten_package> mission_stack_launch:=/duong/dan/den/mission_stack.launch
```

Tren may chay backend:

```bash
cd /Users/admin/Desktop/ROS/backend
uvicorn app.main:app --reload
```

Hoac chay docker backend nhu tai lieu hien co.

### 3.5. Cac test phai pass

#### Test A1: Health

```bash
curl http://localhost:8000/api/health
```

Mong doi:

- `rosbridge: reachable`

#### Test A2: Teleop WS

Mo Web UI va nhan phim `W A S D`.

Mong doi:

- robot simulator khong hien hinh, nhung `/odom` thay doi
- `sim_base_driver.py` tiep nhan `Twist`

Kiem tra:

```bash
rostopic echo -n 3 /odom
```

#### Test A3: Move linear

Gui lenh:

```text
Tien len 20 centimet
```

Mong doi:

- backend tra `accepted: true`
- `/robot_task_status` co `running -> succeeded`
- `/odom` tang theo truc X

#### Test A4: Navigation

Gui lenh:

```text
Di den ban
```

Mong doi:

- `navigator_adapter.py` gui goal sang `move_base`
- `fake_move_base.py` tra `succeeded`
- `sim_base_driver.py` cap nhat pose theo `/navigation/goal_pose`
- `/navigation_status` bao thanh cong

#### Test A5: Mission fetch_object

Gui lenh:

```text
Lay cai coc tren ban
```

Mong doi:

- navigation pass
- `object_localizer.py` tra `target_pose`
- `manipulation_adapter.py` xu ly `pick_object`
- `/mission_status` ket thuc `succeeded`

#### Test A6: Map

```bash
curl http://localhost:8000/api/map/latest
```

Mong doi:

- `available: true`
- co `width`, `height`, `resolution`

#### Test A7: Camera

```bash
curl "http://localhost:8000/api/camera/latest?slot=camera_1"
```

Mong doi:

- `available: true`
- co `image_base64`

### 3.6. Exit criteria cho Phase A

- command text chay end-to-end
- teleop WS chay duoc
- navigation mock chay duoc
- mission `fetch_object` mock chay duoc
- map va camera panel len du lieu

Neu 5 nhom tren chua pass, khong nen sang Gazebo.

## 4. Phase B: Navigation + Arm Simulator

### 4.1. Muc tieu

Thay `fake_move_base` va `sim_base_driver` bang mobile-base simulator that hon, dong thoi bo sung arm simulation du muc de test command manipulation trong ROS.

### 4.2. Huong trien khai

- dung `kobuki_gazebo` hoac stack TurtleBot/Kobuki simulation cho ROS Kinetic
- co:
  - `/cmd_vel`
  - `/odom`
  - `/scan`
  - `move_base`
  - `amcl` hoac `gmapping`
- them arm simulator o muc hardware-layer:
  - subscribe `/manipulation_cmd`
  - publish `/joint_states`
  - cho thay doi named pose va gripper state trong sim

### 4.3. Thanh phan da duoc scaffold

- [robot/launch/phase_b_nav_arm_sim.launch](/Users/admin/Desktop/ROS/robot/launch/phase_b_nav_arm_sim.launch)
- [robot/scripts/sim_arm_driver.py](/Users/admin/Desktop/ROS/robot/scripts/sim_arm_driver.py)

### 4.4. Vai tro tung thanh phan

- `phase_b_nav_arm_sim.launch`
  - include `kobuki_bridge_and_dispatcher.launch`
  - include `turtlebot_gazebo/launch/turtlebot_world.launch`
  - include `turtlebot_gazebo/launch/amcl_demo.launch` hoac `gmapping_demo.launch`
  - include `mission_stack.launch`
  - start `sim_arm_driver.py`

- `sim_arm_driver.py`
  - subscribe `/manipulation_cmd`
  - publish `/joint_states`
  - mo phong cac named pose:
    - `stow`
    - `ready`
    - `pregrasp`
    - `grasp`
    - `carry`
    - `place`
  - mo phong:
    - `stow_arm`
    - `ready_arm`
    - `open_gripper`
    - `close_gripper`
    - `move_arm_joint`
    - `move_arm_pose`
    - `pick_object`
    - `place_object`

### 4.5. Prerequisites

Phase B can package ngoai repo, dac biet:

- `turtlebot_gazebo`
- `turtlebot_navigation`
- `kobuki_gazebo_plugins`
- `gazebo_ros`

Theo ROS Index, `turtlebot_gazebo` la package launch world cho TurtleBot simulator va co cac launch `turtlebot_world.launch`, `amcl_demo.launch`, `gmapping_demo.launch`. `turtlebot_navigation` cung cap `move_base`, `amcl`, `gmapping`, va cac launch demo phu hop cho stack nay.

### 4.6. Cach chay

Tren may ROS da cai simulator package:

```bash
source /opt/ros/kinetic/setup.bash
source ~/catkin_ws/devel/setup.bash
roslaunch turtlebot phase_b_nav_arm_sim.launch
```

Neu package local cua ban khong phai `turtlebot`, override:

```bash
roslaunch turtlebot phase_b_nav_arm_sim.launch \
  robot_pkg:=<ten_package> \
  bridge_and_dispatcher_launch:=/duong/dan/kobuki_bridge_and_dispatcher.launch \
  mission_stack_launch:=/duong/dan/mission_stack.launch
```

Neu muon dung SLAM thay vi map co san:

```bash
roslaunch turtlebot phase_b_nav_arm_sim.launch start_navigation_demo:=false start_mapping_demo:=true
```

### 4.7. Cac test phai pass

#### Test B1: TurtleBot trong Gazebo

Mong doi:

- world mo len trong Gazebo
- co robot base
- `/odom` va `/scan` ton tai

Kiem tra:

```bash
rostopic list | grep -E '/odom|/scan'
```

#### Test B2: Teleop tu Web UI

Mo Web UI, nhan `W A S D`.

Mong doi:

- robot di chuyen trong Gazebo
- `/odom` thay doi that

#### Test B3: Navigation thật trong simulator

Gui lenh:

```text
Di den ban
```

Mong doi:

- `navigator_adapter.py` gui goal sang `move_base`
- robot di chuyen that trong simulator
- `/navigation_status` -> `succeeded`

#### Test B4: Mission fetch_object

Gui lenh:

```text
Lay cai coc tren ban
```

Mong doi:

- navigation di chuyen trong world
- `object_localizer.py` van tra `target_pose` mock
- `manipulation_adapter.py` nhan `pick_object`
- `sim_arm_driver.py` doi `joint_states` sang pose `carry`

Kiem tra:

```bash
rostopic echo -n 3 /joint_states
```

#### Test B5: Arm command truc tiep

Gui cac lenh:

```text
Thu tay ve
Mo kep
Dong kep
Gap vat
```

Mong doi:

- `/manipulation_status` doi state dung
- `/joint_states` thay doi dung theo command

### 4.8. Exit criteria cho Phase B

- teleop di chuyen that trong simulator
- `go_to_waypoint` di chuyen that trong world
- mission `fetch_object` chay den manipulation
- `joint_states` thay doi theo arm command

### 4.9. Gioi han hien tai cua Phase B

- arm simulator hien chi la `joint-state simulation`, chua co URDF arm
- chua co RViz/MoveIt visualization cho arm
- chua co collision checking cho arm
- perception van la mock

### 4.10. Khi nao moi sang Phase C

Chi sau khi Phase A da pass va van con loi thuoc:

- local planner
- obstacle avoidance
- pose drift
- navigation behavior that

## 5. Phase C: Full Mission Simulator

### 5.1. Muc tieu

Them perception va manipulation simulation de kiem thu mission gan thuc te hon.

### 5.2. Huong trien khai

- giu mobile-base simulator
- vision:
  - ban dau van mock
  - sau do moi thay bang camera RGB/depth sim
- manipulation:
  - ban dau van mock
  - sau do them URDF arm + MoveIt + controller sim

### 5.3. Exit criteria cho Phase C

- mission `fetch_object` chay het trong sim
- status mission phan anh dung tung phase
- arm co the execute named pose va pick primitive trong simulator

## 6. Thu tu thuc thi de xuat

1. Pass Phase A
2. Ghi lai cac loi con ton
3. Chi neu loi con ton lien quan navigation moi lam Phase B
4. Chi neu Phase B on dinh moi lam Phase C

## 7. Trang thai hien tai

Da trien khai:

- Phase A runtime scaffolding
- mission stack mock end-to-end
- camera/map/odom simulator co ban

Chua trien khai:

- Phase B da duoc scaffold, nhung phu thuoc package simulator ngoai repo
- Phase C arm + MoveIt simulation

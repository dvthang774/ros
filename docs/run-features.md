# Run Features Guide

## 1. Muc tieu

Tai lieu nay mo ta cach chay tung tinh nang cua he thong tu Mac va Ubuntu ROS, theo thu tu an toan va thuc dung.

## 2. Kien truc chay

### Mac

- FastAPI backend trong Docker
- Web UI tai `http://localhost:8000`
- Ollama tai `http://localhost:11434`

### Ubuntu ROS

- TurtleBot/Kobuki bringup
- `rosbridge_websocket`
- `task_dispatcher.py`
- optional:
  - `rplidar_ros`
  - `gmapping`
  - `amcl`
  - `navigator_adapter.py`

## 2.1. One-command session tu Mac

Neu muon sau moi lan bat may chi chay 1 lenh de len ca Web UI tren Mac va ROS tren Ubuntu:

1. Copy file mau:

```bash
cd /Users/admin/Desktop/ROS
cp session.env.example session.env
```

2. Sua it nhat:

- `ROBOT_SSH_TARGET`
- `ROSBRIDGE_HOST`
- `ROS_TELEOP_TOPIC=/cmd_vel_mux/input/teleop`

Neu Ubuntu yeu cau dang nhap bang mat khau thay vi SSH key, cai `sshpass` tren Mac va truyen mat khau khi chay. Ho tro ca `--p`, `-p` va `--password`:

```bash
brew install hudochenkov/sshpass/sshpass
./start_operator_session.sh restart --p 'mat-khau-ssh'
```

Mat khau khong duoc ghi vao `session.env` hay log. Tuy nhien, tham so tren command line co the hien ngan trong process list; SSH key van la phuong an nen dung.

3. Start session:

```bash
cd /Users/admin/Desktop/ROS
./start_operator_session.sh start
```

Profile mac dinh:

- `runtime`: dung de dieu khien qua Web UI, teleop, gesture, command, camera, mission mock
- `mapping`: dung khi can quet map
- `base`: chi bringup co ban + rosbridge + dispatcher

Kiem tra trang thai:

```bash
./start_operator_session.sh status
```

Tat ca session:

```bash
./start_operator_session.sh stop
```

### Runtime profile: camera WebRTC

`session.env` runtime profile cua project da duoc cau hinh de WebRTC gateway doc truc tiep topic RGB compressed:

```text
/camera_01/rgb/image_raw/compressed
```

Khong bat `START_WEB_VIDEO_SERVER` cho flow nay. Gateway se dung system Python cua ROS Kinetic, sau do encode H264 va publish vao MediaMTX path `camera_1`.

Chi chay lai `start` khi stack chua chay. Khi can ap dung cau hinh moi, dung:

```bash
./start_operator_session.sh restart
```

Launcher Ubuntu co PID guard cho cac process camera, MediaMTX, publisher va mapping; `start` lap lai se khong tao process nen trung lap.

Neu khoi dong doc lap ngay tren Ubuntu, profile `~/turtlebot/runtime.env` duoc dong bo tu project va chay dung camera 01 qua WebRTC. Dung:

```bash
~/start_ubuntu_ros.sh restart
```

Khong can dat thu cong cac bien `START_*` hoac `CAMERA_GATEWAY_*`. Khong chay them mot lan `start` trong terminal khac khi `restart` dang hoat dong.

### Runtime profile: Dynamixel arm

Profile `runtime` tu dong start `rchomeedu_arm/arm.launch` tren Ubuntu va chuyen `stow_arm`, `ready_arm`, `stop_arm` tu `/manipulation_cmd` sang 5 controller. Adapter duoc start rieng bang Python 2; mission stack khong start them adapter lan nua:

```text
/waist_controller/command
/shoulder_controller/command
/elbow_controller/command
/wrist_controller/command
/hand_controller/command
```

Arm dung Python 2 va Dynamixel AX-12 ID 1-5 tren `/dev/ttyUSB0`. `Hold Arm`/`Stop Arm` gui lai vi tri feedback hien tai de giu arm, khong tat torque. `Open Gripper` dat hand ve `0.0`, `Close Gripper` dat hand ve `0.72`; ca hai lenh giu nguyen vi tri feedback cua bon joint con lai. Joint goal duoc noi suy mac dinh o `0.25 rad/s` va co the giam qua `ARM_MOTION_SPEED_RAD_SEC`.

Chi tiet hardware preflight, gioi han joint, named pose va cac intent duoc thuc thi that xem [arm-control.md](arm-control.md). `move_arm_pose`, `pick_object` va `place_object` chua co execution that tren arm vat ly.

Kiem tra sau khi restart:

```bash
rosnode list | grep dynamixel_manager
rostopic list | grep controller/state
rostopic echo -n 1 /waist_controller/state
```

Neu chay truc tiep tren Ubuntu va muon dam bao khong bi anh huong boi Conda/Python 3 cua terminal hien tai:

```bash
source /opt/ros/kinetic/setup.bash
source ~/catkin_ws/devel/setup.bash
export START_ARM=1 START_MISSION_STACK=1 ARM_MOCK_ENABLED=0
export START_MAPPING=0 START_DEPTH_SCAN=0 KOBUKI_START_MODE=background
~/start_ubuntu_ros.sh restart
```

Sau lenh tren can thay ca hai node:

```bash
rosnode list | grep -E 'dynamixel_manager|manipulation_adapter'
tail -n 80 ~/turtlebot/logs/arm.log
tail -n 80 ~/turtlebot/logs/manipulation_adapter.log
```

## 3. Chay backend tren Mac

Neu muon dung entrypoint nhanh tren Mac:

```bash
cd /Users/admin/Desktop/ROS
./start_mac_webui.sh start
```

Voi runtime profile, script nay start:

- Ollama Docker
- backend Docker

Neu chay `./start_mac_webui.sh start` truc tiep, script nay se tu nap `session.env` neu file ton tai. Dat ro:

```bash
ROS_TELEOP_TOPIC=/cmd_vel_mux/input/teleop
```

Neu gia tri URL trong `session.env` co query string nhu WebRTC embed URL, phai bo trong dau nhay don de shell `source` dung:

```bash
CAMERA_1_WEBRTC_EMBED_URL='http://100.83.208.10:8889/camera_1?controls=false&muted=true&autoplay=true&playsInline=true'
```

### 3.1. Start Ollama

```bash
docker compose -f /Users/admin/Desktop/ROS/docker/compose.ollama.yml up -d
```

### 3.2. Start backend

```bash
docker compose -f /Users/admin/Desktop/ROS/docker/compose.backend.yml up -d --build
```

### 3.3. Kiem tra backend

```bash
curl http://localhost:8000/api/health
```

Mong doi:

```json
{
  "status": "ok",
  "ollama": "reachable",
  "rosbridge": "reachable"
}
```

Neu muon kiem tra container backend dang nap dung topic teleop:

```bash
docker exec ros-backend env | grep ROS_TELEOP_TOPIC
```

Mong doi:

```text
ROS_TELEOP_TOPIC=/cmd_vel_mux/input/teleop
```

### 3.4. Kiem tra map API

```bash
curl http://localhost:8000/api/map/latest
```

Neu backend da ket noi duoc `/map`, response se co:

- `available: true`
- `info.width`, `info.height`, `info.resolution`
- `data` la occupancy grid

### 3.5. Kiem tra camera API

```bash
curl "http://localhost:8000/api/camera/latest?slot=camera_1"
curl http://localhost:8000/api/camera/topics
```

Neu backend da ket noi duoc camera compressed topic, response se co:

- `available: true`
- `topic`
- `format`
- `image_base64`

Camera feed tren Web UI hien di qua WebSocket backend:

```text
WS /api/camera/ws/camera
```

Khong can RViz hoac X11 forwarding de xem anh camera.

Web UI hien tai co 1 khung camera va dropdown chon topic.

Topic camera backend uu tien hien tai:

```text
/camera_01/rgb/image_raw/compressed
/camera_02/rgb/image_raw/compressed
/camera/rgb/image_raw/compressed
```

Neu rosbridge da thay duoc topic, dropdown camera tren Web UI se tu nap danh sach ma khong can sua Docker compose.

### 3.6. Kiem tra map WebSocket

Web UI map hien di qua WebSocket backend:

```text
WS /api/map/ws/map
```

Neu `GET /api/map/latest` da co data nhung Web UI chua ve map, kiem tra:

```bash
curl http://localhost:8000/static/app.js | grep -n "api/map/ws/map"
```

Neu can, rebuild backend va hard refresh trinh duyet:

```bash
docker compose -f /Users/admin/Desktop/ROS/docker/compose.backend.yml up -d --build
```

### 3.7. Luu map tu Web UI

Khi panel map da co du lieu, co the bam nut `Save Map`.

Co the nhap ten map hoac ten phong ngay tren Web UI truoc khi bam `Save Map`.

Neu de trong, backend se tu sinh ten theo timestamp.

Backend se luu:

- file `.pgm`
- file `.yaml`

vao:

```text
/Users/admin/Desktop/ROS/saved_maps
```

Co the test API truc tiep:

```bash
curl -X POST http://localhost:8000/api/map/save \
  -H 'Content-Type: application/json' \
  -d '{"name":"phong-khach"}'
```

### 3.8. Dat initial pose va Home tren Web UI

Trong panel map:

- bam `Set Initial Pose`
- giu checkbox `Dat lam Home` neu muon diem nay cung la diem quay lai
- click-keo tren map de dat vi tri va huong robot

Backend se:

- publish `geometry_msgs/PoseWithCovarianceStamped` len `/initialpose`
- luu `initial_pose` va `home_pose` vao `data/navigation_state.json`
- ve marker len map canvas

Co the test API truc tiep:

```bash
curl -X POST http://localhost:8000/api/navigation/initial-pose \
  -H 'Content-Type: application/json' \
  -d '{"x":0.8,"y":-0.2,"yaw":1.57,"frame_id":"map","set_home":true}'
```

### 3.9. Chi dinh vi tri di chuyen tren Web UI

Trong panel map:

- bam `Go To Pose`
- click-keo tren map de dat dich den va huong den

Backend se queue lenh `go_to_pose` len `/navigation_cmd`.

Co the test API truc tiep:

```bash
curl -X POST http://localhost:8000/api/navigation/go-to-pose \
  -H 'Content-Type: application/json' \
  -d '{"x":1.2,"y":0.4,"yaw":0.0,"frame_id":"map"}'
```

### 3.10. Quay ve Home

Neu da co `home_pose` tu Web UI, bam `Return Home`.

Backend uu tien:

- gui `go_to_pose` tro ve `home_pose` da luu trong `data/navigation_state.json`

Neu chua co `home_pose`, backend fallback sang intent `return_home` de `navigator_adapter.py` tu resolve waypoint `home`.

Co the test API truc tiep:

```bash
curl -X POST http://localhost:8000/api/navigation/return-home
```

## 4. Chay stack ROS tren Ubuntu

Neu muon dung entrypoint nhanh tren Ubuntu:

```bash
~/start_ubuntu_ros.sh start
```

Mac dinh launcher nay nen de:

```bash
KOBUKI_START_MODE=background
```

de chay duoc ca tren Ubuntu robot khong co `tmux`.

Script nay chi start:

- `turtlebot_bringup`
- `rosbridge_websocket`
- `task_dispatcher.py`
- `rchomeedu_arm/arm.launch` voi Dynamixel AX-12 ID 1-5
- `manipulation_adapter.py` bang `/usr/bin/python` (Python 2)
- camera stack
- mapping stack

### 4.1. Start toan bo stack co ban

```bash
~/turtlebot/start_kobuki_control.sh
```

Script nay khoi dong:

- `turtlebot_bringup minimal.launch`
- `rosbridge_websocket.launch`
- `task_dispatcher.py`

Neu muon bat them navigation + mission + vision baseline:

```bash
START_MISSION_STACK=1 ~/turtlebot/start_kobuki_control.sh
```

Luc nay script se start them:

- `mission_stack.launch`
- `navigator_adapter.py`
- `mission_orchestrator.py`
- `object_localizer.py`

### 4.2. Stop toan bo stack

```bash
~/turtlebot/stop_kobuki_control.sh
```

### 4.3. Kiem tra node co ban

```bash
rosnode list
```

Mong doi toi thieu:

- `/mobile_base`
- `/mobile_base_nodelet_manager`
- `/rosbridge_websocket`
- `/task_dispatcher`

## 4.5. Chay simulator thay robot that

Neu muon test toan bo project truoc khi dua len robot that, co the chay simulator Phase A da duoc scaffold trong repo:

```bash
source /opt/ros/kinetic/setup.bash
source ~/catkin_ws/devel/setup.bash
roslaunch turtlebot sim_stack.launch
```

Simulator nay start:

- `rosbridge_websocket`
- `task_dispatcher.py`
- `sim_base_driver.py`
- `fake_move_base.py`
- `sim_map_publisher.py`
- `sim_camera_publisher.py`
- `mission_stack.launch`

Muc tieu cua no la test:

- Web UI
- FastAPI backend
- parser va command contract
- status flow
- mission `fetch_object` mock
- teleop qua WebSocket

Luu y:

- day chua phai Gazebo simulator
- navigation dang la mock qua `fake_move_base.py`
- camera va map dang la du lieu gia lap

Tai lieu chi tiet:

- [docs/plans/simulator-implementation-plan.md](/Users/admin/Desktop/ROS/docs/plans/simulator-implementation-plan.md)

## 4.6. Chay Phase B simulator co Gazebo + arm sim

Neu may ROS da cai `turtlebot_gazebo` va `turtlebot_navigation`, co the nang cap simulator len Phase B:

```bash
source /opt/ros/kinetic/setup.bash
source ~/catkin_ws/devel/setup.bash
roslaunch turtlebot phase_b_nav_arm_sim.launch
```

Phase B nay:

- dung TurtleBot/Kobuki simulator ngoai repo cho mobile base
- giu `task_dispatcher.py`, `navigator_adapter.py`, `mission_orchestrator.py`
- them `sim_arm_driver.py` de publish `/joint_states` theo `/manipulation_cmd`

Neu muon dung SLAM simulator thay vi navigation map san:

```bash
roslaunch turtlebot phase_b_nav_arm_sim.launch start_navigation_demo:=false start_mapping_demo:=true
```

Kiem tra nhanh:

```bash
rostopic list | grep -E '/odom|/scan|/joint_states|/manipulation_status'
```

## 4.4. Chay camera depth on dinh cho mapping

Mac dinh hien tai dung wrapper `camera_with_mount.launch`. Wrapper nay chay `multi_astra2.launch` va noi `base_link -> camera_02_link` bang static TF:

```bash
source /opt/ros/kinetic/setup.bash
source ~/catkin_ws/devel/setup.bash
roslaunch ~/robot/launch/camera_with_mount.launch
```

Kiem tra:

```bash
rostopic hz /camera_01/depth/image_rect_raw
rostopic hz /camera_02/depth/image_rect_raw
rostopic info /camera_01/rgb/image_raw/compressed
rostopic info /camera_02/rgb/image_raw/compressed
rosrun tf tf_echo base_footprint camera_02_link
```

Neu TF bao `two or more unconnected trees`, wrapper chua duoc dong bo sang Ubuntu. Chay lai `./start_operator_session.sh restart`; khong chay them mot camera launch thu hai.

### Canh bao ve TF loop

`multi_astra2.launch` co the spawn cac node:

- `/camera_01_base_link`
- `/camera_01_base_link1`
- `/camera_01_base_link2`
- `/camera_01_base_link3`
- `/camera_02_base_link`
- `/camera_02_base_link1`
- `/camera_02_base_link2`
- `/camera_02_base_link3`

Ban `astra.launch` 1 camera cu co the spawn:

- `/camera_base_link`
- `/camera_base_link1`
- `/camera_base_link2`
- `/camera_base_link3`

Neu `tf_echo` bao loop hoac mapping khong ra `/map`, kill cac node static publisher du thua:

```bash
rosnode kill /camera_01_base_link /camera_01_base_link1 /camera_01_base_link2 /camera_01_base_link3
rosnode kill /camera_02_base_link /camera_02_base_link1 /camera_02_base_link2 /camera_02_base_link3
```

Roi kiem tra lai:

```bash
rosrun tf tf_echo base_footprint camera_02_link
```

Khi het loop, mapping moi co the chay on dinh.

## 5. Kiem tra command control

### 5.1. Theo doi command topic

```bash
rostopic echo /robot_task_cmd
```

### 5.2. Theo doi status topic

```bash
rostopic echo /robot_task_status
```

### 5.3. Theo doi velocity topic

```bash
rostopic echo /cmd_vel_mux/input/teleop
rostopic echo /cmd_vel_mux/input/navi
```

### 5.4. Gui lenh tu Web UI

Mo tren Mac:

```text
http://localhost:8000
```

Thu cac lenh:

- `Dung lai ngay`
- `Tien 20 centimet`
- `Lui 0.5 met`
- `Xoay trai 30 do`

## 6. Kiem tra odometry

### 6.1. Kiem tra publisher

```bash
rostopic info /odom
```

### 6.2. Kiem tra message

```bash
rostopic echo -n 1 /odom
```

### 6.3. Kiem tra tan so

```bash
rostopic hz /odom
```

## 7. Chay navigation adapter

### 7.1. Waypoint config

File:

```text
~/robot/config/waypoints.yaml
```

### 7.2. Start navigator adapter

```bash
source /opt/ros/kinetic/setup.bash
source ~/catkin_ws/devel/setup.bash
/usr/bin/python ~/turtlebot/navigator_adapter.py
```

### 7.3. Kiem tra topic

```bash
rostopic echo /navigation_status
```

### 7.4. Topics routing moi

- low-level motion:
  - `/robot_task_cmd`
- navigation:
  - `/navigation_cmd`
- mission:
  - `/mission_cmd`
- vision:
  - `/vision_cmd`

Backend tren Mac da route intent vao dung topic thay vi day tat ca vao `/robot_task_cmd`.

## 8. Kiem tra fetch_object mission

### 8.1. Start mission stack

```bash
START_MISSION_STACK=1 ~/turtlebot/start_kobuki_control.sh
```

### 8.2. Kiem tra nodes

```bash
rosnode list | grep -E 'navigator_adapter|mission_orchestrator|object_localizer'
```

Mong doi:

- `/navigator_adapter`
- `/mission_orchestrator`
- `/object_localizer`

### 8.3. Theo doi status

```bash
rostopic echo /mission_status
rostopic echo /vision_status
rostopic echo /vision/target_pose

## 8. AMR tracking theo vat the

Tinh nang follow da co trong stack va dung luong rieng, khong dung topic arm:

```text
WebUI /api/follow/start
  -> /follow_cmd
  -> object_localizer /vision/target_pose
  -> target_follower
  -> /cmd_vel_mux/input/navi
  -> Kobuki base
```

Kiem tra truoc khi bat tracking:

```bash
rosnode list | grep -E 'mobile_base|cmd_vel_mux|object_localizer|target_follower'
rostopic list | grep -E '^/cmd_vel_mux/input/(teleop|navi)$|^/follow_cmd$|^/vision/target_pose$'
```

Neu thieu `mobile_base` hoac `cmd_vel_mux`, khong bat follow; can khoi dong lai
Kobuki bringup truoc. Teleop dung `/cmd_vel_mux/input/teleop`, follow dung
`/cmd_vel_mux/input/navi`, con arm chi dung `/manipulation_cmd`.

## 9. Mapping bang camera depth

### 9.1. Chay depth -> scan

```bash
roslaunch ~/robot/launch/depth_scan.launch \
  depth_image_topic:=/camera/depth/image_rect_raw \
  camera_info_topic:=/camera/depth/camera_info \
  output_frame_id:=camera_depth_frame
```

Kiem tra:

```bash
rostopic hz /scan
rostopic echo -n 1 /scan
```

### 9.2. Chay gmapping

```bash
roslaunch ~/robot/launch/lidar_mapping.launch \
  start_rplidar:=false \
  scan_topic:=/scan \
  base_frame:=base_footprint
```

Kiem tra:

```bash
rostopic hz /slam_gmapping/entropy
rostopic echo -n 1 /map
```

Cho robot di chuyen cham vai giay de map bat dau cap nhat:

```bash
rostopic pub -r 10 /cmd_vel_mux/input/teleop geometry_msgs/Twist \
'{linear: {x: 0.08, y: 0.0, z: 0.0}, angular: {x: 0.0, y: 0.0, z: 0.12}}'
```

Dung robot:

```bash
rostopic pub -1 /cmd_vel_mux/input/teleop geometry_msgs/Twist \
'{linear: {x: 0.0, y: 0.0, z: 0.0}, angular: {x: 0.0, y: 0.0, z: 0.0}}'
```

### 9.3. Doi camera cho pipeline map

Neu robot co 2 camera `camera_01` va `camera_02` o hai do cao khac nhau, map pipeline duoc doi bang cach thay doi `depth_image_topic`, `camera_info_topic`, va `output_frame_id`.

Vi du dung `camera_01`:

```bash
roslaunch ~/robot/launch/depth_scan.launch \
  depth_image_topic:=/camera_01/depth/image_rect_raw \
  camera_info_topic:=/camera_01/depth/camera_info \
  output_frame_id:=camera_01_depth_frame
```

Vi du dung `camera_02`:

```bash
roslaunch ~/robot/launch/depth_scan.launch \
  depth_image_topic:=/camera_02/depth/image_rect_raw \
  camera_info_topic:=/camera_02/depth/camera_info \
  output_frame_id:=camera_02_depth_frame
```

Dieu kien bat buoc:

- camera duoc chon phai co `depth image` song
- camera phai co `camera_info`
- frame cua camera phai noi duoc voi `base_footprint`
- khong duoc co TF loop

Kiem tra truoc khi chay `gmapping`:

```bash
rosrun tf tf_echo base_footprint camera_depth_frame
rosrun tf tf_echo base_footprint camera_01_depth_frame
rosrun tf tf_echo base_footprint camera_02_depth_frame
```

Camera nao noi duoc voi `base_footprint` va khong tao loop thi camera do moi dung cho mapping.

### 9.4. Dung camera_02 tren cao de quet map rong hon

Neu muon uu tien camera tren cao `camera_02` cho mapping, cach on dinh hon la khong doi hoi `camera_02_depth_frame` phai ton tai san trong TF. Thay vao do:

- tao mot mount frame noi vao `base_link`
- dung `camera_02` lam nguon depth
- stamp `/scan` vao mount frame do

Launch da duoc bo sung:

```bash
roslaunch ~/robot/launch/camera_02_mapping.launch \
  camera_mount_z:=0.60
```

Neu camera tren cao khong dat chinh giua robot, sua them:

```bash
roslaunch ~/robot/launch/camera_02_mapping.launch \
  camera_mount_x:=0.02 \
  camera_mount_y:=0.00 \
  camera_mount_z:=0.60 \
  camera_mount_pitch:=0.0 \
  camera_mount_yaw:=0.0
```

Kiem tra:

```bash
rosrun tf tf_echo base_footprint camera_02_link
rostopic hz /scan
rostopic hz /slam_gmapping/entropy
rostopic echo -n 1 /map
```

Luu y:

- `camera_02` van can co topic:
  - `/camera_02/depth/image_rect_raw`
  - `/camera_02/depth/camera_info`
- truoc khi chay launch nay, nen kill cac node `/camera_02_base_link*` de tranh TF loop
- `camera_mount_z:=0.60` chi la gia tri khoi dau, nen do lai theo vi tri that cua camera tren robot

## 10. Doi camera feed tren Web UI

Camera feed tren Web UI hien duoc doi truc tiep bang dropdown, khong con phu thuoc vao `ROS_CAMERA_TOPIC` cho thao tac doi camera thuong ngay.

Vi du:

- stack `astra.launch`:

```text
/camera/rgb/image_raw/compressed
```

- stack `multi_astra2.launch` camera 01:

```text
/camera_01/rgb/image_raw/compressed
```

- stack `multi_astra2.launch` camera 02:

```text
/camera_02/rgb/image_raw/compressed
```

Neu can kiem tra backend camera API:

```bash
curl "http://localhost:8000/api/camera/latest?slot=camera_1"
curl http://localhost:8000/api/camera/topics
```
```

### 8.4. Gui lenh tu Web UI

Thu:

- `Lay cai coc tren ban`

Hien tai flow baseline se:

- route lenh vao `/mission_cmd`
- navigator di toi `table_zone`
- vision mock publish target pose
- mission ket thuc o moc `approaching_object`

## 9. Kiem tra voice command

### 8.1. Mo Web UI

```text
http://localhost:8000
```

### 8.2. Bam `Voice Command`

Luu y:

- hien tai voice command dung Web Speech API cua browser
- neu browser bao `Speech recognition error: network`, tinh nang nay chua on dinh
- uu tien dung text command cho den khi STT server-side duoc them vao

## 10. Kiem tra scan cho mapping

### 9.1. Health check nhanh

```bash
~/turtlebot/check_lidar_mapping_health.sh
```

### 9.2. Cap nhat thuc te hien tai

Hien tai `/scan` trong he thong cua anh duoc tao tu camera depth phia truoc, khong phai LiDAR 360 do that su.

He qua:

- scan coverage chi phia truoc robot
- mapping/localization chi phu hop cho test khong gian don gian
- neu can navigation on dinh hon, can bo sung LiDAR 360 do that su

### 9.3. Chay RPLidar thu cong neu co phan cung

```bash
source /opt/ros/kinetic/setup.bash
source ~/catkin_ws/devel/setup.bash
rosrun rplidar_ros rplidarNode _serial_port:=/dev/ttyUSB0 _serial_baudrate:=256000
```

### 9.4. Kiem tra `/scan`

```bash
rostopic list | grep scan
rostopic echo -n 1 /scan
rostopic hz /scan
```

Neu `/scan` co topic nhung `no new messages`, can xac dinh ro scan hien tai dang den tu camera depth hay LiDAR that.

### 9.5. Tao `/scan` tu camera depth

Neu camera depth dang chay nhung `/scan` chua xuat hien, chay:

```bash
source /opt/ros/kinetic/setup.bash
source ~/catkin_ws/devel/setup.bash
roslaunch ~/robot/launch/depth_scan.launch
```

Sau do kiem tra:

```bash
rostopic info /scan
rostopic hz /scan
```

## 11. Chay mapping

### 10.1. Start scan source truoc

Dam bao `/scan` dang co du lieu that.

Luu y:

- neu `/scan` den tu camera depth phia truoc, can di chuyen cham va doi huong nhieu de map day hon
- khong ky vong coverage nhu LiDAR 360 do

### 10.2. Start gmapping

```bash
source /opt/ros/kinetic/setup.bash
source ~/catkin_ws/devel/setup.bash
roslaunch ~/robot/launch/lidar_mapping.launch start_rplidar:=false
```

### 10.3. Kiem tra `/map`

```bash
rostopic list | grep map
rostopic echo -n 1 /map
```

### 10.4. Xem map realtime tren Web UI

Sau khi `/map` da co du lieu, mo:

```text
http://localhost:8000
```

Web UI se:

- goi `/api/map/latest`
- render occupancy grid len canvas
- cap nhat gan realtime khi `/map` thay doi

Neu khu vuc map van rong:

- kiem tra `rostopic hz /map`
- kiem tra backend container da restart sau khi cap nhat compose
- kiem tra `/api/map/latest` tra ve `available: true`

### 10.5. Xem camera tren Web UI

Sau khi topic compressed image dang co du lieu, mo:

```text
http://localhost:8000
```

Web UI se:

- goi `/api/camera/latest?slot=camera_1`
- render frame anh nen len giao dien
- cap nhat gan realtime

Neu khung hinh van trong:

- kiem tra topic compressed image dang publish that su
- kiem tra dropdown da chon dung topic
- rebuild backend Docker sau khi cap nhat code
- kiem tra `/api/camera/latest?slot=camera_1` tra ve `available: true`

## 12. Hien thi map tren RViz

### 11.1. Start RViz

```bash
rviz
```

### 11.2. Cau hinh RViz

- Fixed Frame: `map`
- Add displays:
  - `Map` -> `/map`
  - `LaserScan` -> `/scan`
  - `TF`
  - `Odometry` -> `/odom`

### 11.3. Luu map

Co 2 cach:

- Bam `Save Map` tren Web UI de backend ghi ra `saved_maps/`
- Hoac luu thu cong tren Ubuntu:

```bash
rosrun map_server map_saver -f ~/maps/jupyter_room
```

## 13. Blocker scan source hien tai

Tinh den ngay `2026-07-22`, blocker chinh cua Phase 1 la:

- can phan biet ro `/scan` hien tai den tu camera depth hay LiDAR that
- neu muon 360 do that su, can bringup duoc RPLidar hoac LiDAR khac
- khi chi co front depth-scan, can ha ky vong cho mapping va localization

Can chot tiep:

- lidar co quay hay khong
- model/baudrate/cap serial co dung khong
- co can chuyen tu `ttyUSB0` sang `ttyUSB1` khong

## 14. Thu tu khuyen nghi khi van hanh

1. Start Web UI/backend tren Mac bang `./start_mac_webui.sh start`.
2. Start full ROS stack tren Ubuntu bang `~/start_ubuntu_ros.sh start`.
3. Kiem tra `/odom`.
4. Test command control tren Web UI.
5. Kiem tra `/scan` va xac dinh nguon scan.
6. Khi `/scan` on dinh, moi sang mapping.
7. Khi `/map` on dinh, mo Web UI de xac minh map realtime.
8. Chon camera feed bang dropdown tren Web UI neu can.
9. Khi map realtime da on dinh, moi sang localization/navigation.

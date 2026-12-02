# Debug Phases

Tai lieu nay tong hop cac loi da gap khi tich hop Kobuki + ROSBridge + FastAPI + Web UI + camera depth + gmapping, va sap xep thanh tung phase debug thuc dung.

## Muc tieu

- Tach ro loi thuoc backend, ROS command path, camera, TF, scan, map, hay Web UI.
- Tranh debug lung tung nhieu tang cung luc.
- Xac dinh dieu kien pass/fail cua tung phase.

## Nguyen tac debug

1. Khong debug Web UI truoc khi ROS topic goc da co data.
2. Khong debug Ollama khi lenh `move_linear` va `rotate` van di qua rule-based parser.
3. Khong debug `/map` truoc khi `/scan` va TF da on.
4. Khong chay dong thoi nhieu camera stack neu chua kiem soat duoc TF va device ownership.

## Phase 0: Nen ROS co ban

### Muc tieu

Xac nhan Kobuki base, `roscore`, `rosbridge`, `task_dispatcher` va `/odom` dang song.

### Kiem tra

```bash
rosnode list
rostopic hz /odom
rostopic echo -n 1 /mobile_base/sensors/core
```

### Dau hieu pass

- Co `/mobile_base`
- Co `/mobile_base_nodelet_manager`
- Co `/rosbridge_websocket`
- Co `/task_dispatcher`
- `/odom` co tan so khoang 20 Hz

### Loi da gap

- `ROS master` khong chay hoac bi kill.
- `task_dispatcher.py` chay bang Python 3 thay vi Python 2 tren ROS Kinetic.
- `threading.Thread(..., daemon=True)` gay loi tren Python 2.
- Nodelet Kobuki len nhung `/odom` khong co data.

### Cach xu ly

- Luon `source /opt/ros/kinetic/setup.bash`
- Luon uu tien `/usr/bin/python` cho node Python ROS Kinetic.
- Dung `~/turtlebot/start_kobuki_control.sh` thay vi start tay tung process.

## Phase 1: Command path tu Web UI toi ROS

### Muc tieu

Xac nhan lenh tu Web UI duoc publish dung topic va co consumer node ben ROS.

### Kien truc

```text
Web UI -> FastAPI -> parser -> rosbridge -> topic ROS -> consumer node
```

### Kiem tra

```bash
curl http://localhost:8000/api/health
rostopic echo /robot_task_cmd
rostopic echo /robot_task_status
rostopic echo /navigation_cmd
rostopic echo /mission_cmd
```

### Dau hieu pass

- `POST /api/commands` tra ve `accepted: true`
- Topic dung nhan duoc message
- Topic status co `running`, `succeeded`, `failed`, hoac `cancelled`

### Loi da gap

- Web UI bao accepted nhung robot khong chay.
- `move_linear` publish dung, nhung `go_to_waypoint` khong ai subscribe.
- `fetch_object` publish sang `/mission_cmd` nhung mission stack chua duoc start.

### Nguyen nhan goc

- Backend route intent theo nhieu topic:
  - `/robot_task_cmd`
  - `/navigation_cmd`
  - `/mission_cmd`
- Khong phai intent nao cung do `task_dispatcher.py` xu ly.

### Ket luan

- `accepted` khong dong nghia voi da thuc thi.
- Neu consumer node chua chay, Web UI van nhin nhu "thanh cong gia".

## Phase 2: Parser va Ollama

### Muc tieu

Xac dinh lenh khong chay do parser/Ollama hay do ROS-side consumer.

### Kiem tra

```bash
curl http://localhost:8000/api/health
```

Neu can, gui thu cac lenh:

- `Dung lai ngay`
- `Tien 20 centimet`
- `Lui 0.5 met`
- `Xoay trai 30 do`

### Dieu can nho

- Cac lenh tren thuong di qua rule-based parser truoc.
- Chi cac lenh mo ho hoac intent muc cao moi phu thuoc manh vao Ollama.

### Loi da gap

- Nghi la Ollama loi trong khi thuc te `/robot_task_cmd` van duoc publish.
- Natural language command cham do backend phai goi model.

### Ket luan

- Neu muc tieu la dieu khien gan realtime, dung keyboard teleop.
- Ollama chi nen dung cho command muc cao.

## Phase 3: Teleop va do tre

### Muc tieu

Giam do tre cho dieu khien tay.

### Huong xu ly da ap dung

- Them WebSocket teleop truc tiep tu frontend.
- Publish thang vao `/cmd_vel_mux/input/teleop`.
- Bo qua parser va `task_dispatcher` cho keyboard teleop.

### Dau hieu pass

```bash
rostopic echo /cmd_vel_mux/input/teleop
```

Co `geometry_msgs/Twist` khi giu phim `W/A/S/D` hoac phim mui ten tren Web UI.

## Phase 4: Camera feed len Web UI

### Muc tieu

Lay duoc compressed image qua rosbridge va dua len Web UI.

### Kiem tra

```bash
rostopic info /camera_01/rgb/image_raw/compressed
rostopic info /camera_02/rgb/image_raw/compressed
curl "http://localhost:8000/api/camera/latest?slot=camera_1"
curl http://localhost:8000/api/camera/topics
```

### Dau hieu pass

- Topic compressed image co publisher
- Backend tra `available: true`
- Web UI co anh

### Loi da gap

- Chon nham topic `/camera/rgb/image_raw/compressed` trong khi publisher that o `/camera_01/rgb/image_raw/compressed`
- Camera feed co do tre vi backend poll qua cham

### Huong xu ly da ap dung

- Backend camera topic da chuyen sang selectable topic tren Web UI, khong con phu thuoc vao topic co dinh trong Docker cho thao tac doi camera thuong ngay.
- Giam WS camera polling xuong `30ms`
- Dropdown camera uu tien:
  - `/camera_01/rgb/image_raw/compressed`
  - `/camera_02/rgb/image_raw/compressed`
  - `/camera/rgb/image_raw/compressed`
- Web UI hien tai chi giu 1 khung camera va 1 dropdown chon topic.

## Phase 5: Depth -> Scan

### Muc tieu

Tao duoc `/scan` on dinh tu camera depth.

### Kien truc

```text
/camera/.../depth/image_rect_raw + /camera/.../depth/camera_info
-> depthimage_to_laserscan
-> /scan
```

### Kiem tra

```bash
rostopic hz /camera/depth/image_rect_raw
rostopic echo -n 1 /camera/depth/camera_info
rostopic hz /scan
rostopic echo -n 1 /scan
```

### Loi da gap

- Chon sai namespace camera:
  - `/camera_01/...`
  - `/camera_02/...`
  - `/camera/...`
- Chay dong thoi `depth_scan.launch` rieng va `camera_02_mapping.launch`, dan den hai pipeline tranh nhau topic `/scan`
- `depthimage_to_laserscan` start nhung `/scan` van `no new messages`
- Dung camera info topic khong ton tai

### Ket luan

- Muon co `/scan`, phai co dung cap:
  - depth image
  - camera info
- Chi start node khong co nghia la pipeline da dung.

## Phase 6: TF tree

### Muc tieu

Bao dam frame cua scan noi duoc voi robot base.

### Kiem tra

```bash
rosrun tf tf_echo odom base_footprint
rosrun tf tf_echo base_footprint camera_depth_frame
rosrun tf tf_echo base_footprint camera_02_depth_frame
```

### Loi da gap

- `camera_02_depth_frame` khong nam cung TF tree voi `base_footprint`
- TF tree co loop:
  - `camera_rgb_frame -> camera_link`
  - `camera_link -> camera_rgb_frame`
- TF loop nam o `/tf_static`, khong lo ro tren `/tf`

### Tac dong

- Neu frame scan khong noi voi base, `gmapping` khong the map dung.
- Neu TF co loop, he thong mapping coi nhu vo hieu.

### Ket luan

- Day la mot trong cac loi goc nghiem trong nhat.
- Phai sua TF truoc khi debug `/map`.
- Neu robot co nhieu camera o cac do cao khac nhau, camera nao khong noi duoc voi `base_footprint` thi khong duoc dung cho mapping.

## Phase 7: Camera stack xung dot

### Muc tieu

Chi de mot camera stack hoat dong tai mot thoi diem.

### Loi da gap

- Chay dong thoi:
  - `multi_astra2.launch`
  - `astra.launch`
  - `turtlebot_bringup 3dsensor.launch`
- Ket qua:
  - tranh chap device
  - tranh chap TF
  - loop TF
  - depth stream start/stop lien tuc

### Dau hieu nhan biet

```bash
rosnode list | grep -E 'camera|astra'
```

Neu thay dong thoi:

- `/camera/driver`
- `/camera_01/driver`
- `/camera_02/driver`

thi stack dang ban.

### Ket luan

- Chi duoc de mot camera launch chinh hoat dong.
- `turtlebot_bringup 3dsensor.launch` da tung khong thay device du camera Orbbec van co mat tren USB.
- O trang thai hien tai, can chon ro giua:
  - `astra.launch` 1 camera
  - `multi_astra2.launch` nhieu camera
- Khong duoc de ca hai nhanh camera cung song.

## Phase 8: Scan -> Map

### Muc tieu

Cho `slam_gmapping` publish `/map`.

### Kiem tra

```bash
rostopic hz /slam_gmapping/entropy
rostopic echo -n 1 /map
rostopic hz /map
```

### Loi da gap

- `/scan` co nhung `/map` khong co
- `entropy` khong co message
- robot dung yen trong luc test mapping
- `slam_gmapping` da start nhung bi khoi dong trong trang thai TF ban, can restart rieng pipeline mapping sau khi da kill cac node `camera_*_base_link*`

### Nguyen nhan co the

- `/scan` frame khong noi voi `base_footprint`
- camera depth stream khong on dinh
- TF loop
- robot chua di chuyen that

### Ghi chu

- `gmapping` thuong chi bat dau cap nhat ro hon khi robot di chuyen.
- `/scan` tu camera depth chi phu hop mot phan, khong tot bang LiDAR 360 do.

## Phase 9: Map -> Backend -> Web UI

### Muc tieu

Neu `/map` da co ben ROS, backend phai nhan duoc va Web UI phai ve duoc.

### Kiem tra

Tren Ubuntu:

```bash
rostopic echo -n 1 /map
```

Tren Mac:

```bash
curl http://localhost:8000/api/map/latest
curl http://localhost:8000/api/health
```

### Dau hieu pass

- `/map` co message ben ROS
- `/api/map/latest` tra `available: true`
- Web UI canvas ve occupancy grid

### Loi da gap

- Nghi la Web UI loi trong khi thuc te `/map` chua ton tai tren ROS
- Backend start truoc ROS nen subscriber map/camera fail im lang neu khong co co che reconnect

### Ket luan

- Web UI map chi la lop cuoi.
- Neu ROS chua co `/map`, frontend khong co gi de ve.
- Hien tai backend da duoc sua de reconnect lazy cho map/camera khi endpoint duoc goi sau.

## Thu tu debug khuyen nghi

1. ROS base va `/odom`
2. Consumer node cho command path
3. Camera stack chi con mot launch duy nhat
4. Depth image + camera info
5. `/scan`
6. TF tree, khong duoc unconnected, khong duoc loop
7. `slam_gmapping`
8. `/map`
9. Backend `/api/map/latest`
10. Web UI

## Checklist nhanh

### Command

```bash
curl http://localhost:8000/api/health
rostopic echo /robot_task_cmd
rostopic echo /robot_task_status
rostopic echo /navigation_cmd
rostopic echo /mission_cmd
```

### Camera

```bash
rosnode list | grep -E 'camera|astra'
rostopic hz /camera/depth/image_rect_raw
rostopic echo -n 1 /camera/depth/camera_info
```

### Scan

```bash
rostopic hz /scan
rostopic echo -n 1 /scan
```

### TF

```bash
rosrun tf tf_echo odom base_footprint
rosrun tf tf_echo base_footprint camera_depth_frame
```

### Map

```bash
rostopic hz /slam_gmapping/entropy
rostopic echo -n 1 /map
curl http://localhost:8000/api/map/latest
```

## Quyet dinh debug hien tai

Tai thoi diem tai lieu nay duoc viet:

- Command low-level da co the chay
- Teleop da duoc toi uu hon so voi natural language path
- Camera feed len Web UI da tung chay
- Map chua on dinh vi van con van de camera stack va TF
- Uu tien tiep theo la lam sach camera launch va TF tree truoc khi quay lai `gmapping`

## Ghi chu van hanh cho robot co 2 camera

- `camera_01` va `camera_02` co the dat o hai do cao khac nhau.
- Camera feed tren Web UI va camera dung cho mapping la hai cau hinh khac nhau.
- Camera feed tren Web UI hien tai doi bang dropdown va API camera topics.
- Camera mapping doi bang tham so `depth_image_topic`, `camera_info_topic`, `output_frame_id` khi chay `depth_scan.launch`.
- Moi lan doi camera mapping, phai kiem tra lai:
  - `rostopic hz`
  - `camera_info`
  - `tf_echo base_footprint <camera_frame>`
  - `/scan`

- Neu `camera_02_depth_frame` khong ton tai trong TF tree nhung van muon dung `camera_02` cho mapping, co the dung mount frame trung gian noi vao `base_link`, roi dat `output_frame_id` cua `/scan` vao mount frame do. Day la huong da duoc dong goi trong `robot/launch/camera_02_mapping.launch`.

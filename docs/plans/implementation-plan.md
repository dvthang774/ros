# Implementation Plan: Natural-Language Control for Kobuki

## 1. Muc tieu

Xay dung he thong cho phep nguoi dung ra lenh tieng Viet de dieu khien robot Kobuki, voi pipeline:

`Web UI -> FastAPI backend -> Ollama intent parser -> ROS bridge -> task dispatcher -> robot subsystems`

He thong duoc chia thanh cac milestone de co the demo tung phan, thay vi phu thuoc vao full-stack AI + navigation + grasping ngay tu dau.

## 2. Pham vi

### 2.1. Must-have

- Nhan lenh tieng Viet tu giao dien web.
- Phan tich lenh thanh JSON co cau truc on dinh.
- Gui lenh sang ROS qua `rosbridge`.
- Robot thuc hien duoc cac tac vu co ban:
  - dung khan cap
  - di thang trong thoi gian ngan
  - xoay trai/phai
  - di toi pose dinh san neu navigation san sang
- Co log, xac nhan thanh cong that bai, va duong lui an toan.

### 2.2. Nice-to-have

- Object fetch flow ban tu dong.
- Phat hien vat the bang camera + depth.
- Tinh toa do 3D cua vat the trong he toa do robot.
- Dieu khien canh tay 4-DOF de gap vat.

### 2.3. Experimental

- Tich hop `LingBot-Map` hoac foundation model 3D.
- Muc tieu sai so gap < 5 mm.
- Pipeline dong bo hoan toan tu text den fetch object khong can can thiep tay.

## 3. Gia dinh va rang buoc

## 3.1. Gia dinh

- Robot Kobuki da co may tinh onboard hoac mot may Linux khac ket noi duoc voi phan cung.
- Robot dang chay ROS 1 va co the mo `rosbridge_websocket` o cong `9090`.
- Mac M3 dong vai tro operator station, chay Web UI, FastAPI va Ollama.
- Co camera depth va lidar da duoc ket noi thanh cong vao ROS.
- Neu co canh tay gap, canh tay co mot ROS interface rieng de nhan command.

## 3.2. Rang buoc

- `ROS Kinetic` la nen tang cu. Neu project dang dung Kinetic, can xac minh tinh tuong thich voi package va Python version.
- Ollama chay native tren macOS la lua chon hop ly; khong nen dua Ollama vao Docker tren Apple Silicon neu uu tien hieu nang.
- Docker tren Mac khong cung cap GPU semantics giong Linux CUDA stack. Moi ky vong ve `LingBot-Map` phai duoc kiem chung bang artifact that.
- `roslibpy` phu hop cho control plane va message exchange, nhung khong phai lua chon tot nhat cho dong streaming data nang neu chua benchmark.

## 4. Kien truc de xuat

## 4.1. Thanh phan

- `frontend`
  - trang web nhap cau lenh
  - hien thi intent JSON
  - hien thi trang thai robot
- `backend-api`
  - REST API hoac WebSocket cho frontend
  - goi Ollama de parse intent
  - validate schema
  - gui command qua `roslibpy`
- `robot-command-contract`
  - schema JSON chuan cho command
  - mapping tu command -> ROS topic/service/action
- `robot-runtime`
  - `rosbridge_server`
  - `task_dispatcher.py`
  - `sensor_fusion_node.py`
  - navigation stack
  - perception stack
  - arm controller

## 4.2. Nguyen tac thiet ke

- Tach `intent parsing` khoi `robot execution`.
- Mọi lenh nguy hiem phai co fallback rule-based.
- Emergency stop khong phu thuoc vao LLM.
- Moi milestone phai demo duoc doc lap.
- Khong dua perception 3D va grasping vao critical path cua milestone dau.

## 5. Command Contract

Tat ca lenh tu backend sang ROS nen su dung mot schema thong nhat.

### 5.1. JSON envelope de xuat

```json
{
  "command_id": "uuid-or-timestamp",
  "source": "web-ui",
  "intent": "stop_robot",
  "parameters": {},
  "priority": "high",
  "timestamp": "2026-07-22T11:30:00+07:00"
}
```

### 5.2. Tap intent toi thieu

- `stop_robot`
- `move_linear`
- `rotate`
- `go_to_pose`
- `fetch_object`
- `cancel_task`
- `return_home`

### 5.3. Vi du

```json
{
  "command_id": "cmd-0001",
  "source": "web-ui",
  "intent": "move_linear",
  "parameters": {
    "speed_mps": 0.1,
    "duration_sec": 2.0
  },
  "priority": "normal",
  "timestamp": "2026-07-22T11:30:00+07:00"
}
```

```json
{
  "command_id": "cmd-0002",
  "source": "web-ui",
  "intent": "fetch_object",
  "parameters": {
    "target_object": "coc",
    "target_color": "do",
    "target_location_hint": "tren ban"
  },
  "priority": "normal",
  "timestamp": "2026-07-22T11:35:00+07:00"
}
```

## 6. Milestone trien khai

## Milestone 0: Khao sat va xac minh nen tang

### Muc tieu

Xac minh cac thanh phan that su ton tai va chay duoc.

### Cong viec

- Xac minh ROS distro tren robot.
- Liet ke cac node, topic, service hien co.
- Xac minh `rosbridge_server` co the chay on dinh o cong `9090`.
- Xac minh topic dieu khien de cho Kobuki:
  - thuong la `/cmd_vel`
- Xac minh camera va lidar co topic du lieu.
- Xac minh navigation stack da co hay chua:
  - `map`
  - `amcl`
  - `move_base`
- Xac minh arm controller interface neu co canh tay.
- Xac minh Ollama model chay duoc tren Mac M3.

### Deliverable

- Mot tai lieu inventory phan cung va software.
- Bang mapping topic/service/action hien co.
- Ket luan ro:
  - cai gi san sang
  - cai gi con thieu
  - cai gi la rui ro lon

### Exit criteria

- Da ping duoc rosbridge.
- Da publish test lenh stop hoac velocity command thanh cong.
- Da xac minh Ollama tra ve JSON hop le tren mot tap prompt mau.

## Milestone 1: Vertical slice nho nhat

### Muc tieu

Tao demo dau tien:

`text command -> parsed JSON -> publish ROS command -> robot phan hoi`

### Cong viec backend

- Tao FastAPI app toi thieu.
- Tao endpoint `POST /commands`.
- Goi Ollama de chuyen cau lenh thanh JSON.
- Validate output bang schema.
- Neu schema fail, tra loi loi co cau truc.
- Tich hop `roslibpy` de publish len topic `robot_task_cmd`.

### Cong viec frontend

- Tao mot trang web don gian:
  - o nhap lenh
  - nut gui
  - khung hien thi JSON
  - khung hien thi response

### Cong viec ROS

- Tao `task_dispatcher.py`.
- Subscribe topic `/robot_task_cmd`.
- Log command nhan duoc.
- Implement it nhat:
  - `stop_robot`
  - `move_linear`
  - `rotate`

### Deliverable

- Web UI gui duoc lenh.
- Robot nhan duoc lenh qua rosbridge.
- Co video hoac log demo lenh `dung lai`, `di thang`, `xoay`.

### Exit criteria

- 10/10 lenh co ban duoc parse va execute dung.
- Lenh `stop_robot` co do tre thap va luon uu tien.

## Milestone 2: Chuan hoa command va safety layer

### Muc tieu

Lam he thong du manh de chay lap lai, co bao ve an toan.

### Cong viec

- Dinh nghia schema JSON bang Pydantic.
- Them `command_id`, `priority`, `timestamp`, `source`.
- Them trang thai command:
  - `queued`
  - `running`
  - `succeeded`
  - `failed`
  - `cancelled`
- Tao topic phan hoi:
  - `/robot_task_status`
- Implement timeout cho command.
- Implement mutex hoac state machine don gian de tranh chay hai command dieu khien base cung luc.
- Implement hard-coded handler cho `stop_robot`.
- Them audit log cho moi request.

### Deliverable

- Contract command ro rang.
- Backend co validation va error handling tot.
- Robot co topic status de frontend doc va hien thi.

### Exit criteria

- Khong co command malformed di vao runtime.
- Stop command co the chen ngang command dang chay.

## Milestone 3: Navigation integration

### Muc tieu

Cho phep robot di den vi tri muc tieu thay vi chi nhan motion primitive.

### Cong viec

- Xac minh navigation stack san sang:
  - map
  - localization
  - planner
- Them intent `go_to_pose`.
- Trong `task_dispatcher`, map intent nay toi `move_base`.
- Dinh nghia format pose:
  - `x`
  - `y`
  - `yaw`
  - `frame_id`
- Neu navigation chua san sang, tao che do gia lap:
  - log command
  - tra ve status unsupported

### Deliverable

- Robot nhan lenh di toi pose co dinh.
- Frontend nhan status tu tien trinh navigation.

### Exit criteria

- Robot di den duoc it nhat 3 pose trong khu test voi sai so chap nhan duoc.
- Co xu ly timeout va cancel.

## Milestone 4: Perception baseline

### Muc tieu

Co duoc pipeline nhan biet vat the va uoc luong vi tri ma khong phu thuoc ngay vao foundation model 3D.

### Cong viec

- Dinh nghia output can co:
  - ten vat
  - score
  - toa do trong camera frame
  - toa do trong robot frame
- Lam baseline perception:
  - object detector 2D neu co
  - lay depth tai tam bbox
  - transform sang `base_link` bang TF
- Neu chua co detector:
  - cho phep inject toa do test tu script
- Tao topic:
  - `/perception/object_candidates`
  - `/perception/target_pose`

### Deliverable

- Co the lay duoc object pose cho mot so vat mau.
- Co log sai so coarse thay vi hua muc tieu 5 mm.

### Exit criteria

- Object pose du oc phuc vu cho viec canh tay reach toi mot vung muc tieu hop ly.

## Milestone 5: Arm control va IK

### Muc tieu

Cho phep canh tay nhan mot target pose va di den vi tri do mot cach lap lai duoc.

### Cong viec

- Xac minh so bac tu do that su cua canh tay.
- Dinh nghia cac frame:
  - `arm_base_link`
  - `tool_link`
  - `gripper_link`
- Viet solver IK don gian neu co the dung hinh hoc.
- Neu co package san co, uu tien dung package san co thay vi viet tay.
- Tao interface command cho arm:
  - `reach_pose`
  - `open_gripper`
  - `close_gripper`
  - `stow_arm`
- Tich hop vi dieu khien qua `rosserial` hoac giao tiep khac.

### Deliverable

- Canh tay di den duoc mot tap pose test.
- Co sequence open/close/stow.

### Exit criteria

- Repeatability dat muc demo trong khu vuc nho.
- Co stop behavior neu IK khong giai duoc.

## Milestone 6: Object fetch orchestration

### Muc tieu

Ghep navigation, perception va arm thanh mot flow ban tu dong.

### Cong viec

- Implement flow cho `fetch_object`:
  - nhan target object
  - di den khu vuc nghi ngo
  - quet vat the
  - chon target pose
  - canh tay reach
  - grip
  - stow
- Them retry logic:
  - perception retry
  - grasp retry
- Them fail-safe:
  - dung neu mat object
  - dung neu arm error
  - dung neu base khong localization duoc

### Deliverable

- Demo fetch object ban tu dong trong mot scenario kiem soat.

### Exit criteria

- Hoan thanh duoc full flow trong mot tap dieu kien test da dinh nghia truoc.

## Milestone 7: Tich hop foundation model 3D neu kha thi

### Muc tieu

Chi them `LingBot-Map` neu artifact thuc te tao gia tri ro rang so voi baseline.

### Cong viec

- Xac minh repo/image/model cua `LingBot-Map`.
- Dinh nghia input va output exact:
  - image
  - depth
  - point cloud
  - object query
  - 3D pose
- Benchmark:
  - latency
  - memory
  - throughput
  - do chinh xac tuong doi voi baseline
- Quy hoach fallback:
  - neu service down, quay ve baseline perception

### Deliverable

- Bao cao benchmark so sanh baseline va foundation model.

### Exit criteria

- Chi giu thanh phan nay trong production path neu no tot hon baseline mot cach ro rang.

## 7. Cau truc thu muc de xuat

```text
docs/
  idea.md
  plans/
    implementation-plan.md
    milestone-0-inventory.md
    test-plan.md
backend/
  app/
    main.py
    schemas.py
    llm_parser.py
    ros_client.py
frontend/
  templates/
    index.html
robot/
  launch/
    system_bringup.launch
  scripts/
    task_dispatcher.py
    sensor_fusion_node.py
  config/
    static_transforms.yaml
    command_contract.yaml
docker/
  Dockerfile
  docker-compose.yml
tests/
  prompts/
  integration/
```

## 8. Docker va runtime strategy

## 8.1. Nen chay trong Docker

- FastAPI backend
- frontend neu can tach rieng
- cac service phu tro CPU-only

## 8.2. Nen chay native tren Mac

- Ollama

## 8.3. Nen chay tren robot

- ROS core stack
- rosbridge
- task dispatcher
- sensor stack
- navigation
- arm controller

## 8.4. Khuyen nghi

- Khong assume `LingBot-Map` co the tan dung Apple GPU/Neural Engine qua Docker neu chua test.
- Dung `host.docker.internal` cho backend goi Ollama la hop ly.

## 9. Test plan

## 9.1. Unit test

- parser tra ve JSON hop le
- schema validation
- mapping intent -> command handler
- error handling cho malformed payload

## 9.2. Integration test

- frontend -> backend
- backend -> Ollama
- backend -> rosbridge
- rosbridge -> task dispatcher
- task dispatcher -> `/cmd_vel`

## 9.3. Field test

- test stop command
- test move command
- test go_to_pose
- test object localization
- test arm reach
- test grasp cycle

## 9.4. Acceptance scenario

- Nguoi dung nhap: `Dung lai ngay`
- Nguoi dung nhap: `Tien len 20 centimet`
- Nguoi dung nhap: `Xoay trai 30 do`
- Nguoi dung nhap: `Di den diem A`
- Nguoi dung nhap: `Lay cai coc do tren ban`

## 10. Rui ro chinh va giam thieu

### Rui ro 1: ROS distro qua cu

- Tac dong:
  - package khong con tuong thich
  - Python environment kho dung
- Giam thieu:
  - chot distro that su
  - neu can, gom backward compatibility thanh mot task rieng

### Rui ro 2: LLM parse sai lenh

- Tac dong:
  - robot hieu sai y nguoi dung
- Giam thieu:
  - schema validation
  - prompt template ro rang
  - fallback rule cho lenh critical

### Rui ro 3: rosbridge latency hoac mat ket noi

- Tac dong:
  - command drop
  - status mismatch
- Giam thieu:
  - reconnect logic
  - command ack
  - timeout va retry co gioi han

### Rui ro 4: Perception 3D khong on dinh

- Tac dong:
  - khong lay duoc target pose
- Giam thieu:
  - baseline 2D + depth
  - fallback manual target injection

### Rui ro 5: Arm grasping kho lap lai

- Tac dong:
  - demo fetch object that bai
- Giam thieu:
  - tach arm test bench rieng
  - calibration frame ky
  - ha muc tieu giai doan dau thanh pick-place co kiem soat

## 11. Tieu chi nghiem thu theo giai doan

- Gate A:
  - text -> JSON dung va on dinh
- Gate B:
  - JSON -> ROS command dung
- Gate C:
  - robot base thuc hien motion command an toan
- Gate D:
  - navigation toi pose thanh cong
- Gate E:
  - perception xuat target pose dung format
- Gate F:
  - arm thuc hien reach/grip/stow
- Gate G:
  - full fetch demo thanh cong trong test setup

## 12. Thu tu uu tien de thuc thi ngay

1. Chot inventory he thong that te.
2. Dung `rosbridge` va test publish stop/move command.
3. Tao `task_dispatcher.py` voi 3 lenh co ban.
4. Tao FastAPI + Web UI nho nhat.
5. Noi Ollama vao parser voi schema validation.
6. Them status topic va safety layer.
7. Moi bat dau navigation integration.
8. Sau do moi lam perception va arm.
9. Chi tich hop `LingBot-Map` sau khi baseline da chay.

## 13. De xuat tai lieu tiep theo

Sau file nay, nen viet them:

- `docs/plans/milestone-0-inventory.md`
- `docs/plans/test-plan.md`
- `docs/plans/command-contract.md`
- `docs/plans/risk-register.md`

## 14. Ket luan

Huong dung la xay mot vertical slice nho, on dinh, co the demo som, thay vi thiet ke full autonomous fetch system ngay tu dau. `idea.md` co gia tri nhu tai lieu dinh huong, nhung implementation path nen di theo milestone, command contract va test gate cu the nhu tren.

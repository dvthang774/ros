# Y tuong va co so ly thuyet cho project

Tai lieu nay duoc viet lai de phu hop voi codebase hien tai. Trong trang thai hien nay, project khong phai la bai toan dieu khien bang cu chi tay hay he thong gap vat hoan chinh. Day la mot nen tang dieu khien robot Kobuki bang ngon ngu tu nhien, trong do Web UI gui lenh tieng Viet den backend, backend phan tich lenh thanh command co cau truc, sau do day command vao ROS de cac node chuyen trach thuc thi.

Pipeline tong quat:

`Web UI -> FastAPI backend -> parser intent -> rosbridge -> ROS command topics -> robot runtime`

Muc tieu ky thuat hop ly cua project la:

- Cho phep nguoi van hanh nhap lenh tu nhien bang tieng Viet.
- Chuan hoa lenh thanh JSON contract on dinh.
- Tach ro lop ra quyet dinh va lop thuc thi robot.
- Ho tro ba nhom tac vu: dieu khien truc tiep, dieu huong navigation, va mission muc cao.
- Co co che phan hoi trang thai va xu ly dung khan cap.

---

## 1. Bai toan can giai

Neu cho robot nhan truc tiep cau lenh tu nhien, he thong se gap ba van de:

1. Ngon ngu tu nhien mo ho, co the mang y nghia khong day du.
2. Robot can command xac dinh, co tham so ro rang, khong phai cau van ban mo.
3. Lenh dieu khien robot la bai toan an toan, khong duoc de LLM tac dong truc tiep vao actuator ma khong qua rang buoc.

Vi vay, project duoc thiet ke theo huong co mot lop trung gian goi la `command contract`. Lop nay bien doi cau lenh nhu:

- "di thang 0.5 met"
- "quay trai 2 giay"
- "di den ban"
- "tim coc tren ban"

thanh cac command co schema ro rang, vi du:

```json
{
  "command_id": "cmd-123456",
  "intent": "move_linear",
  "parameters": {
    "target_distance_m": 0.5,
    "speed_mps": 0.1
  },
  "priority": "normal",
  "source": "web-ui",
  "timestamp": "2026-07-24T10:00:00Z"
}
```

Y nghia ly thuyet cua huong nay la dua bai toan "hieu ngon ngu" va bai toan "thi hanh robot" thanh hai lop doc lap. Nhu vay, he thong de kiem thu hon, de debug hon, va an toan hon.

---

## 2. Nguyen ly kien truc

Project hien tai dang theo mo hinh `deliberation layer` va `execution layer`.

### 2.1. Deliberation layer

Day la lop suy dien va chuan hoa lenh, gom:

- Web UI de nhap lenh
- FastAPI backend
- parser rule-based + LLM
- schema validation bang Pydantic

Chuc nang chinh:

- nhan input tu nguoi dung
- phan tich y dinh
- chuan hoa tham so
- sinh command JSON hop le
- route command den dung ROS topic

Trong codebase hien tai, backend route lenh theo `intent`:

- motion intents -> `/robot_task_cmd`
- navigation intents -> `/navigation_cmd`
- mission intents -> `/mission_cmd`

Day la thiet ke dung ve mat he thong vi no tranh viec mot node duy nhat phai xu ly moi loai lenh.

### 2.2. Execution layer

Day la lop ROS runtime, gom cac node chuyen biet:

- `task_dispatcher.py`
- `navigator_adapter.py`
- `mission_orchestrator.py`
- `object_localizer.py`

Moi node chi chiu trach nhiem mot lop hanh vi xac dinh:

- `task_dispatcher.py` thuc hien chuyen dong co ban bang `Twist`
- `navigator_adapter.py` gui muc tieu den `move_base`
- `mission_orchestrator.py` dieu phoi mission `fetch_object`
- `object_localizer.py` xu ly hoac gia lap buoc xac dinh vi tri vat the

Ve mat ly thuyet, day la mo hinh phan cap hanh vi:

- cap thap: velocity control
- cap trung: navigation to pose/waypoint
- cap cao: mission sequencing

Phan cap nhu vay giup giam do phuc tap va cho phep thay the tung thanh phan ma khong lam vo toan bo he thong.

---

## 3. Command contract la trung tam cua he thong

Trong project nay, `ParsedCommand` dong vai tro la hop dong giua AI/backend va robot runtime. Day la y tuong quan trong nhat can giu on dinh.

Thanh phan cot loi cua contract:

- `command_id`: dinh danh duy nhat de doi soat log va status
- `intent`: y dinh da duoc chuan hoa
- `parameters`: tham so thi hanh
- `priority`: uu tien, dac biet cho stop
- `source`: nguon phat sinh lenh
- `timestamp`: moc thoi gian de audit va sap xep

Tap intent hien co trong code phu hop cho giai doan prototype:

- `stop_robot`
- `move_linear`
- `rotate`
- `go_to_pose`
- `go_to_waypoint`
- `fetch_object`
- `cancel_task`
- `return_home`

Ly do phai co tap intent huu han:

- tranh de parser sinh lenh ngoai pham vi robot chua ho tro
- de validation som truoc khi publish sang ROS
- de frontend va backend de hien thi trang thai ro rang

Noi cach khac, LLM khong duoc "dieu khien robot", ma chi duoc de xuat mot command trong mot khong gian han che.

---

## 4. Co so ly thuyet cho tung lop thuc thi

## 4.1. Dieu khien truc tiep bang velocity

Node `task_dispatcher.py` hien thuc cac intent `move_linear` va `rotate` bang cach publish `geometry_msgs/Twist`.

Day la lop react nhanh nhat, phu hop cho:

- di thang quang ngan
- quay tai cho
- dung khan cap

Hai che do duoc ho tro:

- duration-based motion
- distance-based linear motion dua tren odometry

Y nghia ly thuyet:

- `Twist` la command dong hoc don gian nhat cho mobile base
- odometry duoc dung de dong vong voi bai toan di theo quang duong
- toc do va thoi gian deu bi clamp de gioi han hanh vi nguy hiem

Trong code hien tai, lop nay da co nhieu rang buoc dung:

- gioi han `max_linear_speed`
- gioi han `max_angular_speed`
- gioi han `max_duration_sec`
- su dung `odom` de do quang duong da di
- ho tro `stop_robot` va `cancel_task`

Ve mat ly thuyet dieu khien, day chua phai closed-loop controller day du, nhung du cho milestone MVP vi robot van co phan hoi tu odometry de ket thuc chuyen dong theo quang duong.

## 4.2. Navigation muc tieu cao

Node `navigator_adapter.py` la lop ket noi giua command contract va `move_base`.

Nhiem vu:

- nhan `go_to_pose`, `go_to_waypoint`, `return_home`
- bien doi du lieu thanh `MoveBaseGoal`
- theo doi ket qua action server
- publish status nguoc lai cho backend

Day la mo hinh kinh dien trong ROS:

- lop planning va obstacle avoidance nam trong `move_base`
- lop business logic ben ngoai chi can cap muc tieu

Project dang dung file `waypoints.yaml` de luu cac diem moc nhu `home`, `table_zone`... Day la cach hop ly cho giai doan dau vi:

- khong can semantic mapping phuc tap
- nguoi van hanh co the goi dich den bang ten
- de kiem soat va de demo

Ve ly thuyet robot, waypoint navigation giai quyet bai toan "di den khu vuc nao" thay vi "ra lenh van toc ra sao". Day la muc tru tuong cao hon, giam tai cho nguoi dung.

## 4.3. Mission orchestration

Node `mission_orchestrator.py` la thanh phan quan trong nhat neu project muon vuot qua muc teleop.

Voi intent `fetch_object`, node nay khong dieu khien dong co truc tiep. No thuc hien chuoi hanh dong:

1. Dieu huong den vung tim kiem bang navigation.
2. Dung map/localization de biet pose hien tai cua robot trong he `map`.
3. Goi vision node de xac dinh vi tri muc tieu.
4. Nhan `target_pose` cua vat, sau do dua ve he toa do ma manipulation stack can dung.
5. Goi manipulation subsystem de thuc hien pregrasp, grasp, lift.
6. Ket thuc mission voi message tong hop.

Ve ly thuyet, day la mot `stateful task coordinator`. Gia tri cua no nam o cho:

- chuyen mot muc tieu cap cao thanh chuoi buoc cap thap
- cho phep timeout, cancel va handling loi tung giai doan
- tach mission logic khoi navigation logic va perception logic

Day la kien truc phu hop neu sau nay muon mo rong thanh:

- fetch object that
- inspect area
- patrolling
- return and dock

## 4.4. Perception va object localization

`object_localizer.py` hien dang o che do mock. Dieu nay khong phai diem yeu, ma la mot chon lua kien truc dung cho giai doan som.

Hien tai node nay:

- nhan `vision_cmd`
- gia lap qua trinh tim vat
- tra `vision_status`
- publish `vision/target_pose`

Y nghia ly thuyet cua mock perception:

- cho phep kiem thu mission flow truoc khi co detector that
- xac thuc command contract va feedback contract
- tach rui ro perception ra khoi rui ro backend va navigation

Khi nang cap sau nay, node nay co the thay bang:

- detector 2D + depth back-projection
- RGB-D object detector
- tracker ket hop depth

Ve mat he toa do, perception stack can tach ro 3 lop:

- `object_pose_camera`: pose cua vat trong he camera
- `object_pose_base_link`: pose cua vat quy doi ve than robot
- `object_pose_map`: pose cua vat trong map neu can luu semantic target theo ban do

Trong execution layer cho mobile manipulation, huong dung nhat la:

- navigation dung `map` va `amcl` de biet robot dang o dau
- perception suy ra vi tri vat the tu RGB-D
- TF transform dua pose vat ve `base_link`
- manipulation stack thao tac dua tren `base_link`

Nhu vay, bai toan duoc tach dung:

- `map` dung de dinh vi robot va route den search zone
- `vision` dung de dinh vi vat trong khong gian cuc bo quanh robot
- `manipulation` dung `base_link` de giai IK va reach/grasp

Luu y quan trong: repo hien tai moi dung o muc "xac dinh vi tri vat the", chua co stack grasping hay arm controller that su trong code.

---

## 5. Vai tro cua backend va LLM

Backend FastAPI khong chi la API server, ma la `control gateway`.

Chuc nang ly thuyet cua backend:

- chuan hoa dau vao tu nguoi
- chon parser phu hop
- validate schema
- publish qua `roslibpy`
- luu status moi nhat
- expose map va camera cho Web UI

He thong dang di theo huong hop ly:

- lenh `stop_robot` co duong rule-based uu tien cao
- cac lenh khac moi can parser LLM
- backend luu `queued status` truoc khi runtime cap nhat

Day la nguyen tac ky thuat quan trong khi dua LLM vao he thong robot:

- LLM chi duoc phep dien giai lenh
- validation va routing phai xay ra ben ngoai LLM
- execution path phai xac dinh va kiem chung duoc

Neu bo qua lop nay, he thong se rat kho debug khi parser sinh sai tham so hoac intent.

---

## 6. Feedback loop va observability

Project da co co so cho `feedback loop` thong qua:

- `/robot_task_status`
- `/navigation_status`
- `/mission_status`
- `/vision_status`

Backend doc cac kenh nay va tra trang thai ve Web UI. Day la phan rat quan trong ve mat ly thuyet he thong:

- command khong chi can "gui di", ma can "co xac nhan da xu ly"
- phai phan biet duoc `queued`, `running`, `succeeded`, `failed`, `cancelled`
- nguoi van hanh can thay trang thai de quyet dinh lenh tiep theo

Ngoai ra, backend con expose:

- map snapshot
- camera snapshot

Hai kenh nay giup giao dien khong chi la noi gui lenh, ma con la noi giam sat tinh huong. Ve kien truc HRI, day la mot `shared situational awareness interface`.

---

## 7. Safety va gioi han ky thuat

Day la phan bat buoc phai no ro trong tai lieu vi project lien quan truc tiep den robot di chuyen that.

### 7.1. Safety hien co

- `stop_robot` duoc uu tien cao
- command duoc route theo intent thay vi cho runtime tu suy doan
- motion command bi gioi han toc do va thoi gian
- mission co timeout
- navigation co cancel path

### 7.2. Gioi han hien co

- perception dang la mock, chua phai detector that
- `fetch_object` moi dung o muc navigate + localize, chua co thao tac gap vat
- chat luong NLU phu thuoc vao prompt va model Ollama
- neu odometry hoac move_base khong on dinh, behavior cap cao se that bai theo
- backend va rosbridge la network hop trung gian, can theo doi do tre va kha nang mat ket noi

### 7.3. He qua cho pham vi project

Vi nhung gioi han tren, mo ta dung cho project hien tai nen la:

"He thong dieu khien robot Kobuki bang ngon ngu tu nhien, co kha nang teleop co cau truc, navigation den waypoint/pose, va thuc thi mission fetch_object o muc dieu phoi va dinh vi muc tieu."

Khong nen mo ta qua kha nang la:

- da co grasping tu dong hoan chinh
- da co gesture control
- da co visual servoing dong vong
- da co autonomous manipulation end-to-end

---

## 8. Bo sung nghien cuu cho bai toan dieu khien canh tay may

Phan nay bo sung huong thiet ke cu the de project co the dieu khien tay may that o giai doan sau. Muc tieu khong phai viet lai mot stack manipulation tu dau, ma tan dung cach ma ROS va MoveIt da giai quyet bai toan nay.

### 8.1. Bai hoc kien truc tu Jupiter Robot

Qua cac tai lieu cong khai co the tim thay, Jupiter Robot duoc mo ta la mot nen tang giao duc va service robotics co ho tro `mobile manipulation` va xay dung tren ROS. Cac mo ta cong khai khong cho thay day du toan bo stack noi bo, nhung huong kien truc ma he thong nay goi y la rat ro:

- de mobile base va arm thanh hai subsystem tach biet
- dung ROS standard interfaces thay vi hard-code dong hoc trong tung app
- dua planning vao MoveIt
- dua thi hanh cap thap vao controller hoac servo driver

Phan quan trong can hoc o day khong phai la "copy dung Jupiter", ma la sao chep dung nguyen tac:

- arm la mot execution subsystem rieng
- mission layer khong noi truc tiep voi servo
- perception tra ve target pose
- manipulation layer tu giai IK, lap ke hoach va execute

### 8.2. Kien truc nen co cho arm tren ROS Kinetic

Vi he thong cua ban dang dung ROS Kinetic, huong dung nhat la `MoveIt 1` ket hop voi `ros_control` hoac driver Dynamixel phu hop.

Kien truc de xuat:

`mission_orchestrator -> manipulation_adapter -> MoveIt move_group -> FollowJointTrajectory -> servo driver -> arm joints`

Phan tach lop:

- `mission_orchestrator`: quyet dinh khi nao can pick/place
- `manipulation_adapter`: chuyen target pose thanh yeu cau cho MoveIt
- `move_group`: lap ke hoach quy dao, kiem tra collision, giai IK
- `trajectory controller`: dong bo chuyen dong nhieu khop
- `servo driver`: gui lenh that xuong dong co

Day la mo hinh dung cho robot that vi no tranh viec node mission phai tu tinh tung goc khop va tu noi truc tiep voi tung servo.

### 8.3. Mo hinh co khi va bai toan 5-DOF

Neu tay may cua ban theo huong nhe giong Jupiter Robot, mo hinh 5-DOF hop ly thuong la:

- `waist_joint`
- `shoulder_joint`
- `elbow_joint`
- `wrist_pitch_joint`
- `gripper_joint`

Neu can can bang huong tiep can vat tot hon, co the tach co tay thanh:

- `wrist_pitch_joint`
- `wrist_roll_joint`

luc do gripper tro thanh actuator rieng va tong he thong thanh 5 khop + 1 gripper.

Ve mat ly thuyet:

- 4-DOF hoac 5-DOF du cho bai toan pick object don gian tren ban
- nhung bac tu do thap se lam khong gian nghiem IK hep hon
- do do can gioi han bai toan vao cac grasp pose don gian, vi du top grasp hoac side grasp co dinh

Noi cach khac, neu arm cua ban la arm nhe dat tren Kobuki, dung ky vong no giai duoc moi pose 6D trong khong gian nhu arm cong nghiep 6-DOF.

### 8.4. Cac thanh phan phai co trong stack arm

De dieu khien duoc canh tay may that, project can them it nhat 6 lop du lieu va phan mem:

1. `URDF/Xacro`

- mo ta link, joint, limit, inertial, collision, visual
- gan arm vao than robot qua mot `fixed joint`
- dat frame then chot:
  - `base_link`
  - `arm_base_link`
  - `tool0` hoac `gripper_link`

2. `SRDF / MoveIt config`

- planning group cho arm
- planning group cho gripper
- named states: `stow`, `ready`, `pregrasp`, `handover`
- self-collision matrix

3. `Joint state feedback`

- can co `joint_states` that
- neu khong co feedback joint that, MoveIt se planning duoc nhung execution khong dang tin

4. `Controllers`

- `joint_state_controller`
- `arm_controller` kieu `FollowJointTrajectory`
- `gripper_controller` neu tach rieng

5. `Servo/Hardware driver`

- neu dung Dynamixel, can mot lop driver anh xa tu trajectory xuong ID servo, offset, huong quay, va gioi han dong co

6. `TF tree`

- phai dong bo chinh xac giua `base_link`, `camera_link`, `arm_base_link`, `gripper_link`
- sai TF la ly do pho bien nhat lam robot thay dung vat nhung tay gap sai cho

### 8.5. Nen dieu khien bang gi: topic, action hay MoveIt?

Co 3 muc dieu khien va nen dung dung muc:

#### Muc 1: Dieu khien tung khop

Dung khi:

- calibration
- homing
- debug servo
- setup co khi

Dang giao tiep thuong gap:

- `std_msgs/Float64` cho tung joint controller

Khong nen dung muc nay cho mission pick object vi:

- kho dong bo nhieu khop
- khong co planning collision
- kho bao tri

#### Muc 2: Joint trajectory

Dung khi:

- can di qua mot pose khop da biet
- can dong bo nhieu joint muot

Interface chuan:

- `control_msgs/FollowJointTrajectory`

Day la muc thuc thi dung cho arm that, ke ca khi planner o tang tren la MoveIt.

#### Muc 3: Cartesian pose / planning request

Dung khi:

- nguoi dung hoac mission chi biet muc tieu trong khong gian
- can giai IK va collision avoidance

Interface thuc te:

- MoveIt `move_group`
- `moveit_commander`

Voi project nay, `manipulation_adapter.py` nen noi chuyen voi MoveIt, khong nen noi truc tiep voi tung joint controller trong luong chinh.

### 8.6. Mo rong command contract cho arm

Hien tai repo da co `move_linear`, `rotate`, `go_to_pose`, `fetch_object`... Khi them arm, nen mo rong them cac intent rieng:

- `stow_arm`
- `ready_arm`
- `open_gripper`
- `close_gripper`
- `move_arm_joint`
- `move_arm_pose`
- `pick_object`
- `place_object`

Vi du:

```json
{
  "command_id": "cmd-arm-001",
  "intent": "move_arm_pose",
  "parameters": {
    "frame_id": "base_link",
    "position": { "x": 0.48, "y": -0.10, "z": 0.82 },
    "orientation_mode": "top_grasp"
  },
  "priority": "normal",
  "source": "web-ui",
  "timestamp": "2026-07-25T08:00:00Z"
}
```

Va cho mission:

```json
{
  "command_id": "cmd-arm-002",
  "intent": "pick_object",
  "parameters": {
    "target_object": "coc",
    "target_pose_topic": "/vision/target_pose",
    "grasp_type": "top_grasp"
  },
  "priority": "normal",
  "source": "web-ui",
  "timestamp": "2026-07-25T08:05:00Z"
}
```

Tach `pick_object` khoi `fetch_object` la dung ve mat kien truc:

- `fetch_object` = mission cap cao tren mobile manipulator
- `pick_object` = manipulation mission sau khi da co target pose va robot da o dung vi tri

### 8.7. Thiet ke `manipulation_adapter.py`

Node nay nen dong vai tro tuong tu `navigator_adapter.py`, nhung cho arm.

Nhiem vu:

- subscribe `/manipulation_cmd`
- validate intent va tham so
- goi MoveIt de di den named pose hoac target pose
- goi controller gripper
- publish `/manipulation_status`

Khung hanh vi nen co:

- `move_to_named_pose(stow|ready|pregrasp)`
- `move_to_joint_goal(joint_values)`
- `move_to_pose_goal(pose_stamped)`
- `open_gripper()`
- `close_gripper()`
- `stop_execution()`

Neu theo dung phan tang hien tai cua repo, backend se route:

- motion intents -> `/robot_task_cmd`
- navigation intents -> `/navigation_cmd`
- mission intents -> `/mission_cmd`
- manipulation intents -> `/manipulation_cmd`

Do do arm duoc tach thanh mot subsystem ro rang va khong lam ban tang `task_dispatcher`.

### 8.8. Chuoi thuc thi pick object dung cho robot that

Luot chay hop ly nen la:

1. `mission_orchestrator` nhan `fetch_object`.
2. `navigator_adapter` dua robot den `table_zone`.
3. `object_localizer` xuat `target_pose` trong `base_link` hoac frame da biet.
4. `manipulation_adapter` di den `pregrasp`.
5. MoveIt lap ke hoach den grasp pose.
6. gripper mo.
7. arm tien vao pose grasp.
8. gripper dong.
9. arm rut ve `ready` hoac `carry`.
10. mission cap nhat `succeeded/failed`.

Day la dang state machine don gian, nhung dung ve mat he thong va de debug hon nhieu so voi viec tron perception, IK va actuator vao mot node.

### 8.9. Bai toan IK, collision va calibration

Day la 3 diem quyet dinh thanh bai cua arm.

#### IK

Voi arm 5-DOF, IK co the:

- co nghiem nhieu
- khong co nghiem voi mot so huong co tay
- rat nhay voi sai so target pose

Vi vay nen:

- dung mot tap `orientation_mode` huu han
- uu tien `top_grasp` va `front_grasp`
- co fallback sang `pregrasp offset`

#### Collision

MoveIt giup tranh:

- arm va than xe
- arm va cot camera
- arm va ban

Nhung dieu nay chi dung neu URDF collision geometry va TF dung.

#### Calibration

Can hieu chuan:

- offset servo zero
- huong quay servo
- vi tri `arm_base_link`
- ngoai sai camera-arm extrinsic

Neu `object_localizer` tra toa do dung ma arm van gap truot, loi thuong nam o:

- sai `camera_link -> base_link`
- sai `arm_base_link -> base_link`
- sai zero offset joint

### 8.10. Safety cho arm tren mobile base

Khi them arm len Kobuki, can bo sung safety rieng:

- khong cho navigation chay khi arm dang vuon ra ngoai vung an toan
- co named pose `stow` truoc khi robot di chuyen duong dai
- gioi han van toc joint
- gioi han workspace gan mep ban
- co command `cancel_task` huy planning va dung execution

Ngoai ra, nen coi `stop_robot` va `stop_arm` la hai nhanh khac nhau:

- `stop_robot`: dung base ngay
- `stop_arm`: dung trajectory arm va mo gripper neu can

Neu muon don gian, co the cho `cancel_task` cat ca navigation va manipulation trong cung mission.

### 8.11. Lo trinh trien khai phu hop voi repo hien tai

Thu tu hop ly nhat:

1. Them mo ta arm vao URDF/Xacro.
2. Sinh `moveit_config` cho ROS Kinetic.
3. Cau hinh `joint_states` va `FollowJointTrajectory`.
4. Tao `manipulation_adapter.py`.
5. Them intent manipulation vao backend schema va parser.
6. Them `/manipulation_status` vao backend status subscriber.
7. Nang `mission_orchestrator.py` de ho tro `pick_object`.
8. Sau cung moi ghep `fetch_object = navigate + localize + pick`.

Thu tu nay giu cho moi lop deu test duoc doc lap:

- test joint truoc
- test MoveIt truoc
- test gripper truoc
- test pick object sau

---

## 9. Bo sung nghien cuu cho dieu khien bang cu chi tay tren trinh duyet

Huong dieu khien bang cu chi tay phu hop voi project neu duoc dat dung vai tro: day la mot input modality moi cho `command contract`, khong phai mot execution path rieng. Nguoi dung tao cu chi tren webcam cua may operator, trinh duyet phan tich khung xuong tay, sau do map sang command JSON va gui vao backend hien co.

Kien truc de xuat:

`Webcam browser -> MediaPipe Tasks Vision -> gesture mapper -> Command Contract -> FastAPI -> rosbridge -> ROS runtime`

Day la mo hinh `edge vision + central command routing`:

- AI thi giac chay ngay tren browser cua may operator
- backend khong phai xu ly frame video
- robot khong phai chay model hand tracking
- he thong van giu nguyen lop validation va routing tap trung

### 9.1. Vi sao nen chay tren browser

Voi Mac M3, viec chay MediaPipe trong trinh duyet la huong hop ly cho MVP vi:

- giam tai cho FastAPI backend
- tranh stream video lien tuc qua mang xuong robot
- giam do tre giua nhan dien cu chi va phan hoi giao dien
- de trien khai demo vi frontend da co san

Ve mat kien truc, browser luc nay dong vai tro `deliberation edge node`, con backend van la `policy gate`.

### 9.2. Lua chon MediaPipe nao phu hop

Co hai huong phu hop voi web:

#### Huong A: `HandLandmarker`

Dung khi:

- muon tu viet luat phan loai cu chi
- can kiem soat logic chi tiet nhu thumbs-up, victory, fist
- muon dung chung landmarks de ve wireframe va phan tich tuy bien

Uu diem:

- linh hoat
- de debug vi nhin duoc landmarks
- phu hop khi tap gesture nho va on dinh

Nhuoc diem:

- tu viet logic de nhan biet cu chi
- can xu ly `handedness`, mirror va nhieu truong hop bien

#### Huong B: `GestureRecognizer`

Dung khi:

- muon nhan truc tiep mot so cu chi da duoc model ho tro
- muon tan dung model recognition thay vi tu viet heuristics

Uu diem:

- nhanh co prototype
- van tra ve landmarks de ve wireframe

Nhuoc diem:

- phu thuoc vao gesture categories cua model
- kho kiem soat neu muon gesture rat dac thu cho robot

Cho repo nay, huong dung nhat la:

- bat dau bang `HandLandmarker` neu muon tap trung vao 4 cu chi co quy tac ro
- xem `GestureRecognizer` nhu huong nang cap neu can them classifier hoc may sau nay

### 9.3. Wireframe la bat buoc, khong chi la hieu ung UI

Hien thi khung xuong tay tren canvas la mot phan quan trong cua `feedback loop` cho nguoi van hanh.

Tac dung:

- xac nhan camera dang nhin thay tay
- giup phat hien nguoc sang, che ngon, blur
- cho phep debug gesture logic truc quan
- giam so lan nguoi dung gui lenh sai vi khong biet model dang thay gi

Tren web, co the dung:

- `canvas` chong len `video`
- `DrawingUtils.drawConnectors()`
- `DrawingUtils.drawLandmarks()`

Theo tai lieu chinh thuc, `DrawingUtils` la helper de visualize ket qua task vision, con `GestureRecognizer` va `HandLandmarker` deu ho tro processing theo `video` hoac `live stream` mode tren web. Dieu nay phu hop truc tiep voi use case webcam real-time cua project.

### 9.3.a. ROI box la lop chong nhieu can co

Neu webcam gesture nhan toan bo khung hinh, he thong se de bi false trigger boi:

- tay cua nguoi khac di ngang sau operator
- background co chuyen dong manh
- operator dat tay lech vung mong muon
- gesture dung, nhung xuat hien o ria frame va khong nen duoc xem la lenh

Voi repo nay, huong thuc dung nhat la:

- van render toan bo frame va landmarks de debug
- nhung chi chap nhan hand gesture khi tam ban tay nam trong mot `ROI box` co dinh o giua canvas
- neu tay nam ngoai ROI:
  - reset `stable_frames`
  - khong dispatch command
  - neu dang o `gesture teleop mode` thi dua van toc ve `0`

Dieu nay giu dung tri ly hien co:

- frontend lam `edge gating`
- backend van la `policy gate`
- ROS van la `execution layer`

### 9.4. Mapping cu chi nen don gian va it mo ho

Tap cu chi cho robot nen rat nho. Tap lon se lam tang false positive va tang tai nhan thuc cho nguoi van hanh.

Bang mapping de xuat:

- `✊` -> `stop_robot`
- `👍` -> `return_home`
- `✌️` -> `go_to_waypoint`
- `🖐️` -> `fetch_object`

Goi y tham so:

- `go_to_waypoint` co the mac dinh `table_zone`
- `fetch_object` co the mac dinh `target_object=coc`
- `return_home` khong can tham so hoac map sang home waypoint

Dieu quan trong la gesture layer khong duoc publish truc tiep xuong topic ROS. No phai sinh command theo schema backend dang dung.

### 9.5. Logic nhan dang nen uu tien do tin cay hon do phong phu

Neu dung `HandLandmarker`, logic nhan dang nen theo thu tu:

1. Xac dinh co ban tay hop le.
2. Dem so ngon dai dang duoi.
3. Xu ly rieng thumbs-up vi no phu thuoc huong ngon cai.
4. Them `stable frame count`.
5. Them `cooldown` sau moi command.

Khong nen kich hoat command ngay khi thay mot frame hop le. Theo kinh nghiem he thong real-time, can toi thieu:

- `stable_frames`: 10-20 frame
- `cooldown_ms`: 1000-2000 ms
- `min_tracking_confidence`: khoang 0.5 tro len

Theo tai lieu chinh thuc cua MediaPipe Tasks, o che do live stream/video, timestamp phai tang dan, va task co the bo qua frame de giam latency. He qua la logic cua chung ta phai dua tren chuoi frame on dinh, khong duoc gia dinh rang moi frame deu co ket qua.

### 9.6. Backend phai giu quyen validation va routing

Day la diem khong duoc pha vo.

Frontend co the:

- nhan cu chi
- map sang `intent`
- tao payload du kien

Nhung backend moi la noi:

- validate schema bang Pydantic
- kiem tra `intent` co nam trong tap ho tro khong
- bo sung `command_id`, `timestamp`, `source`
- route command den topic ROS dung subsystem

Trong codebase hien tai, backend da co `ParsedCommand`, `CommandIntent`, `CommandPriority`, `CommandRequest`, va `CommandService`. Vi vay khong nen them mot duong di "raw JSON -> ROS" bo qua he thong nay, neu khong se vo nguyen tac ma repo dang xay dung.

Huong dung hon cho gesture la:

#### Cach 1: Gui text command

Frontend gesture map sang cau lenh tieng Viet:

- `✊` -> "dung lai"
- `👍` -> "ve vi tri home"
- `✌️` -> "di den table_zone"
- `🖐️` -> "tim va lay coc"

Sau do goi `POST /api/commands` nhu luong hien tai.

Uu diem:

- tai su dung parser hien co
- khong can mo rong API ngay

Nhuoc diem:

- phu thuoc them mot lop parse khong can thiet

#### Cach 2: Them endpoint gesture rieng

Them endpoint vi du `POST /api/gesture-commands`:

- nhan mot schema gesture nho, vi du `gesture=thumbs_up`
- backend map thang sang `ParsedCommand`
- backend van route qua `CommandService` hoac mot adapter cung chuan

Uu diem:

- on dinh hon
- loai bo bien dong khong can thiet cua NLU

Nhuoc diem:

- can them mot lop API nho

Voi project nay, cach 2 tot hon neu muon dung gesture nhu mot feature nghiem tuc.

### 9.7. Contract de xuat cho gesture input

Neu tao endpoint rieng, payload nen nho va ro:

```json
{
  "gesture": "thumbs_up",
  "source": "web-ui-gesture",
  "confidence": 0.91
}
```

Backend se map noi bo thanh:

```json
{
  "command_id": "cmd-gest-001",
  "intent": "return_home",
  "parameters": {},
  "priority": "normal",
  "source": "web-ui-gesture",
  "timestamp": "2026-07-25T09:30:00Z"
}
```

Neu gesture la `stop`, backend co the set:

- `intent = stop_robot`
- `priority = high`

### 9.8. Luu y khi phat hien thumbs-up

Logic thumbs-up dua tren landmarks la kha nhay cam vi phu thuoc:

- tay trai hay tay phai
- anh mirror trong webcam
- huong camera
- goc nghieng cua ban tay

Vi vay, neu tu viet heuristic, can ket hop:

- `handedness`
- tuong quan `thumb tip`, `thumb ip`, `thumb mcp`
- dieu kien 4 ngon con lai dang gap

Khong nen chi dua vao mot dieu kien `x` hoac `y` don le cho moi truong hop. Neu chay trong giao dien mirror, quy tac tren truc `x` se thay doi theo huong hien thi va quy uoc tay trai/phai.

### 9.9. Safety cho gesture control

Gesture la kenh input tien loi, nhung de gay false trigger hon text command. Vi vay can them safety rieng:

- chi cho phep mot so command cap cao da dinh nghia
- `stop_robot` duoc uu tien va co the nhan ngay
- command khac can debounce
- khi robot dang chay mission, mot gesture moi co the bi bo qua hoac doi thanh `cancel_task`
- giao dien phai hien ro gesture nao vua duoc xac nhan

Nen them tren UI:

- `detected gesture`
- `stable counter`
- `last dispatched command`
- `cooldown state`

### 9.10. Lo trinh tich hop phu hop voi repo

Thu tu trien khai hop ly:

1. Them canvas preview vao giao dien.
2. Tich hop MediaPipe Tasks Vision tren web.
3. Ve wireframe va hien confidence/trang thai detect.
4. Map 4 cu chi co ban.
5. Them debounce + cooldown.
6. Dung thu voi `stop_robot` va `return_home` truoc.
7. Sau khi on dinh moi mo them `go_to_waypoint`.
8. `fetch_object` chi nen bat sau khi mission stack that su san sang.

Khong nen mo `fetch_object` tu gesture ngay tu dau neu perception va manipulation chua that, vi nguoi dung se nhin thay hanh vi "AI co ve thong minh" nhung execution layer chua dam bao.

---

## 10. Huong mo rong phu hop voi repo

Neu can phat trien tiep, thu tu hop ly nen la:

### Giai doan 1: Lam chac nen tang hien co

- tang do on dinh parser command
- bo sung test cho schema va router
- chuan hoa them status message
- hoan thien waypoint va navigation flow that

### Giai doan 2: Thay perception mock bang perception that

- doc RGB-D tu camera
- detect object theo nhan muc tieu
- tinh toa do 3D trong `base_link` hoac `map`
- publish vao `vision/target_pose` dung contract hien co

### Giai doan 3: Nang cap mission thanh tiep can vat

- sau khi localize, chuyen sang bo dieu khien vi mo
- cho robot tien lai den khoang cach muc tieu
- them state machine tiep can va dung an toan

### Giai doan 4: Neu co canh tay that

- bo sung arm controller node
- them intent va mission cho pick/place
- mo rong `fetch_object` thanh mission hoan chinh

Thu tu nay phu hop hon nhieu so voi viec nhay thang vao IK, grasping, hay gesture control khi nen tang command-runtime chua duoc chot.

---

## 11. Bo sung nghien cuu cho xe tu hanh co ban tren ROS Kinetic

Mot xe tu hanh 2D co ban trong ROS Kinetic thuong duoc xay quanh `Navigation Stack`, voi cac package cot loi:

- `map_server`
- `amcl`
- `move_base`
- `costmap_2d`
- `base_local_planner` hoac `dwa_local_planner`

Ve mat du lieu, luong toi thieu la:

`/scan + /odom + /map -> amcl + move_base -> /cmd_vel`

### 11.1. 4 thanh phan phan cung cot loi

- khung gam vi sai co encoder de tao odometry
- cam bien khoang cach de tao `scan`
- mach dieu khien cap thap nhan `cmd_vel`
- may tinh trung tam chay Ubuntu + ROS

### 11.2. Topic va node cot song

- `/odom`
  - du lieu vi tri uoc tinh cua robot
- `/scan`
  - du lieu vat can cho localization va obstacle avoidance
- `/map`
  - ban do tinh do `map_server` nap len
- `/cmd_vel`
  - dau ra van toc cua `move_base` hoac teleop

Node chinh:

- `map_server`
  - nap ban do da tao truoc bang SLAM
- `amcl`
  - dinh vi robot tren ban do bang `scan` va `odom`
- `move_base`
  - nhan goal, lap ke hoach duong di va xuat lenh van toc

### 11.3. TF tree toi thieu

TF can dung theo dang:

`map -> odom -> base_link -> laser`

Trong do:

- `map -> odom`
  - localization layer quan ly
- `odom -> base_link`
  - base driver/odometry quan ly
- `base_link -> laser`
  - static transform tu URDF hoac static publisher

Neu cay TF sai, `amcl`, `move_base`, va RViz deu se cho hanh vi sai.

### 11.4. Quy trinh 5 buoc trien khai

1. Tao URDF/Xacro cho base, banh xe, va cam bien.
2. Chot TF tree va kiem tra bang cong cu TF.
3. Teleop robot de tao map bang SLAM roi luu map.
4. Cau hinh costmap, footprint, local planner.
5. Chay `map_server + amcl + move_base` va gui goal tu RViz.

### 11.5. Anh xa vao codebase hien tai

Repo nay khong phai chi la mot xe tu hanh thuan `move_base`, ma la mot he thong command-driven nhieu modality. Tuy vay, lop execution cho base van map ro vao kien truc kinh dien cua ROS 1:

- `task_dispatcher.py`
  - xu ly low-level motion
- `navigator_adapter.py`
  - la adapter giua command contract va `move_base`
- Web UI map
  - doc `/map`
- WebSocket teleop
  - publish truc tiep `/cmd_vel` de giam do tre

Noi cach khac, neu muon robot tu hanh that, stack `map -> amcl -> move_base` van la cot song cho phan mobile base.

### 11.6. Luu y tinh den ngay Saturday, July 25, 2026

Theo REP-3, ROS Kinetic co vong doi `May 2016 - May 2021`. Open Robotics da cong bo `Kinetic Kame officially end of life` vao `May 14, 2021`. Ubuntu `16.04.7 LTS` van con trang tai image, nhung la nen tang da cu. Quan trong hon, ROS 1 Noetic, ban ROS 1 cuoi cung, da het vong doi vao `May 31, 2025`. Suy ra tinh den `July 25, 2026`, toan bo ROS 1 deu da EOL.

Tac dong thuc te voi project:

- neu muc tieu la demo va giu he Kobuki/ROS Kinetic hien co, van co the tiep tuc
- neu muc tieu la van hanh lau dai, bao tri de dang, va ecosystem moi, nen co lo trinh chuyen sang ROS 2

### 11.7. Kien truc nang cao cho repo nay khac gi xe tu hanh tieu chuan

Phan tren mo ta `navigation stack` theo dang co dien cua mot xe tu hanh 2D:

- `gmapping`
- `map_server`
- `amcl`
- `move_base`

Nhung repo nay da vuot qua bai toan mobile navigation don thuan. He thong da co hoac dang huong toi:

- 2 camera RGB-D
- command contract da tach lop
- Web UI / FastAPI / gesture control
- mission orchestration
- arm manipulation 5-DOF

Vi vay, can tach ro hai muc kien truc:

#### Muc A: Baseline chay duoc tren ROS Kinetic hien tai

- giu `map_server + amcl + move_base`
- dung `/scan` 2D hoac front depth-scan da bien doi de phuc vu mobile base
- coi `navigator_adapter.py` la cau noi tu command contract den `move_base`

#### Muc B: Kien truc nang cao de phuc vu ca navigation va manipulation

Neu muon mobile base va arm cung chia se mot nhan thuc khong gian tot hon, co the nang cap len mo hinh:

- 2 RGB-D cameras
- 2D occupancy cho `move_base`
- 3D obstacle representation cho manipulation

Trong logic he thong, dieu nay dan toi mot huong tich hop hop ly:

- mobile base van can mot projection 2D on dinh de local planning va global planning
- arm/manipulation can them bieu dien 3D de tranh mat ban, mep ban, cot camera, va obstacle cao

Noi cach khac, `move_base` van la trai tim cua mobile autonomy, nhung perception layer co the can nang cap de phuc vu dong thoi:

- route planning 2D
- collision awareness 3D

### 11.8. Cach nhin dung ve RTAB-Map trong kien truc nay

Ve mat he thong, `rtabmap_ros` la mot lua chon nang cao hop ly neu muc tieu la:

- dong bo 2 camera RGB-D
- tao ban do 3D tot hon
- tai su dung depth perception cho ca navigation va manipulation

Nhung can noi ro:

- day la huong nang cap kien truc
- khong phai trang thai da duoc repo nay trien khai xong
- no khong thay the toan bo `move_base`

Neu sau nay dung `rtabmap_ros`, cach hop ly nhat la:

- van giu mobile execution qua `move_base`
- dung perception/SLAM 3D de sinh them lop nhan thuc cho mission va arm

### 11.9. The Table Dilemma trong repo nay

Voi robot co tay may, bai toan khong chi la "xe co den duoc ban hay khong" ma la:

- xe co tiep can du gan de tay gap toi vat hay khong
- xe co tranh bao sai mat ban thanh vat can 2D hay khong
- arm co biet mat ban la obstacle 3D hay khong

Do do, costmap cho mobile base va collision scene cho arm khong nen coi la cung mot lop du lieu duy nhat.

Huong kien truc dung hon la:

- mobile base su dung obstacle projection phu hop cho `move_base`
- arm su dung them collision scene 3D

Dieu nay giai thich vi sao repo nay can nghi den 2 tang:

- 2D navigation representation
- 3D manipulation representation

### 11.10. Container hoa la huong giam rui ro dung

Voi ROS Kinetic, Python 2.7 la rang buoc cu. Trong khi do:

- FastAPI
- MediaPipe browser workflow
- backend tooling moi

deu nghieng manh ve Python 3 va runtime moi.

Ve mat kien truc, container hoa thanh hai moi truong la mot huong dung:

- moi truong ROS Kinetic / Ubuntu 16.04 cho hardware va ROS runtime cu
- moi truong backend moi cho FastAPI, orchestration, va Web UI service

`rosbridge` khi do dong vai tro cau noi control plane giua hai the gioi.

Day la quyet dinh kien truc hop ly vi no:

- giam xung dot Python
- khong bat buoc dap bo ROS runtime cu
- giu duoc command contract hien tai

### 11.11. Use case dai dien nhat cua kien truc hien tai

Use case tong hop va dai dien nhat cho toan bo he thong nay khong phai la:

- chi navigation
- chi gesture
- chi grasping

ma la:

`Fetch Object via Gesture`

Vi use case nay bat buoc dong bo tat ca cac lop:

- Web UI edge perception
- FastAPI policy gate
- command contract
- `navigator_adapter.py`
- `move_base`
- object localization
- arm planning/execution
- runtime status propagation

Day chinh la use case nen duoc dung lam `system integration benchmark` cho repo.

---

## 12. Ket luan

Ve ban chat, day la mot project giao thoa giua:

- Human-Robot Interaction
- Natural Language Interface
- ROS-based robot execution
- Mission-level orchestration

Gia tri thuc su cua repo hien tai nam o cho no da dat duoc bo khung ky thuat dung:

- co command contract
- co phan tang thuc thi theo lop
- co feedback status
- co kha nang mo rong sang navigation va perception

Vi vay, phan "ly thuyet phu hop project" nen tap trung vao cac nguyen ly:

- tach hieu lenh va thuc thi lenh
- chuan hoa command contract
- phan cap hanh vi robot
- uu tien safety va observability
- phat trien perception/manipulation theo lo trinh tang dan

Do la huong mo ta dung va sat nhat voi codebase hien tai.

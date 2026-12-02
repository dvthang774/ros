# Arm Control Implementation Plan

## 1. Muc tieu

Xay dung lo trinh trien khai cho subsystem dieu khien canh tay may tren Kobuki, theo dung kien truc phan tang cua repo hien tai:

`Web UI / API -> Command Contract -> manipulation_adapter -> MoveIt / controllers -> servo driver -> arm hardware`

### Current runtime status

The current physical baseline is more specific than the original plan:

- 5 Dynamixel AX-12 servos are configured through `rchomeedu_arm`.
- The real controller launch uses Python 2 and `/dev/ttyUSB0` at 1 Mbps.
- `manipulation_adapter.py` executes named poses, joint goals, gripper open/close, and stop/hold.
- Motion is interpolated at a bounded speed instead of sending one abrupt target.
- Physical acceptance, URDF/TF, MoveIt, IK, collision checking, and grasp execution are still open work.

The implementation status below must not be confused with physical acceptance. A successful ROS status message is not enough without controller feedback and a clear hardware test result.

Tai lieu nay khong di theo milestone chung chung, ma di theo **ten chuc nang** can co cua subsystem arm. Moi phase deu co:

- pham vi chuc nang
- thanh phan can them
- cach test
- tieu chi xac thuc de duoc phep chuyen phase

## 2. Nguyen tac thiet ke

- Khong dieu khien servo truc tiep tu `mission_orchestrator.py`.
- Moi chuc nang arm phai di qua mot lop adapter rieng.
- Dung `MoveIt 1` tren ROS Kinetic cho planning va IK khi can pose-space motion.
- Dung `trajectory_msgs/JointTrajectory` lam command interface uu tien cho arm execution.
- Duy tri `sensor_msgs/JointState` tren `/joint_states` lam feedback nguon su that cho simulator va robot that.
- Chia ro:
  - `joint-level control`
  - `trajectory execution`
  - `pose-level planning`
  - `grasp orchestration`
- Moi phase phai demo doc lap duoc truoc khi ghep vao mission `fetch_object`.

## 3. Command surface de xay

Tap chuc nang can co cua arm:

- `stow_arm`
- `ready_arm`
- `open_gripper`
- `close_gripper`
- `move_arm_joint`
- `move_arm_pose`
- `pick_object`
- `place_object`
- `stop_arm`

Topic de xuat:

- command input: `/manipulation_cmd`
- status output: `/manipulation_status`
- trajectory output: `/arm_controller/command`
- joint feedback: `/joint_states`

Message transport:

- `std_msgs/String`
- payload JSON nhu cac subsystem khac

Execution transport:

- `trajectory_msgs/JointTrajectory` cho arm controller
- `sensor_msgs/JointState` cho feedback

## 4. Phase 0: Khao sat va chot interface phan cung

### Chuc nang muc tieu

**Status: inventory completed; physical acceptance remains pending.**

Phase nay chua dieu khien arm theo mission. Muc tieu la chot duoc giao dien phan cung that:

- arm co bao nhieu joint
- gripper la joint rieng hay servo rieng
- driver hien co la gi
- co `joint_states` that hay khong

### Cong viec

- Liet ke toan bo joint vat ly cua arm.
- Xac nhan ten joint chuan se dung trong URDF.
- Xac nhan servo IDs, huong quay, gioi han co khi, zero offset.
- Xac nhan giao dien driver:
  - topic
  - action
  - serial bridge
  - package Dynamixel neu co
- Xac nhan ROS Kinetic package co san cho:
  - `moveit`
  - `ros_control`
  - `joint_state_publisher` hoac feedback equivalent

Quyet dinh phan cung quan trong:

- neu dung servo PWM open-loop nhu MG996R, khong co feedback that cho `/joint_states`
- neu muon simulator, RViz, Web UI, va robot that dong bo cung mot execution model, nen uu tien servo thong minh co kha nang doc nguoc vi tri
- huong phu hop hon la servo/co bo dieu khien co giao tiep UART/RS485 va co status readback

### Deliverable

- bang inventory servo va joint
- bang mapping:
  - `joint_name -> servo_id`
  - `joint_name -> min/max limit`
  - `joint_name -> zero offset`
- ket luan co hay khong co du feedback de dung MoveIt that

### Xac thuc phase

- co file inventory arm duoc chot
- co topic hoac co che doc trang thai joint
- co the phan biet ro `arm joints` va `gripper actuator`

### Dieu kien sang phase 1

- khong sang phase 1 neu chua chot ten joint va joint limits

## 5. Phase 1: Dung mo hinh robot va TF cho arm

### Chuc nang muc tieu

**Status: implemented in the real adapter; repeatability and safety-envelope acceptance remain pending.**

Dung duoc mo hinh hinh hoc cua arm trong ROS.

### Chuc nang duoc mo khoa sau phase nay

- `stow_arm` va `ready_arm` moi chi o muc named pose logic, chua execute that

### Cong viec

- Them arm vao `URDF/Xacro`.
- Gan arm vao `base_link` qua `arm_base_link`.
- Dinh nghia:
  - link
  - joint
  - limit
  - inertial co ban
  - collision geometry
- Tao TF tree chuan:
  - `base_link -> arm_base_link -> ... -> gripper_link`
- Dinh nghia named poses muc tai lieu:
  - `stow`
  - `ready`
  - `pregrasp`

### Deliverable

- bo `URDF/Xacro` co arm
- RViz hien dung chain arm
- TF tree on dinh, khong bi frame conflict

### Xac thuc phase

- `robot_state_publisher` publish day du frame arm
- RViz hien dung joint limits
- named pose duoc tai lieu hoa ro

### Dieu kien sang phase 2

- khong sang neu collision geometry hoac TF con sai co ban

## 6. Phase 2: Dieu khien joint co ban

### Chuc nang muc tieu

**Status: implemented for vendor `stow` and `ready` poses; 10/10 physical repeatability is not yet recorded in this repository.**

Mo khoa chuc nang:

- `move_arm_joint`
- `open_gripper`
- `close_gripper`

o muc do thuc thi cap thap.

### Cong viec

- Cau hinh `joint_state_controller`.
- Cau hinh `arm_controller` va `gripper_controller`.
- Neu can, viet lop bridge tu ROS controller xuong servo driver.
- Test publish joint command rieng cho tung khop.
- Kiem tra gripper mo/dong doc lap.

Luu y interface:

- khong nen dung `Float32MultiArray` de publish truc tiep mang goc xuong hardware path chinh
- neu can debug nhanh, co the dung tam cho internal test
- nhung execution path chuan nen la `JointTrajectory`

### Deliverable

- arm nhan duoc joint command
- gripper mo/dong duoc tu ROS
- co log hoac state feedback cua joint execution

### Xac thuc phase

- tung joint quay dung chieu
- tung joint dung trong gioi han
- gripper mo/dong lap lai duoc nhieu lan
- co `joint_states` cap nhat sau moi lenh

### Tieu chi chap nhan

- 20/20 lan test `open_gripper` va `close_gripper` khong loi
- 10/10 lan test moi joint khong vuot limit

### Dieu kien sang phase 3

- khong sang neu control loop con giat, sai chieu, hoac mat feedback

## 7. Phase 3: Named pose execution

### Chuc nang muc tieu

Mo khoa chuc nang:

- `stow_arm`
- `ready_arm`

o muc execute that bang trajectory.

### Cong viec

- Dinh nghia `stow`, `ready`, `pregrasp` thanh joint target cu the.
- Tao node `manipulation_adapter.py`.
- Subscribe `/manipulation_cmd`.
- Implement intent:
  - `stow_arm`
  - `ready_arm`
- Publish `/manipulation_status`.

### Deliverable

- co node `manipulation_adapter.py`
- goi command JSON duoc
- arm di duoc giua `stow` va `ready`

### Vi du command

```json
{
  "command_id": "cmd-arm-stow-001",
  "intent": "stow_arm",
  "parameters": {},
  "priority": "normal",
  "source": "web-ui",
  "timestamp": "2026-07-25T10:00:00Z"
}
```

### Xac thuc phase

- `stow_arm` thanh cong 10/10 lan
- `ready_arm` thanh cong 10/10 lan
- status tra ve dung cac state:
  - `running`
  - `succeeded`
  - `failed`

### Dieu kien sang phase 4

- khong sang neu named pose chua lap lai on dinh hoac co nguy co va cham than xe

## 8. Phase 4: Pose planning voi MoveIt

### Chuc nang muc tieu

Mo khoa chuc nang:

- `move_arm_pose`

### Cong viec

- Tao `moveit_config` cho arm.
- Dinh nghia planning group:
  - `arm`
  - `gripper`
- Cau hinh self-collision matrix.
- Tich hop `move_group` voi `manipulation_adapter.py`.
- Implement `move_arm_pose` theo `frame_id + position + orientation_mode`.
- Chuyen output execution thanh `JointTrajectory` hoac `FollowJointTrajectory`.

### Deliverable

- MoveIt planning chay duoc trong RViz
- arm thuc thi pose target that
- co fallback khi planning fail

### Vi du command

```json
{
  "command_id": "cmd-arm-pose-001",
  "intent": "move_arm_pose",
  "parameters": {
    "frame_id": "base_link",
    "position": {
      "x": 0.45,
      "y": -0.10,
      "z": 0.78
    },
    "orientation_mode": "top_grasp"
  },
  "priority": "normal",
  "source": "web-ui",
  "timestamp": "2026-07-25T10:10:00Z"
}
```

### Xac thuc phase

- MoveIt tim duoc quy dao cho tap pose test co kiem soat
- execution khong tu va cham
- status tra ve ro ly do khi planning fail

### Tieu chi chap nhan

- it nhat 8/10 pose test trong workspace hop le plan va execute thanh cong
- 0 truong hop joint vuot limit

### Dieu kien sang phase 5

- khong sang neu `move_arm_pose` con phu thuoc thao tac tay de "day ve dung cho"

## 9. Phase 5: Grasp primitive

### Chuc nang muc tieu

Mo khoa chuc nang:

- `pick_object` o muc primitive
- `place_object` o muc primitive

Trong phase nay, target pose duoc cap thu cong hoac tu fixture test, chua can perception that.

### Cong viec

- Dinh nghia chuoi primitive:
  - `move_to_pregrasp`
  - `open_gripper`
  - `approach`
  - `close_gripper`
  - `lift`
  - `retreat`
- Dinh nghia `place_object` primitive:
  - `approach_place`
  - `open_gripper`
  - `retreat`
- Implement trong `manipulation_adapter.py` hoac mot helper rieng.

Luu y ve trajectory:

- khong duoc nap truc tiep mang goc cuoi cung vao servo ma khong noi suy
- can co `time_from_start` hoac trajectory profile tu controller
- neu robot that dung Dynamixel hoac controller tuong duong, de ROS controller lo noi suy spline la huong tot hon tu viet `servo.write()` loop

### Deliverable

- pick primitive chay duoc voi target pose test co dinh
- place primitive chay duoc voi vi tri dat co dinh

### Xac thuc phase

- grasp duoc vat mau o vi tri co dinh
- dat duoc vat xuong vi tri co dinh
- chuoi primitive co the bi `cancel` giua chung

### Tieu chi chap nhan

- 8/10 lan pick vat mau thanh cong trong fixture test
- 8/10 lan place khong lam roi vat

### Dieu kien sang phase 6

- khong sang neu pick primitive chua lap lai duoc trong dieu kien co kiem soat

## 10. Phase 6: Tich hop voi perception

### Chuc nang muc tieu

Mo khoa chuc nang:

- `pick_object` dung `target_pose` tu `object_localizer.py`

### Cong viec

- Chot contract `vision/target_pose` cho manipulation.
- Chuyen target pose sang frame ma arm planning dung, uu tien `base_link`.
- Them validation:
  - target co nam trong workspace khong
  - confidence du lon khong
  - target co cach ban qua gan mep hay khong
- Ghep `object_localizer.py` voi `manipulation_adapter.py`.

Luot he toa do can chot ro:

1. localization cho robot pose trong `map`
2. vision tim `object_pose_camera`
3. TF doi sang `object_pose_base_link`
4. neu can logging tren ban do, doi them sang `object_pose_map`
5. IK va trajectory luon thao tac tren `object_pose_base_link`

### Deliverable

- arm nhan duoc target pose tu vision
- tu dong grasp vat o mot tap kich ban co gioi han

### Xac thuc phase

- target pose hop le duoc nhan dung frame
- system tu choi target ngoai workspace
- pick flow chay het khong can nhap tay pose

### Tieu chi chap nhan

- 6/10 lan pick vat thanh cong voi pose tu perception baseline
- 0 truong hop execute voi target pose khong hop le

### Dieu kien sang phase 7

- khong sang neu sai so TF camera-arm chua duoc hieu chuan

## 11. Phase 7: Tich hop vao mission orchestrator

### Chuc nang muc tieu

Mo khoa chuc nang:

- `fetch_object = navigate + localize + pick`

### Cong viec

- Mo rong `mission_orchestrator.py` de goi `/manipulation_cmd`.
- Them theo doi `/manipulation_status`.
- Cap nhat state machine mission:
  - `navigating_to_search_zone`
  - `searching_object`
  - `grasping`
  - `returning_home`
  - `placing_object`
- Them rollback:
  - navigation fail
  - no object found
  - grasp fail
  - place fail

### Deliverable

- mission end-to-end co arm
- frontend nhin thay status tung phase

### Xac thuc phase

- mission chay duoc tu command cap cao
- neu grasp fail, system tra status fail ro rang
- `cancel_task` cat duoc mission dang chay

### Tieu chi chap nhan

- 5/10 lan mission end-to-end thanh cong trong moi truong test co kiem soat
- 10/10 lan `cancel_task` khong de arm tiep tuc lao vao vat

## 12. Phase 8: Safety hardening va operational acceptance

### Chuc nang muc tieu

Mo khoa chuc nang:

- `stop_arm`
- operational run co giam sat

### Cong viec

- Them `stop_arm` intent.
- Implement cat trajectory dang chay.
- Dat rule:
  - robot khong navigation khi arm khong o `stow`
  - khong pick neu localization chua on
  - khong place neu robot dang rung lac lon
- Them timeout cho moi primitive.
- Them audit log va telemetry cho manipulation.

### Deliverable

- bang safety rules
- node manipulation co stop/cancel thuc su
- he thong san sang test lap lai nhieu lan

### Xac thuc phase

- `stop_arm` dung duoc arm giua luong
- `cancel_task` cat ca mission va manipulation
- khong co case arm vuon ra khi mobile base dang di dai

### Tieu chi chap nhan

- 10/10 lan `stop_arm` phan ung dung
- 0 case vi pham rule `arm not stowed while navigating`

## 13. Bang tong hop phase theo chuc nang

| Chuc nang | Phase mo khoa | Phu thuoc |
| --- | --- | --- |
| `open_gripper` / `close_gripper` | Phase 2 | driver + joint feedback |
| `move_arm_joint` | Phase 2 | controller + joint states |
| `stow_arm` / `ready_arm` | Phase 3 | named poses + manipulation adapter |
| `move_arm_pose` | Phase 4 | MoveIt + planning group |
| `pick_object` | Phase 5, 6 | grasp primitive + perception |
| `place_object` | Phase 5 | place primitive |
| `fetch_object` co arm | Phase 7 | navigation + perception + manipulation |
| `stop_arm` | Phase 8 | trajectory cancel path |

## 14. Thu tu thuc thi de xuat

Thu tu lam viec thuc te:

1. Phase 0
2. Phase 1
3. Phase 2
4. Phase 3
5. Phase 4
6. Phase 5
7. Phase 6
8. Phase 7
9. Phase 8

Khong nen dao thu tu nay, vi neu chua co named pose va joint control on dinh ma da vao MoveIt hay grasping, viec debug se rat ton thoi gian va kho xac dinh loi nam o dau.

## 15. Khuyen nghi xac thuc moi phase

Moi phase nen co 4 loai artifact:

- video ngan quay tay arm chay that
- command JSON da gui
- status JSON da nhan
- ghi chu that bai / risk con ton

Chi nen chuyen phase khi ca 4 artifact nay deu co. Nhu vay, sau nay khi mission end-to-end loi, co the truy nguoc chinh xac phase nao da duoc xac thuc that, phase nao moi dung o muc "co ve chay".

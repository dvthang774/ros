# Phase Plan: Map Kitchen and Fetch the Red Cup

## 1. Muc tieu

Muc tieu cua plan nay la dua he thong hien tai tien dan den use case cu the:

`Quet map phong bep -> hieu lenh ngon ngu tu nhien -> den phong bep -> tim cai coc mau do tren ban -> gap vat`

Plan nay khong gia dinh rang repo da co san full perception/manipulation that. No duoc chia thanh phase de moi phase deu kiem chung duoc.

## 2. Hien trang can nho

Trong repo hien tai:

- mapping co the chay qua `gmapping`
- nguon `/scan` co the den tu RPLidar hoac tu depth camera doi sang LaserScan
- `navigator_adapter.py` da co
- `mission_orchestrator.py` da co
- `object_localizer.py` hien dang mock
- `manipulation_adapter.py` hien dang mock
- parser hien chua hieu:
  - `phong bep`
  - `coc mau do`

Vi vay, use case nay hien moi dat muc:

- navigation scaffold: co
- mission scaffold: co
- perception that: chua
- manipulation that: chua

## 3. Definition of Done cho use case nay

Use case duoc xem la dat khi:

1. Robot tao va luu duoc map phong bep.
2. Robot localization on dinh tren map do.
3. He thong hieu duoc `phong bep` thanh waypoint hoac pose.
4. He thong hieu duoc `coc mau do tren ban` thanh target object + color + location hint.
5. Robot di den duoc vung phong bep/ban.
6. Perception xac dinh duoc pose 3D cua coc do that.
7. Arm stack gap duoc vat thay vi mock success.

## 4. Phase 0: Baseline va xac nhan du lieu that

### Muc tieu

Xac minh base autonomy va sensor data da du de bat dau mapping.

### Cong viec

- xac minh `/odom`
- xac minh `/scan`
- xac minh TF:
  - `odom`
  - `base_link` hoac `base_footprint`
  - `camera_*`
- xac minh robot nhan duoc teleop
- xac minh depth camera nao dang duoc dung cho mapping

### Deliverable

- bang baseline cho phong bep test site

### Test

- `rostopic echo /odom`
- `rostopic echo /scan`
- `rosrun tf view_frames`

### Exit criteria

- odom, scan, TF deu co that va on dinh

## 5. Phase 1: Quet map phong bep

### Muc tieu

Tao duoc map phong bep co the dung lai.

### Cong viec

- chay launch mapping phu hop:
  - `robot/launch/mapping/lidar_mapping.launch`
  - hoac `robot/launch/mapping/camera_02_mapping.launch`
- teleop robot quanh phong bep
- quet:
  - cua ra vao
  - ban
  - tuong
  - vat can lon
- luu map thanh file

### Deliverable

- `kitchen_map.yaml`
- `kitchen_map.pgm`

### Test

- mo RViz va backend Web UI map
- xac minh map co du hinh dang phong bep

### Exit criteria

- map du dung de localize va gui goal

## 6. Phase 2: Localization tren map phong bep

### Muc tieu

Robot biet no dang o dau tren map phong bep.

### Cong viec

- nap `kitchen_map.yaml`
- chay `amcl`
- dat initial pose
- test di chuyen nho trong phong

### Deliverable

- localization stack cho phong bep

### Test

- pose hoi tu sau khi day robot
- map va laser/scan overlay khop trong RViz

### Exit criteria

- pose on dinh du de di den cac vung named pose

## 7. Phase 3: Dinh nghia `phong bep` trong he thong

### Muc tieu

He thong hieu `phong bep` la mot dich navigation hop le.

### Cong viec

- them waypoint moi vao `robot/config/navigation/waypoints.yaml`
  - vi du `kitchen_zone` hoac `phong_bep`
- chot alias parser:
  - `phong bep`
  - `bep`
  - `kitchen`
- neu can, chia nho:
  - `kitchen_entry`
  - `kitchen_table_zone`

### Deliverable

- waypoint hop le cho phong bep
- parser map duoc ten phong -> waypoint

### Test

- gui lenh:
  - `den phong bep`
  - `toi bep`
  - `go to kitchen`

### Exit criteria

- command parser sinh `go_to_waypoint` dung waypoint phong bep

## 8. Phase 4: Di den phong bep bang ngon ngu tu nhien

### Muc tieu

Lenh text/voice co the dua robot den phong bep.

### Cong viec

- noi parser -> backend -> `/navigation_cmd`
- test `navigator_adapter.py`
- xu ly timeout va cancel

### Deliverable

- end-to-end navigation den phong bep

### Test

- `Hay den phong bep`
- `Di toi bep`
- `Quay ve home`

### Exit criteria

- robot di den waypoint phong bep that thay vi mock

## 9. Phase 5: Mo rong parser cho `coc mau do tren ban`

### Muc tieu

He thong khong chi biet `coc`, ma con biet:

- `mau do`
- `tren ban`

### Cong viec

- them `target_color`
- them `target_location_hint`
- giu `search_waypoint`
- cap nhat parser rule-based truoc
- cap nhat contract docs neu can

### Deliverable

- parser sinh duoc payload giong:

```json
{
  "intent": "fetch_object",
  "parameters": {
    "target_object": "coc",
    "target_color": "do",
    "target_location_hint": "tren ban",
    "search_waypoint": "kitchen_table_zone",
    "dropoff_waypoint": "home"
  }
}
```

### Test

- `hay lay cai coc mau do tren ban`
- `lay ly do tren ban o bep`

### Exit criteria

- parser khong lam roi thong tin `mau do`

## 10. Phase 6: Perception that cho coc do

### Muc tieu

Thay `object_localizer` mock bang detector that.

### Cong viec

- doc RGB-D tu camera chon
- detect object class `coc`
- loc theo color `do`
- dung depth de sinh `object_pose_camera`
- transform sang `object_pose_base_link`

### Deliverable

- `object_localizer.py` khong con tra pose co dinh

### Test

- dat nhieu coc tren ban
- he thong chon dung coc do

### Exit criteria

- co pose 3D that cua target object

## 11. Phase 7: Tiep can ban dung cho grasping

### Muc tieu

Robot khong chi den phong bep, ma con dung o vi tri gap duoc.

### Cong viec

- chot `kitchen_table_zone`
- tune pose dung truoc ban
- neu can, them micro-approach
- review khoang cach gap

### Deliverable

- search waypoint dung cho arm reach

### Test

- robot den waypoint va tay co kha nang toi vung mat ban

### Exit criteria

- target pose nam trong workspace chap nhan duoc cua arm

## 12. Phase 8: Manipulation that

### Muc tieu

Thay `manipulation_adapter` mock bang execution that.

### Cong viec

- noi arm planner/controller that
- thuc thi:
  - `ready`
  - `pregrasp`
  - `grasp`
  - `lift`
- them cancel va stop arm

### Deliverable

- `pick_object` that thay vi `Mock pick completed`

### Test

- gap coc o vi tri co kiem soat

### Exit criteria

- coc duoc kep va nhac len duoc

## 13. Phase 9: End-to-end command

### Muc tieu

Chay duoc cau:

`Hay den phong bep va lay cai coc mau do tren ban`

### Cong viec

- ghep parser -> mission -> navigation -> perception -> manipulation
- chuan hoa status
- xu ly alternative flows:
  - khong thay coc do
  - ngoai tam voi
  - navigation fail

### Deliverable

- vertical slice end-to-end

### Test

- chay 5-10 lan trong cung mot phong bep
- ghi log:
  - parse result
  - navigation result
  - perception result
  - manipulation result

### Exit criteria

- use case chay lap lai duoc o muc demo

## 14. Phase 10: Hardening

### Muc tieu

Lam he thong it mong manh hon truoc demo that.

### Cong viec

- them retry policy
- them recovery behavior
- them UI status ro hon
- them audit logs cho command
- danh gia safe stop

### Deliverable

- runbook demo
- checklist pre-demo

### Exit criteria

- operator co the phuc hoi he thong nhanh neu mot subsystem loi

## 15. Thu tu uu tien de lam ngay

Neu muon dat ket qua nhanh nhat, thu tu hop ly la:

1. Phase 0
2. Phase 1
3. Phase 2
4. Phase 3
5. Phase 4
6. Phase 5
7. Phase 6
8. Phase 7
9. Phase 8
10. Phase 9

## 16. Ghi chu quan trong

Trong trang thai hien tai cua repo, phase quan trong nhat de phan biet "demo that" va "demo gia lap" la:

- Phase 6
- Phase 8

Vi:

- perception hien dang mock
- manipulation hien dang mock

Cho den khi 2 phase nay xong, cau lenh "hay den phong bep va lay cai coc mau do tren ban" van chi la:

- navigation that
- mission that
- nhung perception/grasping chua that

# Autonomous Vehicle Development Plan

## 1. Muc tieu

Tai lieu nay tach rieng roadmap phat trien xe tu hanh cho mobile base trong project `/Users/admin/Desktop/ROS`.

Muc tieu khong phai la lam full robot service ngay lap tuc, ma la xay dung tung phase co the xac thuc duoc:

`base control -> odometry -> TF -> scan -> SLAM -> localization -> move_base -> autonomous missions`

Tai lieu nay tap trung vao lop mobile autonomy, sau do moi ghep lai voi:

- command contract
- Web UI
- teleop
- gesture
- mission orchestration
- arm manipulation

## 2. Kien truc muc tieu

Khi mobile autonomy hoan chinh, flow co ban se la:

`/scan + /odom + /map -> amcl + move_base -> /cmd_vel -> base controller`

Cac node cot loi:

- `map_server`
- `amcl`
- `move_base`
- `costmap_2d`
- `dwa_local_planner` hoac local planner tuong duong
- `navigator_adapter.py`
- `task_dispatcher.py`

## 3. Nguyen tac thuc hien

- Moi phase phai co `deliverable`, `test`, va `exit criteria`.
- Khong ghep `gesture`, `voice`, hay `arm` vao critical path cua base autonomy.
- Teleop duoc dung de tao map va debug.
- TF va odometry sai thi dung phase, khong lam tiep len `move_base`.
- Map dung cho demo nho phai on dinh truoc khi mo rong sang mission cap cao.

## 4. Phase 0: Inventory va baseline

### Muc tieu

Xac minh chinh xac nhung gi robot dang co san.

### Cong viec

- Xac minh ROS distro, hostname, rosbridge, va startup path.
- Liet ke:
  - `/odom`
  - `/scan`
  - `/tf`
  - `/cmd_vel` hoac topic velocity that su
- Xac minh node mobile base driver dang chay.
- Xac minh encoder/odometry co thay doi khi day robot.
- Xac minh scan la:
  - LiDAR that
  - hay front depth-scan sinh tu camera

### Deliverable

- inventory hardware/software cho mobile autonomy
- bang mapping topic/node/TF hien tai

### Test

- `rostopic echo /odom`
- `rostopic echo /scan`
- `rosrun tf view_frames`

### Exit criteria

- da biet ro robot dang co odometry va scan that hay mock

## 5. Phase 1: Base drive va teleop on dinh

### Muc tieu

Robot nhan lenh van toc va di chuyen lap lai duoc.

### Cong viec

- chot topic velocity that su
- xac minh `task_dispatcher.py` va teleop websocket deu publish dung topic
- dat gioi han van toc an toan
- them hard stop path ro rang

### Deliverable

- keyboard teleop chay on dinh
- `stop_robot` dung duoc robot ngay

### Test

- tien/lui/trai/phai bang Web UI teleop
- stop lien tiep 10 lan

### Exit criteria

- robot di chuyen on dinh va khong co topic mismatch

## 6. Phase 2: Odometry va base frame

### Muc tieu

Co `odom -> base_link` dung de lam nen cho navigation.

### Cong viec

- xac minh encoder scale
- xac minh huong tien/lui/trai/phai trong odometry
- xac minh ten frame:
  - `odom`
  - `base_link`
- neu can, fix base driver hoac TF publisher

### Deliverable

- odometry hop ly tren RViz

### Test

- di thang 1 quang ngan, xem pose `odom` tang dung huong
- quay tai cho, xem yaw thay doi dung dau

### Exit criteria

- drift chap nhan duoc cho demo trong khong gian nho

## 7. Phase 3: TF tree chuan

### Muc tieu

Co cay TF toi thieu dung:

`map -> odom -> base_link -> laser`

### Cong viec

- xac minh `base_link -> laser`
- loai bo TF loops
- chot static transforms cho camera/scan mount
- dam bao timestamp TF hop le

### Deliverable

- TF tree sach, khong loop, khong frame bi dut

### Test

- `view_frames`
- RViz display TF

### Exit criteria

- khong con loi TF loop, extrapolation, hoac missing frame trong path mobile base

## 8. Phase 4: Scan pipeline va obstacle sensing

### Muc tieu

Co nguon `scan` dung duoc cho mapping va avoidance.

### Cong viec

- xac minh chat luong `/scan`
- neu scan sinh tu camera depth:
  - chot camera nao dung cho mapping
  - chot frame scan
  - chot mount height va tilt
- loai bo viec hai pipeline scan cung tranh chap

### Deliverable

- `/scan` on dinh, stamp/frame dung

### Test

- `rostopic hz /scan`
- RViz LaserScan overlay

### Exit criteria

- scan khong nhay frame bat thuong va dung duoc cho gmapping

## 9. Phase 5: SLAM tao map

### Muc tieu

Tao duoc map luu file va dung duoc trong RViz.

### Cong viec

- chay `gmapping` hoac stack SLAM hien co
- teleop robot quanh khu demo
- luu map bang `map_saver`
- review map:
  - tuong
  - hanh lang
  - vat can lon

### Deliverable

- `map.yaml`
- `map.pgm`
- runbook tao map

### Test

- mo RViz va xac minh `/map`
- luu map it nhat 2 lan cho cung mot khu

### Exit criteria

- map du on dinh de dung lai cho localization

## 10. Phase 6: Localization bang AMCL

### Muc tieu

Robot tu dinh vi duoc tren map da luu.

### Cong viec

- chay `map_server`
- chay `amcl`
- dat pose khoi tao
- tuning covariance, particle count neu can

### Deliverable

- robot pose on dinh tren map

### Test

- day robot trong khu demo
- xoay robot va quan sat cloud / pose

### Exit criteria

- pose hoi tu on dinh va khong nhay vo ly trong khu demo

## 11. Phase 7: Navigation stack co ban

### Muc tieu

`move_base` nhan goal va dua robot toi dich.

### Cong viec

- cau hinh:
  - `costmap_common_params.yaml`
  - `global_costmap_params.yaml`
  - `local_costmap_params.yaml`
  - `base_local_planner_params.yaml`
- dinh nghia footprint
- tuning inflation, obstacle range, clearing range
- tuning velocity/gia toc an toan

### Deliverable

- launch localization + move_base hoan chinh

### Test

- gui `2D Nav Goal` tu RViz
- robot di duoc toi 3 diem khac nhau

### Exit criteria

- robot den dich voi hanh vi chap nhan duoc trong khu demo

## 12. Phase 8: Named waypoints va adapter

### Muc tieu

Ghep autonomy voi command contract hien co.

### Cong viec

- chot `waypoints.yaml`
  - `home`
  - `table_zone`
  - `drop_zone`
- tiep tuc hoan thien `navigator_adapter.py`
- map:
  - `go_to_waypoint`
  - `go_to_pose`
  - `return_home`

### Deliverable

- command level navigation tu backend den `move_base`

### Test

- gui lenh waypoint tu Web UI/backend
- robot di den `home`, `table_zone`

### Exit criteria

- named waypoint flow hoat dong end-to-end

## 13. Phase 9: Recovery va runtime safety

### Muc tieu

He thong khong chi di duoc, ma con phai fail an toan.

### Cong viec

- them `cancel_task`
- them timeout goal
- xac dinh recovery behavior:
  - clear costmap
  - rotate recovery
  - abort sau N lan that bai
- uu tien `stop_robot`

### Deliverable

- runtime safety rules ro rang

### Test

- chan robot bang vat can
- gui cancel giua luc dang di
- gui stop trong luc local planner dang chay

### Exit criteria

- robot khong bi treo goal vo thoi han

## 14. Phase 10: Web UI observability

### Muc tieu

Operator nhin thay trang thai autonomy ma khong can SSH lien tuc.

### Cong viec

- hien `/map` tren Web UI
- hien camera feed
- hien `navigation_status`
- hien `control_mode`

### Deliverable

- operator console du de giam sat autonomy

### Test

- mo Web UI khi localization va navigation dang chay
- doi camera neu can

### Exit criteria

- operator co the theo doi autonomy tu browser

## 15. Phase 11: Mission-level autonomy

### Muc tieu

Dung mobile autonomy nhu nen tang cho mission cap cao.

### Cong viec

- ghep `mission_orchestrator.py` voi:
  - `navigator_adapter.py`
  - `object_localizer.py`
- chot flow:
  - `navigate_to_search_zone`
  - `search_object`
  - `approach_object`

### Deliverable

- mission `fetch_object` dung mobile base that thay vi mock

### Test

- lenh `fetch_object` di duoc den search zone
- mission tra status ro rang

### Exit criteria

- autonomy mobile base da san sang de ghep vision/manipulation

## 16. Phase 12: Migration decision

### Muc tieu

Quyet dinh giu ROS Kinetic hay mo branch nang cap.

### Cong viec

- danh gia rui ro bao tri
- liet ke package dang phu thuoc ROS 1 Kinetic
- tach code co the tai su dung khi len ROS 2

### Deliverable

- memo quyet dinh:
  - giu Kinetic cho demo
  - hay mo roadmap ROS 2

### Exit criteria

- co quyet dinh ky thuat ro sau khi base autonomy on dinh

## 17. Thu tu uu tien de lam ngay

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

Khong nen mo `mission autonomy`, `fetch_object`, hay `arm integration` truoc khi Phase 7-9 da on dinh.

## 18. Definition of Done cho mobile autonomy

He thong mobile autonomy duoc xem la dat baseline khi:

- robot teleop on dinh
- `odom` va TF dung
- co map luu duoc
- `amcl` localization on dinh
- `move_base` di den goal that
- `return_home` chay end-to-end
- `stop_robot` va `cancel_task` fail-safe
- Web UI xem duoc map, camera, va status

# Use Case: Fetch Object via Gesture

## 1. Thong tin chung

- `Use Case ID`: `UC-01`
- `Ten use case`: `Fetch Object via Gesture`
- `Tac nhan chinh`: `Operator` qua Web UI
- `Muc tieu`: Robot nhan lenh bang cu chi, di den khu vuc muc tieu, dinh vi vat the, va thuc hien thao tac gap mot cach an toan

## 2. Pham vi he thong

Use case nay dai dien cho kien truc tong hop cua repo, vi no buoc cac thanh phan sau cung hoat dong:

- Web UI gesture layer
- FastAPI policy gate
- command contract
- navigation adapter
- `move_base`
- mission orchestrator
- object localizer
- manipulation adapter / arm controller

## 3. Tien dieu kien

- ROS runtime da khoi dong
- `rosbridge_server` dang san sang
- backend FastAPI dang ket noi duoc voi ROS
- Web UI dang mo tren browser
- module MediaPipe da duoc cap webcam permission
- robot da biet waypoint `table_zone`
- stack navigation co the nhan va xu ly goal
- stack manipulation co the nhan command gap

## 4. Gia dinh kien truc

Use case nay dua tren cach nhin he thong sau:

- `move_base` van la bo nao navigation cho mobile base
- gesture chi la mot input modality vao `command contract`
- backend la `policy gate`
- mobile base can representation 2D de di chuyen
- arm/manipulation can them nhan thuc 3D de tranh va cham

Neu sau nay perception duoc nang cap bang `rtabmap_ros` hoac stack 3D khac, use case nay van giu nguyen, chi thay doi implementation phia perception.

## 5. Main Success Scenario

### Giai doan 1: Gesture navigation intent

1. Operator dua tay vao `ROI box` tren giao dien gesture.
2. Operator giu cu chi `victory` on dinh qua cua debounce.
3. Frontend xac nhan gesture va tao payload:

```json
{
  "gesture": "victory",
  "intent": "go_to_waypoint",
  "parameters": {
    "waypoint": "table_zone"
  }
}
```

4. Backend validate payload va chuyen thanh command hop le.
5. `navigator_adapter.py` doi `table_zone` thanh `MoveBaseGoal` va gui den `move_base`.

### Giai doan 2: Robot tiep can ban

6. `move_base` lap duong di va local planning de dua mobile base toi khu vuc ban.
7. Navigation runtime publish van toc xuong base controller.
8. Khi den dich, `navigator_adapter.py` bao `succeeded`.
9. Backend va Web UI cap nhat trang thai: robot da den vung search.

### Giai doan 3: Gesture manipulation intent

10. Operator giu cu chi `open_palm` on dinh trong ROI box.
11. Frontend gui payload `fetch_object` da duoc contract hoa.
12. `mission_orchestrator.py` chuyen trang thai sang `searching_object`.

### Giai doan 4: Object localization

13. `object_localizer.py` su dung RGB-D feed de tim vat muc tieu.
14. He thong sinh `object_pose_camera`.
15. TF va adapter perception chuyen thanh `object_pose_base_link`.
16. Neu can bookkeeping cap map, he thong co the sinh them `object_pose_map`.

### Giai doan 5: Manipulation planning

17. `manipulation_adapter.py` nhan target pose.
18. He thong chon grasp strategy phu hop:
  - `top_grasp`
  - `front_grasp`
  - hoac `pregrasp offset`
19. Arm planner sinh command trajectory.
20. Arm controller thuc hien:
  - `ready`
  - `pregrasp`
  - `grasp`
  - `lift`

### Giai doan 6: Hoan tat

21. Mission cap nhat `completed` neu vat duoc gap thanh cong.
22. Backend day status len Web UI.
23. Operator nhin thay `Task Completed`.

## 6. Alternative / Exception Flows

### E-1: Emergency stop

- Tai bat ky buoc nao, neu operator giu cu chi `fist`
- Frontend gui `stop_robot`
- Backend uu tien cao nhat
- mobile base dua van toc ve `0`
- arm execution bi dung hoac huy theo safety rule

### E-2: Gesture ngoai ROI

- Neu tay duoc nhan dang nhung nam ngoai ROI box
- frontend khong cong `stable_frames`
- khong dispatch command
- neu dang gesture teleop thi dua velocity ve `0`

### E-3: Teleop conflict

- Neu keyboard teleop dang active
- backend tu choi gesture command voi `409`
- Web UI giu trang thai mode lock

### E-4: Waypoint khong hop le

- Neu `table_zone` khong ton tai trong `waypoints.yaml`
- `navigator_adapter.py` khong gui goal
- backend tra status loi co cau truc

### E-5: Localization khong on dinh

- Neu `amcl` hoac localization runtime khong hoi tu
- mission khong duoc phep chuyen sang navigation execute that
- status tra ve `failed`

### E-6: Vat ngoai tam voi

- Neu target pose hop le ve perception nhung arm planner khong co nghiem
- mission tra `failed` hoac `reposition_required`
- he thong co the de xuat tien them mot khoang ngan roi thu lai

### E-7: Collision risk

- Neu planning scene danh gia quang duong arm khong an toan
- arm khong execute trajectory
- mission tra `failed`

## 7. Hau dieu kien

Neu thanh cong:

- robot dang giu vat hoac da hoan tat buoc gap theo mission hien tai
- status cuoi cung la `completed`

Neu that bai:

- robot dung an toan
- command/runtime status co thong diep loi ro
- operator co the gui lenh moi

## 8. Tieu chi chap nhan

Use case nay duoc xem la dat muc tich hop he thong khi:

- gesture command den duoc backend mot cach lap lai
- `victory` co the kich hoat navigation end-to-end
- `open_palm` co the kich hoat `fetch_object`
- `fist` dung duoc he thong trong luc navigation hoac manipulation
- teleop conflict duoc chan bang arbitration
- UI hien duoc camera, map, va status du de operator giam sat

## 9. Ghi chu kien truc

Use case nay la benchmark tich hop, khong co nghia la moi thanh phan ben duoi da production-ready. Trong trang thai hien tai cua repo:

- gesture va backend arbitration da co baseline
- navigation da co adapter va simulator scaffolding
- mission/manipulation van can duoc xac thuc end-to-end voi perception that

Vi vay, `UC-01` nen duoc dung nhu muc tieu tich hop theo tung phase, khong nen xem la tinh nang da hoan tat.

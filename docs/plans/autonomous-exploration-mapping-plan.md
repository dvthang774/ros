# Autonomous Exploration Mapping Plan

## 1. Muc tieu

Bo sung cho repo hien tai mot kha nang:

`robot tu hanh quet map -> tranh vat can -> phu du khu vuc -> quay ve vi tri ban dau -> luu map`

Capability nay khong phai la mot lenh navigation don le, ma la mot mission cap cao nam tren:

- `SLAM`
- `move_base`
- `frontier exploration`
- `mission orchestration`

Trong repo hien tai, gia dinh sensor dung cho mapping/navigation nen duoc co dinh theo camera depth phia truoc.
Launch hien co cho thay `/scan` duoc tao tu camera depth qua `depthimage_to_laserscan`, xem:

- [robot/launch/mapping/depth_scan.launch](/Users/admin/Desktop/ROS/robot/launch/mapping/depth_scan.launch:1)
- [robot/launch/mapping/camera_02_mapping.launch](/Users/admin/Desktop/ROS/robot/launch/mapping/camera_02_mapping.launch:1)

Tai lieu nay chuyen hoa huong kien truc do thanh ke hoach trien khai theo tung phase, de co the thuc hien tren repo `/Users/admin/Desktop/ROS`.

## 2. Hien trang repo

Da co san:

- backend parse lenh va route topic
- `navigator_adapter.py`
- `task_dispatcher.py`
- `mission_orchestrator.py`
- `command contract`
- map API, save map API, initial pose, return-home API
- launch va tai lieu cho:
  - mapping
  - localization
  - navigation
  - simulator

Chua co day du:

- mission intent `explore_area`
- state machine cho autonomous exploration
- `frontier_explorer.py`
- frontier blacklist / retry policy
- completion criteria cho map exploration
- orchestration giua `SLAM -> exploration -> return home -> save map`
- blind-zone va ground-filter hardening cho nguon `/scan` tu camera depth

Tooling da co trong repo:

- [check_depth_pipeline_preflight.sh](/Users/admin/Desktop/ROS/robot/scripts/check_depth_pipeline_preflight.sh:1)
- [check_autonomy_baseline.sh](/Users/admin/Desktop/ROS/robot/scripts/check_autonomy_baseline.sh:1)

## 3. Nguyen tac kien truc

### 3.1. Phan tach trach nhiem

- `LLM/backend` chi bien ngon ngu tu nhien thanh mission co cau truc.
- `mission_orchestrator.py` quan ly vong doi mission.
- `frontier_explorer.py` dong vai tro `exploration planner`, quyet dinh observation goal tiep theo.
- `navigator_adapter.py` chi lo gui goal navigation.
- `move_base` lo planning cuc bo va obstacle avoidance.
- `SLAM` lo cap nhat `/map`.

### 3.2. Khong publish `Twist` truc tiep cho exploration

Mission `explore_area` khong duoc publish `Twist` truc tiep tu `mission_orchestrator.py`.

Luot dieu khien dung la:

`mission -> navigation goal -> move_base -> local planner -> cmd_vel`

### 3.3. Return-home phai dua tren pose trong frame `map`

Ngay khi mission bat dau, robot phai luu `start_pose` trong frame `map`.

Khi hoan tat:

- goi `go_to_pose(start_pose)` hoac
- `return_home` neu home pose da duoc chot tu truoc

Khong dua vao viec "di nguoc lai duong cu".

### 3.4. Completion phai la tieu chi he thong

Khong chi dung dieu kien:

- `khong con frontier`

Nen ket hop:

- frontier count
- frontier area threshold
- map change threshold
- unreachable frontier threshold

### 3.5. `/scan` hien tai la synthetic scan tu camera depth

Voi repo nay, pipeline perception dung hon nen duoc mo ta la:

`Depth Camera -> depth image + camera_info -> depthimage_to_laserscan -> /scan`

Dieu nay co nghia:

- trong `mapping mode`, `gmapping + move_base` van co the dung lai neu `/scan` hop le
- trong `saved-map localization mode`, `map_server + amcl + move_base` van co the dung lai neu `/scan` hop le
- logic frontier exploration khong can doi
- nhung phai them phase audit rieng cho:
  - `camera_info`
  - `output_frame_id`
  - `scan_height`
  - `range_min/range_max`
  - blind zone phia hong va phia sau
  - floor/ground false obstacle

### 3.6. Tranh vat can van do navigation stack dam nhiem

Ke ca khi `/scan` duoc tao tu camera depth, obstacle avoidance van nen nam trong:

`/scan -> obstacle layer -> local costmap -> local planner -> cmd_vel`

Khong dua logic tranh vat can vao LLM hoac mission layer.

### 3.7. Safety constraints cho depth-camera-only navigation

Do truong nhin cua camera depth thuong chi phia truoc, mission `explore_area` nen mac dinh:

- di chuyen cham hon teleop thuong
- tang inflation radius neu local planner bi sat vat can
- han che reverse dai
- uu tien quay dau roi moi tien
- fail-safe neu mat `/scan` hoac TF camera

### 3.8. Active perception la yeu cau bat buoc

Voi depth camera phia truoc, robot khong quan sat duoc toan moi truong tai mot pose.

Vi vay, vong exploration dung hon la:

`find frontier -> chon observation goal -> navigate -> orient -> observe -> verify map gain`

Thay vi:

`find frontier -> navigate -> next frontier`

Mission `explore_area` vi the phai chu dong:

- quay robot ve phia unknown
- thuc hien observation sweep ngan
- chi danh gia frontier sau khi da co du lieu map moi

### 3.9. Exploration goal phai la pose quan sat

Goal cho exploration khong nen chi la `x, y`.

Muc tieu dung hon la mot `observation pose`:

- `x`
- `y`
- `yaw`

Trong do `yaw` duoc chon de camera depth huong ve phia unknown area.

Dieu kien toi thieu:

- `Goal` phai nam trong free space
- `Goal` phai reachable
- `Goal` phai co huong quan sat hop ly

Cong thuc MVP de tinh `yaw`:

`yaw = atan2(y_unknown - y_goal, x_unknown - x_goal)`

trong do `x_unknown, y_unknown` khong phai la tam cua toan bo unknown map.

Can gioi han tap unknown lien quan den frontier cluster:

`U_f = {u in Unknown | d(u, FrontierCluster) < r_unknown_local}`

Sau do tinh tam local unknown:

`C_u = (mean(x_u), mean(y_u)) voi moi u thuoc U_f`

va dung `C_u` de tinh yaw cho observation goal.

### 3.10. One active goal at a time

`/map` co the update lien tuc trong luc robot dang di chuyen.

Exploration planner khong nen huy va gui lai goal moi sau moi lan `/map` thay doi.

Chinh sach MVP:

- chi co 1 exploration goal active tai moi thoi diem
- chi doi goal khi:
  - goal hien tai `succeeded`
  - goal hien tai `failed`
  - goal hien tai tro nen invalid
  - mission bi cancel

### 3.11. Mapping mode va localization mode phai tach ro

Trong mission `explore_area`, mode dung la:

- `gmapping` de map
- `move_base` de navigation trong khi map dang duoc mo rong

Sau khi da co map luu san:

- `map_server`
- `amcl`
- `move_base`

Tai lieu nay khong gia dinh `gmapping` va `amcl` cung dong vai tro localization trong cung mot mission mapping.

## 4. Kien truc muc tieu

```text
User command
-> backend parser
-> /mission_cmd
-> mission_orchestrator.py
-> frontier_explorer.py
-> /navigation_cmd
-> navigator_adapter.py
-> move_base
-> local planner / costmap
-> robot base

Depth camera
-> depth image + camera_info
-> depthimage_to_laserscan
-> /scan

/scan + /odom + /tf
-> SLAM
-> /map
-> frontier detection
-> frontier_explorer.py
```

## 4.1. Kien truc exploration planner de xuat

```mermaid
flowchart TD
    MAP["/map"]
    FD["Detect Frontier Cells"]
    FC["Cluster Frontiers"]
    FILTER["Filter Small / Invalid Clusters"]
    OG["Generate Observation Pose x,y,yaw"]
    VALID["Traversability Check"]
    PLAN["Reachability Check"]
    SCORE["Frontier Utility Score"]
    GOAL["Best Active Goal"]

    MAP --> FD
    FD --> FC
    FC --> FILTER
    FILTER --> OG
    OG --> VALID
    VALID --> PLAN
    PLAN --> SCORE
    SCORE --> GOAL
```

## 4.2. Runtime metric toi thieu

Mission status va log runtime nen co it nhat:

- `frontier_count`
- `reachable_frontier_count`
- `current_goal.x`
- `current_goal.y`
- `current_goal.yaw`
- `current_goal_retry`
- `last_map_gain_cells`
- `known_cells`
- `global_map_growth_cells`
- `blacklisted_regions`
- `navigation_success_rate`
- `mission_elapsed_sec`
- `current_state_duration_sec`
- `home_return_position_error_m`
- `home_return_yaw_error_rad`

## 5. Command contract de xuat

Them mission intent:

- `explore_area`
- `cancel_exploration` hoac dung lai bang `cancel_task`

### 5.1. Vi du payload

```json
{
  "command_id": "mission-001",
  "intent": "explore_area",
  "parameters": {
    "return_to_start": true,
    "save_map": true,
    "map_name": "lab-a",
    "completion": {
      "min_frontier_area": 8,
      "stale_map_sec": 15,
      "max_unreachable_frontiers": 10
    }
  },
  "priority": "normal",
  "source": "web-ui",
  "timestamp": "2026-08-24T00:00:00Z"
}
```

### 5.2. Topic routing

- `explore_area` -> `/mission_cmd`
- mission status -> `/mission_status`
- frontier explorer noi bo co the:
  - publish `/navigation_cmd`
  - nghe `/navigation_status`
  - nghe `/map`

## 6. State machine de xuat

```mermaid
stateDiagram-v2
    [*] --> IDLE
    IDLE --> PRECHECK: explore_area
    PRECHECK --> SAVE_START_POSE: sensors ready
    PRECHECK --> FAILED: sensors invalid
    PRECHECK --> CANCELLED: cancel_task
    SAVE_START_POSE --> INITIAL_OBSERVATION
    INITIAL_OBSERVATION --> WAIT_FOR_MAP
    WAIT_FOR_MAP --> FIND_FRONTIERS
    FIND_FRONTIERS --> BUILD_CANDIDATES: frontiers found
    BUILD_CANDIDATES --> SCORE_CANDIDATES
    SCORE_CANDIDATES --> SELECT_GOAL
    SELECT_GOAL --> NAVIGATING: valid candidate
    SELECT_GOAL --> CHECK_COMPLETION: no candidate
    NAVIGATING --> ORIENT_TO_FRONTIER: goal reached
    NAVIGATING --> RECOVERY: navigation failed
    ORIENT_TO_FRONTIER --> OBSERVE
    OBSERVE --> WAIT_MAP_UPDATE
    WAIT_MAP_UPDATE --> VERIFY_MAP_GAIN
    VERIFY_MAP_GAIN --> FIND_FRONTIERS: map expanded
    VERIFY_MAP_GAIN --> REOBSERVE: low gain, retry available
    VERIFY_MAP_GAIN --> BLACKLIST: retry exhausted
    REOBSERVE --> WAIT_MAP_UPDATE
    RECOVERY --> NAVIGATING: retry
    RECOVERY --> BLACKLIST: retry exhausted
    BLACKLIST --> FIND_FRONTIERS
    CHECK_COMPLETION --> FIND_FRONTIERS: not complete
    CHECK_COMPLETION --> RETURNING_HOME: complete
    RETURNING_HOME --> SAVING_MAP: home reached
    SAVING_MAP --> COMPLETED
    COMPLETED --> IDLE
    CANCELLED --> IDLE
    RETURNING_HOME --> RECOVERY_HOME: failure
    RECOVERY_HOME --> RETURNING_HOME: retry
    RECOVERY_HOME --> FAILED: retry exhausted
    FAILED --> IDLE
```

### 6.1. Dinh nghia state quan trong

- `NAVIGATING`
  - dua robot den `observation position` o muc do tho
  - hoan thanh khi `position_error <= xy_tolerance`
- `ORIENT_TO_FRONTIER`
  - can chinh yaw lan cuoi de camera nhin thang vao unknown area
  - hoan thanh khi `yaw_error <= yaw_tolerance`
- `OBSERVE`
  - thuc hien observation sweep ngan
- `WAIT_MAP_UPDATE`
  - doi `/map` cap nhat sau observation truoc khi tinh gain
- `VERIFY_MAP_GAIN`
  - do `local frontier gain` cua frontier vua quan sat
- `REOBSERVE`
  - cho phep can chinh nhe hoac observe lai neu gain thap nhung chua het retry
- `CANCELLED`
  - mission bi operator huy hoac bi cancel an toan, khac voi `FAILED`

Trong do:

- `position_error = sqrt((x - x_goal)^2 + (y - y_goal)^2)`
- `yaw_error = wrap(yaw - yaw_goal)`

### 6.2. Observation sweep MVP

Observation sweep MVP:

- quay trai mot goc vua phai
- quay phai qua huong doi xung
- quay lai huong trung tam hoac huong candidate ke tiep

Khong can quet 360 do moi lan observe.

### 6.3. Map-update synchronization window

Sau khi `OBSERVE`, khong nen doc `/map` ngay lap tuc roi ket luan `gain = 0`.

Can luu toi thieu:

- `map_version_before`
- `map_seq_before`
- `known_cells_before`
- `observation_time`

Sau do chi tinh `LocalFrontierGain` khi:

- da nhan `new map`
- va `map_version > map_version_before`
- `map_timestamp > observation_time` chi nen dung nhu dieu kien ho tro, khong nen la dieu kien duy nhat

Neu khong co map moi trong cua so cho phep:

- vao `REOBSERVE` neu con retry
- hoac danh dau `NO_MAP_GAIN` / `MAP_UPDATE_TIMEOUT` de penalize hoac blacklist theo policy

## 7. Phase 0: Depth pipeline preflight

Status hien tai: `completed_tooling`

### Muc tieu

Chan som truong hop operator chay mission khi camera depth chua len hoac `/scan` chua duoc tao.

Phase nay la gate bat buoc truoc moi phase mapping/navigation/exploration.

### Cong viec

- xac minh camera depth da duoc start:
  - topic depth image co publisher
  - topic `camera_info` co publisher
- xac minh node `depthimage_to_laserscan` dang chay hoac launch depth-scan da duoc include
- xac minh `/scan` dang co message moi, khong phai topic rong
- xac minh TF tu camera ve `base_link` ton tai
- xac minh timestamp message khong stale
- do quality metric cho synthetic `/scan`:
  - `scan_rate_hz`
  - `valid_range_ratio`
  - `nan_ratio`
  - `inf_ratio`
  - `scan_age_ms`
- neu mot trong cac muc tren fail:
  - khong cho start mission `explore_area`
  - tra status preflight fail ro rang cho operator

### Checklist van hanh

1. Kiem tra depth image:
   - `rostopic hz <depth_image_topic>`
2. Kiem tra `camera_info`:
   - `rostopic echo -n 1 <camera_info_topic>`
3. Kiem tra node convert:
   - `rosnode list | grep depthimage_to_laserscan`
4. Kiem tra `/scan`:
   - `rostopic hz /scan`
   - `rostopic echo -n 1 /scan`
5. Kiem tra TF:
   - `rosrun tf tf_echo base_link <camera_depth_frame>`

### Tieu chi pass

- depth image dang co stream on dinh
- `camera_info` hop le
- `depthimage_to_laserscan` dang chay
- `/scan` co ranges hop le va update lien tuc
- TF camera -> `base_link` ton tai
- synthetic `/scan` khong qua sparse den muc vo hieu cho navigation

Luu y:

- `NaN`, malformed data, hoac stale timestamp la dau hieu loi that
- `inf` co the chi don gian la khong co vat can trong range, khong mac dinh xem la sensor failure
- `inf_ratio` nen duoc dung nhu metric chan doan, khong nen dat hard threshold som

### Tieu chi fail

- khong co topic depth image
- co topic nhung `no new messages`
- khong co `camera_info`
- `/scan` ton tai nhung ranges rong hoac stale
- khong transform duoc tu frame camera ve `base_link`

### Deliverable

- runbook preflight cho sensor depth
- co so de chan mission truoc khi vao autonomy stack
- co log quality metric cho `/scan`
- artifact chay duoc trong repo:
  - [robot/scripts/check_depth_pipeline_preflight.sh](/Users/admin/Desktop/ROS/robot/scripts/check_depth_pipeline_preflight.sh:1)
  - [robot/scripts/diagnostics/check_depth_pipeline_preflight.sh](/Users/admin/Desktop/ROS/robot/scripts/diagnostics/check_depth_pipeline_preflight.sh:1)

### Exit criteria

- co the tra loi ro rang: `depth-ready` hoac `depth-not-ready`
- runtime verification tren robot that van con pending

## 8. Phase 0.5: Baseline autonomy audit

Status hien tai: `completed_tooling`

### Muc tieu

Xac minh stack navigation/mapping hien tai co dat dieu kien toi thieu de lam autonomous exploration hay chua.

### Cong viec

- `/odom`
- `/tf`
- `/map`
- topic velocity that su
- xac minh transform:
  - `map -> odom -> base_link`
- xac minh `move_base` co san va nhan goal duoc
- xac minh `navigator_adapter.py` da gui goal pass cho:
  - `go_to_waypoint`
  - `go_to_pose`
- xac minh local/global costmap dang len dung
- xac minh navigation status round-trip
- xac minh map API va save map API da lay duoc map that
- liet ke frame chuan:
  - `map`
  - `odom`
  - `base_link`

### File du kien dong vao

- [docs/plans/autonomous-exploration-mapping-plan.md](/Users/admin/Desktop/ROS/docs/plans/autonomous-exploration-mapping-plan.md:1)
- [docs/plans/autonomous-vehicle-phase-plan.md](/Users/admin/Desktop/ROS/docs/plans/autonomous-vehicle-phase-plan.md:1)

### Deliverable

- bang inventory autonomy baseline
- ket luan ro:
  - phan nao da san sang
  - phan nao con mock
  - phan nao can fix truoc exploration
- artifact chay duoc trong repo:
  - [robot/scripts/check_autonomy_baseline.sh](/Users/admin/Desktop/ROS/robot/scripts/check_autonomy_baseline.sh:1)
  - [robot/scripts/diagnostics/check_autonomy_baseline.sh](/Users/admin/Desktop/ROS/robot/scripts/diagnostics/check_autonomy_baseline.sh:1)

### Test

- `rostopic echo /odom`
- `rostopic echo /scan`
- `rostopic echo /map`
- gui `go_to_pose` tu Web UI hoac API
- theo doi `/navigation_status`

### Exit criteria

- `move_base`, `map`, `odom`, `scan`, `tf`, `navigation status` deu thong suot
- runtime verification tren robot that van con pending

## 9. Phase 1: Mission contract va backend integration

Status hien tai: `planned`

### Muc tieu

Day `explore_area` thanh capability chinh thuc cua stack command.

### Cong viec

- mo rong `command_contract.yaml`
  - them intent `explore_area`
- cap nhat backend schemas
- cap nhat parser:
  - rule-based cho cum lenh:
    - `quet map`
    - `kham pha khu vuc`
    - `ve ban do khu nay`
- route intent vao `/mission_cmd`
- cap nhat UI/API de goi mission nay
- mo rong mission status message cho:
  - `initializing`
  - `exploring`
  - `returning_home`
  - `saving_map`
  - `completed`

### File du kien dong vao

- `robot/config/contracts/command_contract.yaml`
- `backend/app/schemas.py`
- `backend/app/services/llm_parser.py`
- `backend/app/services/command_service.py`
- `backend/app/routes/commands.py`

### Deliverable

- backend co the nhan lenh `explore_area`
- mission command envelope hop le di vao `/mission_cmd`

### Test

- `POST /api/commands` voi text `quet map khu vuc nay`
- xac minh `/mission_cmd` nhan duoc payload dung

### Exit criteria

- `explore_area` di het luong parse -> publish -> status queued

## 10. Phase 2: Mission orchestration skeleton

Status hien tai: `planned`

### Muc tieu

Mo rong `mission_orchestrator.py` thanh state machine cho exploration.

### Cong viec

- them handler cho `explore_area`
- luu `start_pose` trong frame `map`
- them mission states:
  - `precheck`
  - `initial_observation`
  - `waiting_for_map`
  - `exploring`
  - `observing`
  - `wait_map_update`
  - `returning_home`
  - `saving_map`
- them timeout tong cho mission
- them cancel path bang:
  - `cancel_task`
  - `stop_robot`
- them state `recovery` va `recovery_home`
- them terminal state `cancelled`
- them retry budget cho `reobserve`
- dinh nghia `initial observation sweep` MVP:
  - quay trai mot goc vua phai
  - quay phai qua huong doi xung
  - quay lai huong trung tam hoac huong candidate dau tien
- them publish mission status chi tiet

### File du kien dong vao

- `robot/scripts/mission/mission_orchestrator.py`

### Deliverable

- `mission_orchestrator.py` chay duoc state machine exploration o muc skeleton
- co `initial observation sweep`
- chua can frontier scoring that

### Test

- fake mission payload qua `/mission_cmd`
- xac minh state transitions va mission status log

### Exit criteria

- mission co the start, cancel, va ket thuc co trinh tu ro rang

## 11. Phase 3: Frontier explorer MVP

Status hien tai: `planned`

### Muc tieu

Co module tim frontier va chon goal exploration tiep theo.

### Cong viec

- tao `robot/scripts/mission/frontier_explorer.py`
- subscribe:
  - `/map`
  - `/navigation_status`
- publish:
  - `/navigation_cmd`
  - optional `/mission_status` detail
- implement MVP frontier detector:
  - occupancy grid `-1/0/100`
  - tim bien giua free va unknown
- group frontier cells thanh cluster
- filter cluster nho hoac khong hop le
- sinh `observation pose` cho tung cluster:
  - `x`
  - `y`
  - `yaw`
- project goal vao free space thay vi dung truc tiep frontier centroid
- blacklist theo vung khong gian, khong theo exact point:
  - `x`
  - `y`
  - `radius`
  - `fail_count`
  - `reason`
  - `expires_at`
- check traversability/reachability truoc khi dua vao tap candidate
- chon candidate theo utility MVP:
  - frontier size
  - path cost
  - retry count
- cho phep nang cap sau nay len utility day du:
  - information gain
  - rotation cost
  - obstacle proximity risk
- blacklist frontier fail tam thoi
- chinh sach `one active goal at a time`
- enum hoa `blacklist reason` ngay tu MVP:
  - `NO_PATH`
  - `NAV_TIMEOUT`
  - `NO_MAP_GAIN`
  - `INVALID_GOAL`

### File du kien dong vao

- `robot/scripts/mission/frontier_explorer.py`
- `robot/launch/mission/mission_stack.launch`

### Deliverable

- exploration planner tao candidate observation goal `x,y,yaw`
- chi giu 1 goal active tai moi thoi diem
- khong goal thrashing trong luc `NAVIGATING`
- co co che `verify_map_gain` sau khi observe
- co `wait_map_update` truoc khi ket luan gain

### Test

- cap map mock hoac simulator map
- xac minh frontier detector sinh duoc candidate frontier
- xac minh publish `go_to_pose` hop le vao `/navigation_cmd`
- xac minh yaw huong ve phia unknown
- xac minh goal nam trong free space, khong nam tren frontier/unknown
- xac minh frontier nam trong blacklist region khong bi lap vo han voi sai so vi tri nho

### Exit criteria

- co it nhat 1 chu ky:
  - tim frontier
  - sinh observation pose
  - gui goal
  - nhan `navigation_status`
  - orient/observe
  - doi map update
  - do duoc `map gain`

## 12. Phase 4: move_base integration va obstacle avoidance

Status hien tai: `planned`

### Muc tieu

Noi exploration vao stack navigation that de robot tu di va tu tranh vat can.

### Cong viec

- xac minh `move_base` path:
  - global planner
  - local planner
  - global costmap
  - local costmap
- xac minh pipeline obstacle tu depth scan:
  - depth image thay doi
  - `/scan` thay doi theo
  - obstacle layer nhan observation source dung
  - local costmap danh dau obstacle dung
  - local planner doi trajectory dung
  - obstacle clear lai dung khi vat can bien mat
- xac minh inflation layer va footprint
- tuning `depthimage_to_laserscan`:
  - `scan_height`
  - `range_min`
  - `range_max`
  - `output_frame_id`
- bo sung policy motion cho blind-zone:
  - forward allowed
  - rotation allowed
  - short reverse conditional
  - long reverse prohibited
- tuning toc do va threshold cho khong gian demo nho
- xu ly navigation failure:
  - goal timeout
  - planner failure
  - oscillation
- noi `frontier_explorer.py` voi `navigator_adapter.py`
- danh gia blind-zone:
  - hai ben
  - phia sau
  - vat can thap tren san
- lap ke hoach nang cap dai han:
  - `Phase 4A`: synthetic `/scan` cho local costmap
  - `Phase 8 enhancement`: `PointCloud2` vao local costmap

### File du kien dong vao

- `robot/scripts/navigation/navigator_adapter.py`
- `robot/config/navigation/*.yaml`
- launch navigation lien quan
- [robot/launch/mapping/depth_scan.launch](/Users/admin/Desktop/ROS/robot/launch/mapping/depth_scan.launch:1)

### Deliverable

- robot co the di toi frontier va tiep tuc du gap vat can don gian

### Test

- dat ghe / hop nho vao duong di
- xac minh local planner replan hoac tranh vat can
- dat vat can thap de kiem tra ground/height filtering co gay false positive hay false negative khong
- xac minh khong co loi `Could not transform sensor data`

### Exit criteria

- robot khong can operator teleop de qua vat can co ban trong bai test

## 13. Phase 5: Completion logic va return-home

Status hien tai: `planned`

### Muc tieu

Ket thuc exploration dung luc va quay ve diem ban dau.

### Cong viec

- them completion criteria:
  - `NoUsefulReachableFrontier`
  - `MapStable`
- tach hai metric:
  - `LocalFrontierGain = KnownCells_after_observe - KnownCells_before_observe`
  - `GlobalMapGrowth = KnownCells(t) - KnownCells(t-delta)`
- dat nguong `epsilon` va cua so `stable_window_sec`
- chi coi `goal reached` la hop le neu sau `observe` co `LocalFrontierGain` du dieu kien hoac co ly do blacklist ro rang
- them `WAIT_MAP_UPDATE` truoc `VERIFY_MAP_GAIN`
- neu `LocalFrontierGain` thap:
  - `reobserve` neu con retry budget
  - sau do moi `penalize/blacklist`
- them retry budget cho frontier fail
- them unreachable blacklist co TTL hoac retry count
- them `VERIFY_MAP_GAIN` sau `OBSERVE`
- goi navigation tro ve `start_pose`
- fallback:
  - neu return-home that bai, mission vao `failed`
  - khong danh dau `completed` neu chua ve duoc home

### File du kien dong vao

- `robot/scripts/mission/frontier_explorer.py`
- `robot/scripts/mission/mission_orchestrator.py`

### Deliverable

- mission co the tu ket thuc va quay ve home
- frontier khong mang lai gain bi blacklist/penalize
- co phan biet ro giua `frontier quality` va `global mission completion`

Luu y khi dem `KnownCells`:

- uu tien dem so cell `!= -1`
- can dam bao so sanh tren cung quy uoc frame/map snapshot
- neu occupancy grid co the resize, can normalize hoac rang buoc cach dem de tranh sai lech gia

Huong nang cap sau MVP:

- `LocalFrontierGain` nen duoc tinh tren mot ROI quanh frontier cluster hoac observation pose
- `GlobalMapGrowth` tiep tuc dung cho mission-level completion
- cach tach nay giup tranh viec frontier A duoc cong gain gia tao do SLAM cap nhat o mot vung khac cua map

### Test

- map nho trong simulator
- xac minh sau khi het frontier, robot quay ve start pose
- xac minh frontier dat toi nhung `gain ~= 0` khong bi lap vo han

### Exit criteria

- mission `explore_area` co `completed` chi khi:
  - exploration xong
  - return-home thanh cong

## 14. Phase 6: Map persistence va operator UX

Status hien tai: `planned`

### Muc tieu

Luu map va phan hoi trang thai ro rang cho operator.

### Cong viec

- khi mission xong, goi co che save map hien co
- dat ten map theo:
  - tham so mission
  - hoac timestamp
- them mission progress status cho UI:
  - frontier count
  - frontier current target
  - mission elapsed time
  - return-home progress
- them canh bao khi:
  - map chua san sang
  - move_base khong co
  - khong tim thay frontier

### File du kien dong vao

- backend route/status lien quan
- UI map panel
- mission status payload

### Deliverable

- operator nhin thay robot dang o phase nao
- map duoc luu tu dong khi mission hoan tat

### Test

- chay mission xong va kiem tra thu muc `saved_maps`

### Exit criteria

- mission xong thi co artifact map va UI hien ro ket qua

## 15. Phase 7: Simulator-first verification

Status hien tai: `planned`

### Muc tieu

Xac thuc autonomous exploration trong simulator truoc khi dua len robot that.

### Cong viec

- mo rong simulator stack de co:
  - map dang thay doi
  - scan hop ly
  - navigation feedback
- neu can, dung Gazebo / TurtleBot simulation cho scan va obstacle that hon
- tao test scene:
  - phong hinh chu nhat
  - co vat can noi bo
  - co 1-2 ngo cut
- replay mission `explore_area` nhieu lan

### File du kien dong vao

- `robot/launch/simulation/*`
- `docs/plans/simulator-implementation-plan.md`

### Deliverable

- bai test lap lai duoc cho exploration

### Exit criteria

- mission pass trong simulator truoc khi chay tren robot that

## 16. Phase 8: Robot-that hardening

Status hien tai: `planned`

### Muc tieu

Dua autonomous exploration len robot that mot cach an toan.

### Cong viec

- giam max speed cho mode exploration
- bo sung safety timeout neu mat `/scan` hoac `/odom`
- bo sung safety timeout neu mat depth image hoac `camera_info`
- stop mission neu localization diverges
- bo sung operator takeover:
  - teleop takeover
  - emergency stop
- bo sung canh bao runtime cho:
  - blind-zone risk
  - scan frame mismatch
  - scan stale data
- log:
  - frontier da thu
  - frontier fail
  - navigation latency
  - map completion time

### Deliverable

- mission exploration chay duoc tren khu demo that

### Test

- chay it nhat 3 lan trong cung khu demo
- co vat can tinh va 1 tinh huong dynamic obstacle nhe

### Exit criteria

- robot quet map, tranh vat can co ban, quay ve start, va khong can can thiep tay trong bai test muc tieu

## 17. Definition of Done

Use case duoc xem la dat khi:

1. Operator gui lenh `quet map khu vuc nay`.
2. Backend parse thanh `explore_area`.
3. Mission node luu `start_pose`.
4. Mission thuc hien `initial observation`.
5. Exploration planner tao observation goal `x,y,yaw`.
6. `move_base` tu di va tranh vat can.
7. Robot `orient -> observe -> verify map gain` tai moi frontier hieu luc.
8. `/map` duoc mo rong cho den khi khong con frontier co ich va reachable.
9. Robot quay ve `start_pose`.
10. Map duoc luu.
11. UI hien mission `completed` cung thong tin map artifact.

### 17.1. Tieu chi dinh luong

- `depth stream maintained`
- `synthetic /scan valid`
- `khong co TF failure`
- `khong goal thrashing`
- `unreachable frontier duoc xu ly`
- `exploration terminates`
- `stale scan stops mission`
- `stale odom stops mission`
- `long blind reverse prevented`
- `map gain` duoc ghi log theo moi frontier da observe
- `it nhat 3 lan chay lap lai`
- `khong collision`
- `home return position error duoc ghi log`
- `home return yaw error duoc ghi log`
- `map completion time duoc ghi log`
- `navigation success rate duoc ghi log`

## 18. Thu tu trien khai khuyen nghi

Neu can toi uu thoi gian va giam rui ro, nen lam theo thu tu:

1. `Phase 0`
2. `Phase 0.5`
3. `Phase 1`
4. `Phase 2`
5. `Phase 3`
6. `Phase 7A`: frontier simulation va integration test
7. `Phase 4`
8. `Phase 7B`: full navigation mission simulation
9. `Phase 5`
10. `Phase 6`
11. `Phase 8`

Ly do:

- phai co sensor health va navigation baseline truoc
- phai co contract va mission skeleton truoc
- frontier logic nen test trong simulator truoc robot that
- can tach simulator test som cho planner va simulator test muon cho full mission
- obstacle avoidance nen dua cho `move_base`, khong nen custom som

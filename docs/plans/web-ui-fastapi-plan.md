# Web UI and FastAPI Execution Plan

## 1. Muc tieu

Xay dung lop giao dien web va backend API cho phep:

- nhap lenh tieng Viet
- parse lenh thanh JSON co cau truc
- gui command sang ROS
- nhan status tu robot va hien thi lai tren giao dien

Scope cua tai lieu nay chi tap trung vao `frontend` va `backend`, khong di sau vao ROS runtime implementation.

## 2. Ket qua can co

Sau giai doan nay, he thong phai demo duoc flow:

`User -> Web UI -> FastAPI -> Ollama -> command validation -> ROS publish -> status response -> Web UI`

## 3. Kien truc de xuat

## 3.1. Frontend

Mot trang web don gian, uu tien server-rendered hoac HTML + JS nhe, gom:

- khung nhap lenh
- nut gui lenh
- khu vuc hien thi JSON parser output
- khu vuc hien thi robot status
- lich su command gan day
- nut `Stop` noi bat

## 3.2. Backend

FastAPI phu trach:

- phuc vu trang web
- cung cap REST API
- goi Ollama
- validate command schema
- publish command sang ROS qua `roslibpy`
- subscribe status tu ROS va day lai frontend

## 3.3. Luong du lieu

1. User nhap lenh tren web.
2. Frontend goi `POST /api/commands`.
3. Backend goi Ollama de parse intent.
4. Backend validate output.
5. Backend publish command len ROS.
6. Robot runtime xu ly command.
7. Robot publish status.
8. Backend cap nhat status cho frontend.

## 4. Pham vi frontend

## 4.1. Must-have

- form nhap lenh
- submit lenh
- hien thi intent JSON
- hien thi ket qua thanh cong/that bai
- hien thi command status moi nhat
- nut stop khan cap

## 4.2. Nice-to-have

- danh sach lich su command
- trang thai ket noi backend
- trang thai ket noi robot
- auto-refresh hoac streaming status

## 4.3. Khong lam o phase dau

- auth
- multi-user
- dashboard phuc tap
- ban do nhung truc tiep
- video stream camera

## 5. Pham vi backend

## 5.1. Must-have

- `GET /` tra ve web UI
- `POST /api/commands`
- `GET /api/health`
- `GET /api/status/latest`
- parser service goi Ollama
- command schema validation
- ROS publisher
- log request va response

## 5.2. Nice-to-have

- `GET /api/commands/history`
- `WS /api/stream`
- command retry policy
- metrics co ban

## 5.3. Khong lam o phase dau

- auth token
- database chinh thuc
- queue phan tan
- horizontal scaling

## 6. API contract de xuat

## 6.1. Health

### `GET /api/health`

Response:

```json
{
  "status": "ok",
  "ollama": "reachable",
  "rosbridge": "reachable"
}
```

## 6.2. Command submit

### `POST /api/commands`

Request:

```json
{
  "text": "Dung lai ngay",
  "source": "web-ui"
}
```

Response:

```json
{
  "accepted": true,
  "command": {
    "command_id": "cmd-123",
    "intent": "stop_robot",
    "parameters": {},
    "priority": "high"
  },
  "publish_result": "queued"
}
```

## 6.3. Latest status

### `GET /api/status/latest`

Response:

```json
{
  "command_id": "cmd-123",
  "state": "running",
  "message": "Robot stopping",
  "updated_at": "2026-07-22T11:50:00+07:00"
}
```

## 6.4. Optional streaming

### `WS /api/stream`

Push event:

```json
{
  "event": "robot_status",
  "data": {
    "command_id": "cmd-123",
    "state": "succeeded"
  }
}
```

## 7. Command schema trong backend

Backend nen su dung Pydantic model cho 3 lop:

- `CommandRequest`
- `ParsedCommand`
- `RobotStatus`

## 7.1. `CommandRequest`

```json
{
  "text": "Tien len 20 centimet",
  "source": "web-ui"
}
```

## 7.2. `ParsedCommand`

```json
{
  "command_id": "cmd-124",
  "intent": "move_linear",
  "parameters": {
    "speed_mps": 0.1,
    "duration_sec": 2.0
  },
  "priority": "normal",
  "source": "web-ui",
  "timestamp": "2026-07-22T11:55:00+07:00"
}
```

## 7.3. `RobotStatus`

```json
{
  "command_id": "cmd-124",
  "state": "running",
  "message": "Executing move_linear",
  "updated_at": "2026-07-22T11:55:02+07:00"
}
```

## 8. Cau truc module de xuat

```text
backend/
  app/
    main.py
    config.py
    schemas.py
    routes/
      health.py
      commands.py
      status.py
    services/
      ollama_client.py
      llm_parser.py
      ros_client.py
      status_cache.py
    templates/
      index.html
    static/
      app.css
      app.js
```

## 9. Giao dien Web UI de xuat

## 9.1. Khu vuc chinh

- `Command Input`
  - input text
  - send button
  - emergency stop button
- `Parsed JSON`
  - hien raw parser result
- `Execution Status`
  - state
  - message
  - timestamp
- `Recent Commands`
  - list 5-10 command gan nhat

## 9.2. Hanh vi UI

- Disable nut `Send` trong luc request dang gui.
- Nut `Stop` luon visible va mau noi bat.
- Hien loi ro neu:
  - backend down
  - ollama timeout
  - schema parse fail
  - ros publish fail

## 9.3. Nguyen tac UI

- khong phuc tap hoa frontend o phase dau
- uu tien debug visibility hon thiet ke dep
- hien JSON va status ro rang de test nhanh

## 10. Luong xu ly backend chi tiet

## 10.1. Submit command

1. Nhan `text` tu request.
2. Kiem tra text rong hoac qua dai.
3. Neu la emergency phrase, bo qua LLM va map truc tiep `stop_robot`.
4. Neu khong, goi Ollama parser.
5. Parse response thanh JSON.
6. Validate Pydantic schema.
7. Gan `command_id`.
8. Publish sang ROS.
9. Tra response cho frontend.

## 10.2. Status sync

1. Backend subscribe topic status tu ROS.
2. Cap nhat `status_cache`.
3. Frontend pull qua endpoint hoac nhan qua WebSocket.

## 10.3. Error handling

- Ollama timeout:
  - tra `503` hoac `504`
- Schema invalid:
  - tra `422`
- ROS unavailable:
  - tra `503`
- Internal error:
  - tra `500`

## 11. Prompting strategy cho Ollama

## 11.1. Muc tieu

Bat model tra ve JSON on dinh, khong them van ban giai thich.

## 11.2. Nguyen tac

- prompt ngan, ro
- liet ke tap intent hop le
- dua vi du input/output
- yeu cau tra ve JSON duy nhat

## 11.3. Fallback rule-based

Khong dua vao LLM cho:

- `dung lai`
- `stop`
- `dung khan cap`

Va co the them cho:

- `tien len`
- `lui lai`
- `xoay trai`
- `xoay phai`

Neu muon tang tinh on dinh trong phase dau.

## 12. Milestone trien khai

## Milestone A: Skeleton app

### Cong viec

- Tao FastAPI app.
- Tao route `GET /api/health`.
- Tao route `GET /`.
- Tao HTML page toi thieu.

### Exit criteria

- Mo duoc trang web local.
- Health endpoint tra `ok`.

## Milestone B: Command submit without Ollama

### Cong viec

- Tao `POST /api/commands`.
- Hard-code mapping cho 3 lenh:
  - stop
  - move forward
  - rotate
- Hien response len UI.

### Exit criteria

- Submit lenh va nhan command JSON hop le.

## Milestone C: Ollama integration

### Cong viec

- Viet `ollama_client.py`.
- Viet `llm_parser.py`.
- Them prompt template.
- Validate parser output.

### Exit criteria

- Parser tra ve JSON dung cho bo prompt test co ban.

## Milestone D: ROS publish integration

### Cong viec

- Viet `ros_client.py`.
- Ket noi `rosbridge`.
- Publish command len `/robot_task_cmd`.

### Exit criteria

- Command duoc publish on dinh sang ROS.

## Milestone E: Status feedback

### Cong viec

- Subscribe `/robot_task_status`.
- Cache latest status.
- Hien status tren UI.

### Exit criteria

- User thay duoc command state sau khi gui lenh.

## Milestone F: Safety and polish

### Cong viec

- them emergency stop button
- them timeout
- them error banner
- them command history ngan

### Exit criteria

- UI co the demo su dung duoc trong test session thuc te.

## 13. Test plan

## 13.1. Backend unit tests

- parse emergency phrase
- parse valid Ollama response
- reject invalid schema
- handle Ollama timeout
- handle ROS publish failure

## 13.2. Frontend manual tests

- gui lenh thanh cong
- gui lenh rong
- backend down
- Ollama down
- ROS down
- stop button

## 13.3. Integration tests

- `POST /api/commands` voi mocked Ollama
- `POST /api/commands` voi mocked ROS
- health endpoint khi Ollama va ROS co mat/khong co mat

## 14. Rui ro va cach giam thieu

### Rui ro 1: Ollama tra output khong on dinh

- Giam thieu:
  - prompt template chat
  - schema validation
  - fallback rule-based

### Rui ro 2: UI khong phan biet parser fail va robot fail

- Giam thieu:
  - tach ro `parse_status` va `publish_status`

### Rui ro 3: rosbridge disconnect

- Giam thieu:
  - reconnect logic
  - health endpoint phan tach tung dependency

### Rui ro 4: stop command di qua LLM gay tre

- Giam thieu:
  - stop command hard-code

## 15. Thu tu thuc hien de xuat

1. Tao skeleton FastAPI + HTML page.
2. Hoan thanh `POST /api/commands` voi mock parser.
3. Noi UI vao API.
4. Tich hop Ollama.
5. Tich hop ROS publish.
6. Tich hop robot status.
7. Them stop button va safety rules.
8. Test end-to-end.

## 16. Deliverable cuoi cung

- Mot web UI su dung duoc trong LAN.
- Mot FastAPI app goi duoc Ollama va ROS.
- API contract ro rang.
- Bo test toi thieu cho parser va endpoints.
- Demo end-to-end cho lenh co ban.

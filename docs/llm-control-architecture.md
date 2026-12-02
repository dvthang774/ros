# LLM Control Architecture

## 1. Dinh nghia van de

He thong dieu khien bang ngon ngu tu nhien khong the thay the truc tiep cho loop dieu khien thoi gian thuc.

Ly do:

- `LLM` co do tre suy luan
- ket qua khong hoan toan xac dinh
- duong di xu ly qua nhieu lop:
  - Web UI
  - backend
  - Ollama / LLM
  - rosbridge
  - ROS node
- robot can tin hieu dieu khien lien tuc va deu tan so

Vi vay, can tach he thong thanh 2 tang:

1. `Tang quyet dinh muc cao`
2. `Tang dieu khien thoi gian thuc`

## 2. Dinh nghia 2 tang

### 2.1. Tang quyet dinh muc cao

Tang nay nhan:

- lenh text
- lenh giong noi
- command theo nhiem vu

Tang nay tra ra:

- `intent`
- `parameters`
- `goal`
- `task`

Vi du:

- `Tien 20 centimet`
- `Di toi ban`
- `Quay ve home`
- `Lay coc tren ban`

Day la tang phu hop cho:

- LLM
- rule-based parser
- mission planner

### 2.2. Tang dieu khien thoi gian thuc

Tang nay nhan:

- goal da duoc xac dinh ro
- velocity command truc tiep
- navigation target

Tang nay tra ra:

- `cmd_vel`
- `move_base goal`
- trajectory
- stop signal

Day la tang phu hop cho:

- teleop
- local planner
- PID/controller
- navigation adapter
- safety stop

## 3. Nguyen tac kien truc

### Nguyen tac 1

`LLM` khong publish `Twist` lien tuc theo kieu realtime.

### Nguyen tac 2

`LLM` chi nen ra lenh muc cao:

- di dau
- lam gi
- dung khi nao

### Nguyen tac 3

Controller ROS cuc bo phai giu quyen dieu khien cuoi cung doi voi:

- van toc
- stop
- collision avoidance
- smoothing

### Nguyen tac 4

Teleop phai di theo duong ngan nhat co the.

Trong repo nay:

- Web UI
- WebSocket
- backend
- direct publish `/cmd_vel_mux/input/teleop`

la huong dung cho dieu khien tay gan realtime.

## 4. So do tong quan

```mermaid
flowchart TD
    U[User] --> V[Web UI]
    V -->|text / voice| B[FastAPI Backend]
    B --> P[Rule-based Parser]
    B --> L[LLM / Ollama]
    P --> I[Structured Intent]
    L --> I
    I --> R{Intent Type}

    R -->|high-level task| M[Mission / Navigation Layer]
    R -->|direct teleop request| T[Teleop Path]
    R -->|stop| S[Safety Stop]

    M --> N[Navigator Adapter / Mission Orchestrator]
    N --> G[ROS Goals / Task Topics]
    G --> C[Robot Runtime Controllers]

    T --> W[WebSocket Teleop]
    W --> D[/cmd_vel_mux/input/teleop]
    D --> C

    S --> D
    C --> RB[Robot Base]
```

## 5. So do do tre

```mermaid
flowchart LR
    A[Voice or Text] --> B[Backend]
    B --> C[LLM Inference]
    C --> D[Intent Validation]
    D --> E[rosbridge / ROS Topic]
    E --> F[Consumer Node]
    F --> G[Motion Output]
```

Moi mui ten them vao:

- latency
- jitter
- rui ro loi

Nen duong nay khong phu hop cho `smooth realtime control`.

## 6. So do kien truc de xuat cho repo hien tai

```mermaid
flowchart TD
    UI[Web UI]
    API[FastAPI Backend]
    LLM[Ollama]
    ROSB[rosbridge]
    DISP[task_dispatcher.py]
    NAV[navigator_adapter.py]
    MIS[mission_orchestrator.py]
    TELE[/cmd_vel_mux/input/teleop]
    BASE[Mobile Base]

    UI -->|Voice / Text Command| API
    API -->|parse hard rules| API
    API -->|complex command| LLM
    LLM --> API

    API -->|/robot_task_cmd| ROSB
    API -->|/navigation_cmd| ROSB
    API -->|/mission_cmd| ROSB

    ROSB --> DISP
    ROSB --> NAV
    ROSB --> MIS

    UI -->|Keyboard Teleop WS| API
    API -->|direct Twist| TELE
    TELE --> BASE
```

## 7. Chia nhiem vu dung

### Nen dua cho LLM

- hieu cau lenh tieng Viet
- quyet dinh intent
- suy dien waypoint / mode
- chon mission
- tao command schema

### Khong nen dua cho LLM

- ra `Twist` lien tuc 10-20 Hz
- obstacle avoidance theo frame
- can bang van toc
- emergency braking loop
- closed-loop controller

## 8. Kien truc van hanh de xuat

### Duong 1: Teleop thoi gian thuc

Dung khi:

- can lai tay
- can phan hoi nhanh
- can map robot bang tay

Flow:

```text
Web UI -> WebSocket -> backend -> /cmd_vel_mux/input/teleop -> base
```

### Duong 2: Lenh muc cao

Dung khi:

- di toi diem
- thuc hien nhiem vu
- lenh text / voice

Flow:

```text
Web UI -> backend -> parser/LLM -> ROS command topic -> ROS runtime node
```

## 9. Quyet dinh ky thuat

Kien truc dung cho du an nay nen la:

1. `LLM` chi dung de hieu va lap ke hoach muc cao.
2. `ROS runtime` giu phan dieu khien cuoi cung.
3. `Teleop` di duong rieng, bo qua LLM.
4. `Stop` phai co duong uu tien cao nhat, ngan nhat co the.

## 10. Ket luan

Neu muon robot chay muot:

- dung local controller / teleop / navigation stack

Neu muon robot "hieu nguoi":

- dung LLM de bien ngon ngu thanh muc tieu co cau truc

Kien truc tot khong phai la de `LLM` lai robot.
Kien truc tot la de `LLM` giao nhiem vu cho mot he thong dieu khien thoi gian thuc.

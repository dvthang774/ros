# ros

Hệ thống điều khiển robot **Jupiter (TurtleBot/Kobuki - ROS Kinetic)** gồm Web UI + FastAPI backend chạy trên máy điều khiển (macOS / Windows) và bộ ROS runtime chạy trên robot Jupiter (Ubuntu), kết nối qua mạng LAN hoặc **Tailscale**.

## Kiến trúc tổng quan

- **Robot Jupiter (Ubuntu / ROS Kinetic)**:
  - Kobuki/TurtleBot bringup, `rosbridge_websocket` (port `9090`), `task_dispatcher`, `runtime_manager`.
  - Camera Astra (`camera_01`, `camera_02`), tùy chọn MediaMTX WebRTC gateway (port `8889` / `8554`), mapping (`gmapping`), navigation (`amcl` + `move_base`), follow, gesture và tay máy Dynamixel AX-12 (`rchomeedu_arm`).
- **Máy điều khiển (macOS / Windows)**:
  - FastAPI backend + Web UI tại `http://localhost:8000` (Docker container `ros-backend` hoặc chạy trực tiếp bằng Python).
  - Tùy chọn Ollama LLM tại `http://localhost:11434` (container `ros-ollama`, có thể tắt bằng `START_OLLAMA=0`).

### Bảng cổng mạng cần thông giữa máy điều khiển và Jupiter

| Dịch vụ | Phía chạy | Cổng | Ghi chú |
| --- | --- | --- | --- |
| SSH | Jupiter | `22/tcp` | Đồng bộ script và điều khiển phiên ROS từ xa |
| `rosbridge_websocket` | Jupiter | `9090/tcp` | Giao tiếp chính giữa Backend và ROS |
| MediaMTX WebRTC *(tùy chọn)* | Jupiter | `8889/tcp`, `8189/udp`, `8554/tcp` | Chỉ cần khi bật `START_CAMERA_GATEWAY=1` |
| Web UI / FastAPI Backend | macOS / Windows | `8000/tcp` | Truy cập trình duyệt `http://localhost:8000` |
| Ollama *(tùy chọn)* | macOS / Windows | `11434/tcp` | Chỉ cần cho lệnh ngôn ngữ tự nhiên qua LLM |

---

## 1. Cài đặt và kết nối Tailscale

Tailscale giúp máy điều khiển (Windows / macOS) và robot Jupiter kết nối trực tiếp với nhau qua IP riêng `100.x.y.z` ngay cả khi khác mạng Wi-Fi / LAN, không cần mở port router.

> **Yêu cầu:** Cả Jupiter và máy điều khiển phải đăng nhập **cùng một tài khoản Tailscale** (hoặc được chia sẻ trong cùng Tailnet).

### 1.1. Trên Robot Jupiter (Ubuntu)

```bash
# Cài đặt Tailscale
curl -fsSL https://tailscale.com/install.sh | sh

# Bật dịch vụ tự khởi động cùng hệ thống
sudo systemctl enable --now tailscaled

# Đăng nhập và kết nối vào Tailnet (mở link hiển thị trên trình duyệt để xác nhận)
sudo tailscale up

# Xem IP Tailscale của Jupiter (dạng 100.x.y.z)
tailscale ip -4
```

Ghi lại địa chỉ IP trả về từ `tailscale ip -4` (ví dụ `100.83.208.10`) để điền vào `<JUPITER_TAILSCALE_IP>` ở các bước sau.

### 1.2. Trên macOS

1. Cài đặt Tailscale từ App Store hoặc Homebrew:
   ```bash
   brew install --cask tailscale
   ```
2. Mở ứng dụng **Tailscale** trên thanh menu → chọn **Log in** và đăng nhập cùng tài khoản với Jupiter.
3. Kiểm tra kết nối:
   ```bash
   ping -c 3 <JUPITER_TAILSCALE_IP>
   ssh mustar@<JUPITER_TAILSCALE_IP>
   ```

### 1.3. Trên Windows

1. Tải và cài đặt Tailscale tại <https://tailscale.com/download/windows> hoặc qua `winget`:
   ```powershell
   winget install Tailscale.Tailscale
   ```
2. Mở biểu tượng **Tailscale** ở khay hệ thống (System Tray) → chọn **Log in** và đăng nhập cùng tài khoản với Jupiter.
3. Mở **PowerShell** kiểm tra kết nối:
   ```powershell
   tailscale status
   ping <JUPITER_TAILSCALE_IP>
   ssh mustar@<JUPITER_TAILSCALE_IP>
   ```

> **Mẹo:** Nên thiết lập SSH key (`ssh-copy-id mustar@<JUPITER_TAILSCALE_IP>`) để đồng bộ script và khởi động ROS từ xa không cần nhập mật khẩu mỗi lần chạy.

---

## 2. Chạy trên Robot Jupiter (Ubuntu / ROS Kinetic)

### 2.1. Bố cục triển khai trên Jupiter

Launcher phía robot sử dụng các đường dẫn chuẩn sau trên Jupiter:

- `~/start_ubuntu_ros.sh`: script chính quản lý `start` / `stop` / `restart` / `status`.
- `~/turtlebot/runtime.env`: cấu hình runtime mặc định (đồng bộ từ `robot/config/ubuntu_runtime.env`).
- `~/turtlebot/start_kobuki_control.sh` và `~/turtlebot/stop_kobuki_control.sh`.
- `~/robot/`: toàn bộ launch files, scripts và models (`robot/` trong repo).

> Khi chạy `./start_operator_session.sh start` từ máy điều khiển (macOS hoặc WSL), các script trên sẽ tự động được đồng bộ lên Jupiter qua `scp`. Nếu bạn muốn cài đặt/chạy độc lập trực tiếp trên Jupiter, hãy đảm bảo các file từ thư mục `robot/`, `start_ubuntu_ros.sh` và `robot/config/ubuntu_runtime.env` đã được copy vào đúng đường dẫn trên và cấp quyền chạy (`chmod +x`).

### 2.2. Chạy nhanh trực tiếp trên Jupiter

Khi `~/turtlebot/runtime.env` đã được cấu hình sẵn:

```bash
# Khởi động stack ROS
~/start_ubuntu_ros.sh start

# Kiểm tra trạng thái
~/start_ubuntu_ros.sh status

# Khởi động lại khi thay đổi cấu hình
~/start_ubuntu_ros.sh restart

# Dừng toàn bộ ROS stack
~/start_ubuntu_ros.sh stop
```

### 2.3. Chạy trực tiếp với tùy chọn rõ ràng (tránh xung đột Conda / Python 3)

Tay máy Dynamixel (`rchomeedu_arm`) và các node ROS Kinetic dùng **Python 2**. Nếu terminal trên Jupiter đang kích hoạt Conda/Python 3, chạy theo khối lệnh sau:

```bash
source /opt/ros/kinetic/setup.bash
source ~/catkin_ws/devel/setup.bash

export START_CAMERA=1
export START_MISSION_STACK=1
export START_ARM=1
export ARM_MOCK_ENABLED=0
export START_MAPPING=0
export START_DEPTH_SCAN=0
export KOBUKI_START_MODE=background

~/start_ubuntu_ros.sh restart
```

Nếu sử dụng **WebRTC camera qua Tailscale**, bật thêm gateway và gán IP Tailscale của Jupiter:

```bash
export START_CAMERA_GATEWAY=1
export MEDIAMTX_WEBRTC_ADDITIONAL_HOSTS=<JUPITER_TAILSCALE_IP>
~/start_ubuntu_ros.sh restart
```

### 2.4. Kiểm tra trên Jupiter

```bash
# Danh sách node đang chạy
rosnode list

# Kiểm tra rosbridge đang lắng nghe cổng 9090
ss -lntp | grep 9090

# Kiểm tra tay máy Dynamixel (nếu START_ARM=1)
rosnode list | grep -E 'dynamixel_manager|manipulation_adapter'
rostopic echo -n 1 /waist_controller/state

# Xem log khi cần debug
tail -n 80 ~/turtlebot/logs/arm.log
tail -n 80 ~/turtlebot/logs/manipulation_adapter.log
```

> **Lưu ý an toàn:** Không chạy đồng thời `~/start_ubuntu_ros.sh start` ở hai terminal khác nhau vì trùng `minimal.launch` hoặc `dynamixel_manager` sẽ gây crash nodelet. Luôn dùng `~/start_ubuntu_ros.sh restart` khi cần khởi động lại.

---

## 3. Chạy trên macOS

### 3.1. Yêu cầu

- **Docker Desktop** (đang mở)
- **Git** & **OpenSSH**
- **Tailscale** đã kết nối cùng Tailnet với Jupiter
- *(Tùy chọn)* Nếu Jupiter đăng nhập SSH bằng mật khẩu thay vì SSH key:
  ```bash
  brew install hudochenkov/sshpass/sshpass
  ```

### 3.2. Cấu hình `session.env`

```bash
git clone https://github.com/dvthang774/ros.git
cd ros
cp session.env.example session.env
```

Mở file `session.env` và chỉnh tối thiểu các biến sau (thay `<JUPITER_TAILSCALE_IP>` bằng IP Tailscale của Jupiter):

```env
SESSION_PROFILE=runtime

# Phía Mac
START_LOCAL_WEBUI=1
START_OLLAMA=0          # 0 = không khởi động Ollama, 1 = bật Ollama

# Phía robot Jupiter
START_REMOTE_ROS=1
ROBOT_SSH_TARGET=mustar@<JUPITER_TAILSCALE_IP>
REMOTE_START_SCRIPT=~/start_ubuntu_ros.sh

# Kết nối Backend -> rosbridge trên Jupiter
ROSBRIDGE_HOST=<JUPITER_TAILSCALE_IP>
ROSBRIDGE_PORT=9090
ROS_TELEOP_TOPIC=/cmd_vel_mux/input/teleop
```

> Nếu khai báo URL có dấu `&` trong `session.env` (ví dụ `CAMERA_1_WEBRTC_EMBED_URL`), bắt buộc bọc trong dấu nháy đơn `'...'`.

### 3.3. Khởi động trên macOS

**Cách 1 — Chạy trọn gói cả Jupiter + Web UI trên Mac bằng 1 lệnh:**

```bash
# Chạy không khởi động Ollama
START_OLLAMA=0 ./start_operator_session.sh start

# Chạy kèm Ollama (nếu muốn dùng LLM parser)
START_OLLAMA=1 ./start_operator_session.sh start

# Nếu dùng mật khẩu SSH thay vì SSH key
START_OLLAMA=0 ./start_operator_session.sh restart --p 'mat-khau-ssh'
```

Các `SESSION_PROFILE` hỗ trợ trong `session.env`:
- `runtime`: Base + rosbridge + dispatcher + camera + arm + mission stack (mặc định).
- `mapping`: Base + rosbridge + dispatcher + camera + `gmapping` để quét bản đồ.
- `base`: Chỉ bringup cơ bản + rosbridge + dispatcher.

**Cách 2 — Chỉ chạy Web UI trên Mac (khi Jupiter đã tự bật ROS):**

```bash
# Không khởi động Ollama
START_OLLAMA=0 ./start_mac_webui.sh start

# Có khởi động Ollama
START_OLLAMA=1 ./start_mac_webui.sh start
```

**Kiểm tra trạng thái & Dừng:**

```bash
./start_operator_session.sh status
./start_operator_session.sh stop

# Hoặc nếu chỉ chạy Web UI trên Mac:
./start_mac_webui.sh status
./start_mac_webui.sh stop
```

Truy cập Web UI tại: **<http://localhost:8000>**

---

## 4. Chạy trên Windows

### 4.1. Yêu cầu

- **Docker Desktop for Windows** (khuyến nghị bật **WSL 2 backend**)
- **Git for Windows**
- **Tailscale for Windows** đã kết nối cùng Tailnet với Jupiter

### 4.2. Cách 1 — Chạy bằng PowerShell + Docker Compose (khuyến nghị)

Phù hợp nhất khi ROS đã được bật sẵn trên Jupiter (hoặc bạn SSH vào Jupiter để chạy `~/start_ubuntu_ros.sh start`).

1. Clone repo và tạo file cấu hình:
   ```powershell
   git clone https://github.com/dvthang774/ros.git
   cd ros
   Copy-Item session.env.example session.env
   ```
2. Mở `session.env` và cập nhật:
   ```env
   ROSBRIDGE_HOST=<JUPITER_TAILSCALE_IP>
   ROSBRIDGE_PORT=9090
   ROS_TELEOP_TOPIC=/cmd_vel_mux/input/teleop
   ```
3. Khởi chạy Web UI **không cần Ollama**:
   ```powershell
   docker compose --env-file session.env -f docker/compose.backend.yml up -d --build
   ```
4. *(Tùy chọn)* Nếu muốn bật thêm **Ollama** để dùng lệnh văn bản qua LLM:
   ```powershell
   docker compose -f docker/compose.ollama.yml up -d
   # Lần đầu cần tải model mặc định:
   docker exec -it ros-ollama ollama pull qwen2.5:3b
   ```
5. Kiểm tra & dừng:
   ```powershell
   # Kiểm tra container đang chạy
   docker ps

   # Kiểm tra API health
   Invoke-RestMethod http://localhost:8000/api/health

   # Dừng backend (và Ollama nếu có bật)
   docker compose -f docker/compose.backend.yml down
   docker compose -f docker/compose.ollama.yml down
   ```

Truy cập Web UI tại: **<http://localhost:8000>**

### 4.3. Cách 2 — Dùng full script Bash qua WSL 2 (Ubuntu on Windows)

Nếu muốn dùng `./start_operator_session.sh` (tự động SSH & đồng bộ script sang Jupiter giống hệt macOS):

1. Cài WSL 2 (`wsl --install`) và bật **Settings → Resources → WSL Integration** trong Docker Desktop.
2. Mở terminal **Ubuntu (WSL)**, clone repo trong WSL và chạy đúng các lệnh ở [Mục 3 (macOS)](#3-chạy-trên-macos):
   ```bash
   cp session.env.example session.env
   # Chỉnh ROBOT_SSH_TARGET và ROSBRIDGE_HOST trong session.env
   START_OLLAMA=0 ./start_operator_session.sh start
   ```

### 4.4. Cách 3 — Chạy Backend trực tiếp bằng Python trên Windows (không dùng Docker)

Yêu cầu Python 3.10+:

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

$env:ROSBRIDGE_HOST="<JUPITER_TAILSCALE_IP>"
$env:ROSBRIDGE_PORT="9090"
$env:ROS_TELEOP_TOPIC="/cmd_vel_mux/input/teleop"

uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

---

## 5. Kiểm tra nhanh & Xử lý lỗi thường gặp

### Kiểm tra sức khỏe hệ thống

- macOS / Linux / WSL:
  ```bash
  curl http://localhost:8000/api/health
  ```
- Windows PowerShell:
  ```powershell
  Invoke-RestMethod http://localhost:8000/api/health
  ```

Kết quả mong đợi:
```json
{
  "status": "ok",
  "ollama": "reachable",
  "rosbridge": "reachable"
}
```

> Nếu bạn chạy với `START_OLLAMA=0`, kết quả sẽ là `"status": "degraded"` và `"ollama": "unreachable"` — đây là trạng thái **bình thường**. Toàn bộ teleop, map, camera, navigation, follow, arm, gesture và các lệnh rule-based vẫn hoạt động đầy đủ miễn `"rosbridge": "reachable"`.

### Một số lỗi phổ biến

- **`rosbridge: unreachable`**:
  - Kiểm tra `tailscale status` trên cả hai máy và thử `ping <JUPITER_TAILSCALE_IP>`.
  - Kiểm tra `ROSBRIDGE_HOST` trong `session.env` đã đúng IP Tailscale của Jupiter chưa.
  - Kiểm tra trên Jupiter xem `rosbridge_websocket` đang mở cổng `9090` chưa (`ss -lntp | grep 9090`).
- **Docker trên Windows báo lỗi không thấy engine**:
  - Đảm bảo **Docker Desktop** đã khởi động xong (biểu tượng Docker màu xanh / Running).
- **Camera WebRTC không lên hình qua Tailscale**:
  - Đảm bảo trên Jupiter đã đặt `MEDIAMTX_WEBRTC_ADDITIONAL_HOSTS=<JUPITER_TAILSCALE_IP>` và không có tiến trình cũ chiếm cổng `8889`.

---

## Tài liệu tham khảo thêm

- [docs/run-features.md](docs/run-features.md) — Chi tiết chạy từng tính năng (teleop, mapping, camera, arm, follow).
- [docs/jupiter-ros-system-overview.md](docs/jupiter-ros-system-overview.md) — Kiến trúc ROS trên robot Jupiter.
- [docs/arm-control.md](docs/arm-control.md) — Hướng dẫn vận hành & giới hạn an toàn tay máy Dynamixel.
- [docs/navigation-map-guide.md](docs/navigation-map-guide.md) — Hướng dẫn lưu map và chạy navigation (`amcl` + `move_base`).

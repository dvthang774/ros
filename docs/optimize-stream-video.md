# Optimize Stream Video

## Muc tieu

Tai lieu nay mo ta cach toi uu video preview tren WebUI khi:

- robot duoc dieu khien tu xa qua Internet;
- teleop di qua `WebSocket -> backend -> rosbridge`;
- robot van phai giu `2 camera depth` de sinh `/scan` va phuc vu SLAM/navigation.

Huong toi uu duoc chot la:

- giu `depth pipeline` tren robot cho perception;
- giu `teleop` qua WebSocket;
- giam tai `operator preview` tren WebUI;
- tach `preview stream` va `scan/perception stream` ve mat logic.

## Kien truc ffmpeg phu hop nhat voi repo nay

Repo nay co 3 luong rieng can tach ro:

```text
1. Teleop
Browser -> FastAPI -> rosbridge -> /cmd_vel_mux/input/teleop

2. Perception
Depth camera -> ROS depth pipeline -> /scan -> SLAM / navigation

3. Operator video
RGB camera -> ffmpeg -> H.264/HLS hoac WebRTC -> WebUI
```

Voi repo nay, `ffmpeg` khong nen chen vao:

- `/scan`
- SLAM
- obstacle avoidance
- teleop

No chi nen dung cho `operator preview`.

Ly do:

- depth pipeline dang phuc vu navigation va mapping, khong nen bi thay doi de toi uu video preview;
- teleop can on dinh va nhe, da tach rieng qua WebSocket;
- video operator co the hy sinh chat luong de doi lay latency.

Kien truc phu hop nhat hien tai la:

```text
robot
  -> ffmpeg doc 1 RGB source
  -> xuat H.264/HLS
  -> backend proxy cung origin
  -> <video> tren WebUI
```

Neu da co gateway WebRTC rieng, WebUI co the chay:

```text
robot/gateway
  -> WebRTC player page
  -> WebUI iframe embed
```

Backend giu vai tro:

- giu cung origin `localhost:8000`;
- uu tien H.264/HLS cho preview thuong dung;
- ho tro embed WebRTC ben ngoai neu co gateway;
- fallback ve MJPEG neu can debug nhanh.

## Da ap dung trong repo

### 1. WebUI chi preview 1 camera cho operator

WebUI hien chi preview `camera_1` de giam:

- tai browser;
- payload video qua Internet;
- do tre cam nhan khi teleop.

Camera thu hai van khong bi tat tren robot. No van co the tiep tuc phuc vu:

- `/scan`
- SLAM
- local perception

Preview slot hien tai co:

- topic selector rieng;
- MJPEG preview;
- metadata nhe.

File lien quan:

- `backend/app/templates/index.html`
- `backend/app/static/app.js`

### 2. Preview camera da chuyen sang multi-transport endpoint

WebUI hien ho tro 3 mode:

- `mjpeg`
- `hls`
- `webrtc_embed`

Trong do:

- `hls` la mode preview chinh cho H.264;
- `webrtc_embed` dung khi robot co san gateway WebRTC/player page;
- `mjpeg` giu lai lam fallback.

Muc dich:

- bo vong lap request `frame` lien tuc;
- chuyen tu `<img>` MJPEG sang `<video>` cho H.264/HLS;
- giu cung mot frontend khi sau nay doi sang WebRTC gateway.

File lien quan:

- `backend/app/routes/camera.py`
- `backend/app/static/app.js`

### 3. Preview FPS duoc throttle o backend fallback

Neu backend dang fallback sang ROS compressed image, route stream noi bo van gioi han FPS preview bang query `max_fps`.

Muc dich:

- giam so frame di qua Tailscale;
- giam CPU encode/decode phia browser;
- giam do tre cam nhan khi teleop tu xa.

File lien quan:

- `backend/app/routes/camera.py`

Mac dinh:

- `CAMERA_PREVIEW_MAX_FPS=8`

### 4. Ho tro cau hinh H.264/HLS va WebRTC theo tung camera

Them env:

- `CAMERA_PREVIEW_TRANSPORT`
- `CAMERA_1_MJPEG_URL`
- `CAMERA_2_MJPEG_URL`
- `CAMERA_1_HLS_URL`
- `CAMERA_2_HLS_URL`
- `CAMERA_1_WEBRTC_EMBED_URL`
- `CAMERA_2_WEBRTC_EMBED_URL`
- `CAMERA_PROXY_CONNECT_TIMEOUT_SECONDS`
- `CAMERA_HLS_PROXY_TIMEOUT_SECONDS`

Neu `CAMERA_PREVIEW_TRANSPORT=hls`, WebUI se doc HLS qua backend proxy.

Neu `CAMERA_PREVIEW_TRANSPORT=webrtc_embed`, WebUI se nap player page WebRTC qua iframe.

Neu `CAMERA_PREVIEW_TRANSPORT=mjpeg`, WebUI se dung MJPEG.

File lien quan:

- `backend/app/config.py`
- `backend/app/routes/camera.py`
- `docker/compose.backend.yml`
- `session.env.example`

### 5. Camera topic list khong con phu thuoc vao rosapi moi lan preview

Backend camera subscriber da bo path lam moi topic bang `/rosapi/topics` trong `start()` va `list_topics()` de tranh treo request camera.

File lien quan:

- `backend/app/services/ros_client.py`

## Kien truc duoc khuyen nghi

```text
[Teleop]
Browser
  -> localhost WebUI
  -> FastAPI backend
  -> rosbridge qua Tailscale
  -> /cmd_vel_mux/input/teleop

[Operator Preview]
mot RGB source rieng
  -> ffmpeg H.264/HLS
  -> backend proxy /api/camera/hls/...
  -> WebUI video

[Perception / Scan]
camera_01 depth
camera_02 depth
  -> local depth processing
  -> /scan / costmap / mapping
```

Diem quan trong:

- preview stream co the giam FPS va resolution;
- depth stream cho `/scan` khong nen giam vo toi va.

## Bien moi truong can dung

Tren may operator, co the them vao `session.env`:

```bash
ROS_CAMERA_TOPICS=/camera_01/rgb/image_raw/compressed,/camera_02/rgb/image_raw/compressed
CAMERA_PREVIEW_TRANSPORT=hls
CAMERA_1_MJPEG_URL=
CAMERA_2_MJPEG_URL=
CAMERA_1_HLS_URL=
CAMERA_2_HLS_URL=
CAMERA_1_WEBRTC_EMBED_URL=
CAMERA_2_WEBRTC_EMBED_URL=
CAMERA_PREVIEW_MAX_FPS=8
CAMERA_PREVIEW_POLL_SECONDS=10
CAMERA_PROXY_CONNECT_TIMEOUT_SECONDS=5
CAMERA_HLS_PROXY_TIMEOUT_SECONDS=5
```

Mac dinh:

- `CAMERA_PREVIEW_MAX_FPS=8`
- `CAMERA_PREVIEW_POLL_SECONDS=10`

Neu mang rat yeu:

```bash
CAMERA_PREVIEW_MAX_FPS=5
CAMERA_PREVIEW_POLL_SECONDS=15
```

Neu da co ffmpeg tren robot va muon dung HLS/H.264:

```bash
CAMERA_PREVIEW_TRANSPORT=hls
CAMERA_1_HLS_URL=http://100.83.208.10:8092/index.m3u8
START_CAMERA_MJPEG=1
CAMERA_MJPEG_INPUT_DEVICE=/dev/video0
CAMERA_HLS_HTTP_PORT=8092
```

Neu muon de `start_operator_session.sh` tu bat HLS tren robot, co the them:

```bash
START_CAMERA_MJPEG=1
CAMERA_PREVIEW_TRANSPORT=hls
CAMERA_1_HLS_URL=http://100.83.208.10:8092/index.m3u8
CAMERA_MJPEG_INPUT_DEVICE=/dev/video0
CAMERA_MJPEG_INPUT_FORMAT=mjpeg
CAMERA_MJPEG_INPUT_FPS=10
CAMERA_MJPEG_INPUT_SIZE=640x480
CAMERA_MJPEG_OUTPUT_FPS=10
CAMERA_MJPEG_OUTPUT_SIZE=320x240
CAMERA_HLS_HTTP_HOST=0.0.0.0
CAMERA_HLS_HTTP_PORT=8092
CAMERA_HLS_DIR=/tmp/camera_preview_hls
CAMERA_HLS_SEGMENT_TIME=1
CAMERA_HLS_LIST_SIZE=3
```

Neu da co gateway WebRTC ben ngoai:

```text
CAMERA_PREVIEW_TRANSPORT=webrtc_embed
CAMERA_1_WEBRTC_EMBED_URL=http://100.83.208.10:8889/
```

Neu gateway WebRTC duoc publish tu `web_video_server -> ffmpeg -> MediaMTX`, nen them ro cac bien probe de ffmpeg doc duoc MJPEG multipart on dinh:

```bash
START_CAMERA_GATEWAY=1
START_WEB_VIDEO_SERVER=1
CAMERA_PREVIEW_TRANSPORT=webrtc_embed
CAMERA_1_WEBRTC_EMBED_URL='http://100.83.208.10:8889/camera_1?controls=false&muted=true&autoplay=true&playsInline=true'
CAMERA_GATEWAY_SOURCE_URL='http://127.0.0.1:8080/stream?topic=/camera_01/rgb/image_raw&type=ros_compressed'
CAMERA_GATEWAY_SOURCE_FORMAT=mpjpeg
CAMERA_GATEWAY_PROBE_SIZE=10000000
CAMERA_GATEWAY_ANALYZE_DURATION=5000000
CAMERA_GATEWAY_READ_WRITE_TIMEOUT_US=10000000
CAMERA_GATEWAY_HTTP_RECONNECT=1
CAMERA_GATEWAY_OUTPUT_FPS=12
CAMERA_GATEWAY_OUTPUT_SIZE=480x360
```

Ly do:

- `web_video_server` tra ve multipart MJPEG, ffmpeg can du probe de lay width/height tu frame dau;
- neu probe khong du, ffmpeg se bao `Could not find codec parameters` va MediaMTX se mo cong `8554/8889` nhung path `camera_1` van khong co stream;
- WebRTC chi giam latency khi publisher H264 da publish thanh cong vao `rtsp://127.0.0.1:8554/camera_1`.

Neu Astra chi publish `sensor_msgs/CompressedImage` ma khong co topic raw `/camera_xx/rgb/image_raw`, bo qua `web_video_server` va publish thang tu ROS compressed topic:

```bash
START_CAMERA_GATEWAY=1
CAMERA_PREVIEW_TRANSPORT=webrtc_embed
CAMERA_1_WEBRTC_EMBED_URL='http://100.83.208.10:8889/camera_1?controls=false&muted=true&autoplay=true&playsInline=true'
CAMERA_GATEWAY_ROS_COMPRESSED_TOPIC=/camera_01/rgb/image_raw/compressed
CAMERA_GATEWAY_ROS_COMPRESSED_BRIDGE_SCRIPT=~/robot/scripts/operations/ros_compressed_to_rtsp.py
```

Luong nay se la:

```text
/camera_01/rgb/image_raw/compressed
  -> ros_compressed_to_rtsp.py
  -> ffmpeg stdin
  -> rtsp://127.0.0.1:8554/camera_1
  -> MediaMTX WebRTC :8889
  -> WebUI
```

Uu diem:

- bo han `web_video_server`
- khong can `/camera_01/rgb/image_raw`
- phu hop voi Astra dang chi co topic `/compressed`

WebUI se doc:

```text
http://localhost:8000/api/camera/hls/camera_1/index.m3u8
```

Muc tieu:

- 320x240
- 10 FPS
- H.264/HLS latency thap hon MJPEG
- de browser hien thi qua `<video>`

## Cach restart de an config moi

Sau khi sua env hoac code backend:

```bash
cd /Users/admin/Desktop/ROS
./start_mac_webui.sh stop
ROSBRIDGE_HOST=100.83.208.10 ROSBRIDGE_PORT=9090 ./start_mac_webui.sh start
```

Neu can build lai image backend:

```bash
cd /Users/admin/Desktop/ROS
docker compose -f docker/compose.backend.yml up -d --build
```

## Tuning tren robot

Neu can giam do tre video them nua, uu tien giam `RGB preview`, khong giam depth scan tru khi da danh gia lai quality cua `/scan`.

Thu tu khuyen nghi:

1. Giu 2 camera depth cho scan.
2. Chi chon 1 RGB lam preview cho operator.
3. Giam preview FPS xuong `10` hoac `8`.
4. Chi stream `compressed` cho WebUI.

Neu launch Astra cho phep tach thong so `rgb` va `depth`, uu tien:

- `depth`: giu thong so phuc vu scan;
- `rgb`: giam resolution/FPS de operator xem tu xa.

## Gioi han hien tai

Hien tai repo dung:

- `ffmpeg H.264/HLS` neu co URL cau hinh;
- `WebRTC embed` neu co gateway/player page;
- `CompressedImage` trong ROS cho fallback MJPEG;
- JSON nhe chi cho metadata camera.

Day la muc toi thieu hop ly de chuyen preview sang H.264 ma khong dong vao `/scan`.

## Phase tiep theo duoc khuyen nghi

### Phase A: WebRTC/H264 preview

Muc tieu:

- latency thap hon;
- giam CPU browser/backend;
- phu hop teleop tu xa tot hon.

Kien truc:

```text
/camera_01/rgb/image_raw
  -> web_video_server :8080
  -> ffmpeg (libx264, zerolatency)
  -> rtsp://127.0.0.1:8554/camera_1
  -> MediaMTX WebRTC :8889
  -> WebUI iframe / video embed
```

Lenh kiem tra nhanh tren Ubuntu sau khi start:

```bash
tail -n 80 /home/mustar/turtlebot/logs/camera_gateway_publisher.log
tail -n 80 /home/mustar/turtlebot/logs/camera_gateway.log
ss -ltn | grep -E ':(8080|8554|8889) '
```

Mong doi:

- `web_video_server` dang nghe `:8080`
- `mediamtx` dang nghe `:8554` va `:8889`
- log publisher khong con `Output file does not contain any stream`
- mo duoc `http://100.83.208.10:8889/camera_1`

```text
camera
  -> encoder
  -> WebRTC
  -> browser
```

### Phase B: tach hoan toan video va control

Control:

- `Browser -> WS -> FastAPI -> rosbridge`

Video:

- `camera -> WebRTC/MJPEG -> Browser`

Perception:

- `depth -> local scan/costmap/slam`

## Quy trinh van hanh duoc khuyen nghi

1. Khong dieu khien qua TeamViewer.
2. Chi dung TeamViewer/SSH de debug.
3. Dieu khien qua `http://localhost:8000` tren may operator.
4. Giu teleop toc do thap khi dieu khien qua Internet.
5. Giam preview FPS truoc khi giam perception quality.

## Xac nhan sau khi toi uu

Tren may operator:

```bash
curl http://127.0.0.1:8000/api/health
```

Tren robot:

```bash
rostopic list | grep '/camera_01/rgb'
rostopic list | grep '/camera_02/rgb'
nc -vz 127.0.0.1 9090
```

Neu muon xac nhan luong teleop van on:

```bash
rostopic echo /cmd_vel_mux/input/teleop
```

## Chot kien truc

Ban chot cho runtime hien tai:

- depth 2 camera cho `/scan` va mapping giu o robot;
- teleop qua WS giu nguyen;
- WebUI chi preview 1 camera duoc throttle;
- preview va perception duoc tach logic;
- binary frame preview la buoc van hanh hien tai truoc khi nang cap len WebRTC/H264.

# Backend

## Run

```bash
cd /Users/admin/Desktop/ROS/backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

## Run In Docker

Start backend container:

```bash
docker compose -f /Users/admin/Desktop/ROS/docker/compose.backend.yml up -d --build
```

Wrapper on the Mac side:

```bash
cd /Users/admin/Desktop/ROS
./start_mac_webui.sh start
```

Open:

```bash
http://localhost:8000
```

Stop:

```bash
docker compose -f /Users/admin/Desktop/ROS/docker/compose.backend.yml down
```

Wrapper:

```bash
cd /Users/admin/Desktop/ROS
./start_mac_webui.sh stop
```

## Endpoints

- `GET /`
- `GET /api/health`
- `POST /api/commands`
- `GET /api/status/latest`
- `GET /api/map/latest`
- `POST /api/map/save`
- `GET /api/navigation/state`
- `POST /api/navigation/initial-pose`
- `POST /api/navigation/go-to-pose`
- `POST /api/navigation/return-home`
- `GET /api/camera/latest`
- `GET /api/camera/topics`
- `POST /api/camera/slots/{slot}`
- `POST /api/stool-classifier/predict`
- `WS /api/camera/ws/camera`
- `WS /api/map/ws/map`

## Notes

- `stop_robot` is handled by a rule-based parser path before the LLM.
- ROS publishing targets `std_msgs/String` with topic routing by intent:
  - motion intents -> `/robot_task_cmd`
  - navigation intents -> `/navigation_cmd`
  - mission intents -> `/mission_cmd`
- Backend also subscribes to `/map` and exposes the latest occupancy grid at `/api/map/latest`.
- The backend can save the current occupancy grid snapshot to `.pgm` + `.yaml` via `/api/map/save`.
- The Web UI can now send map-driven navigation actions directly:
  - publish `/initialpose` through `POST /api/navigation/initial-pose`
  - queue `go_to_pose` through `POST /api/navigation/go-to-pose`
  - return to the saved Home pose through `POST /api/navigation/return-home`
- Navigation state for the Web UI map overlay is persisted in `data/navigation_state.json`.
- Backend also subscribes to `sensor_msgs/CompressedImage`, exposes the latest camera frame at `/api/camera/latest`, and streams frames to the Web UI over `WS /api/camera/ws/camera`.
- Camera topic selection is now dynamic from the Web UI; normal camera switching no longer requires editing `docker/compose.backend.yml` only to change the viewed feed.
- Stool classifier loads ResNet50 expert-label weights from `STOOL_MODEL_WEIGHTS_PATH`, defaulting to `models/resnet50_expert_labels_fold1_stage2.weights.h5`, and exposes image upload prediction at `POST /api/stool-classifier/predict`.
- Backend status subscription listens to:
  - `/robot_task_status`
  - `/navigation_status`
  - `/mission_status`
  - `/vision_status`
- Local run defaults to `http://localhost:11434` with model `qwen2.5:3b`.
- Docker run defaults to `http://host.docker.internal:11434` so the backend container can call Ollama running on the host.
- Map and camera subscriptions now recover lazily if the backend starts before ROS/rosbridge.

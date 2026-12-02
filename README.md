# ros

ROS operator control stack (FastAPI Web UI + rosbridge + robot runtime scripts).

## Quick Start

Copy `session.env.example` to `session.env` and configure `ROBOT_SSH_TARGET` and `ROSBRIDGE_HOST`:

```bash
cp session.env.example session.env
```

### Run without starting Ollama

Pass `START_OLLAMA=0` on the command line:

```bash
# Mac Web UI only (skip Ollama)
START_OLLAMA=0 ./start_mac_webui.sh start

# Full operator session (Ubuntu ROS + Mac Web UI, skip Ollama)
START_OLLAMA=0 ./start_operator_session.sh start

# Or start only the backend container directly
docker compose -f docker/compose.backend.yml up -d --build
```

Or set it persistently in `session.env`:

```env
START_OLLAMA=0
```

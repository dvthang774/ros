# Ollama Docker Setup

## Muc tieu

Chay Ollama trong Docker tren may Mac de backend co the goi API tai:

`http://localhost:11434`

## Tep cau hinh

- Compose file: `docker/compose.ollama.yml`

## Cach khoi dong

Tu root project:

```bash
docker compose -f docker/compose.ollama.yml up -d
```

## Kiem tra container

```bash
docker ps
curl http://localhost:11434/api/tags
```

Neu container da chay, `curl` se tra ve JSON.

## Pull model

Sau khi container da len:

```bash
docker exec -it ros-ollama ollama pull qwen2.5:7b
```

Co the thay bang model khac nhe hon neu can:

```bash
docker exec -it ros-ollama ollama pull qwen2.5:3b
```

## Test generate

```bash
docker exec -it ros-ollama ollama run qwen2.5:3b "Tra ve JSON voi truong intent=stop_robot"
```

Hoac goi qua HTTP API:

```bash
curl http://localhost:11434/api/generate \
  -d '{
    "model": "qwen2.5:3b",
    "prompt": "Tra ve JSON voi truong intent=stop_robot",
    "stream": false
  }'
```

## Dung container

```bash
docker compose -f docker/compose.ollama.yml down
```

## Luu y

- Tren Mac M3, Docker se chay Ollama trong Linux VM cua Docker Desktop, khong phai native macOS.
- Cach nay phu hop de dong bo moi truong va de test API.
- Neu uu tien toc do model toi da, Ollama native tren macOS thuong hieu qua hon Docker.

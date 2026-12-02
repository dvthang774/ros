#!/usr/bin/env bash
set -euo pipefail

CAMERA_PREVIEW_TRANSPORT="${CAMERA_PREVIEW_TRANSPORT:-mjpeg}"
CAMERA_MJPEG_CMD="${CAMERA_MJPEG_CMD:-}"
CAMERA_MJPEG_INPUT_DEVICE="${CAMERA_MJPEG_INPUT_DEVICE:-}"
CAMERA_MJPEG_INPUT_FORMAT="${CAMERA_MJPEG_INPUT_FORMAT:-mjpeg}"
CAMERA_MJPEG_INPUT_FPS="${CAMERA_MJPEG_INPUT_FPS:-10}"
CAMERA_MJPEG_INPUT_SIZE="${CAMERA_MJPEG_INPUT_SIZE:-640x480}"
CAMERA_MJPEG_OUTPUT_FPS="${CAMERA_MJPEG_OUTPUT_FPS:-10}"
CAMERA_MJPEG_OUTPUT_SIZE="${CAMERA_MJPEG_OUTPUT_SIZE:-320x240}"
CAMERA_MJPEG_QUALITY="${CAMERA_MJPEG_QUALITY:-7}"
CAMERA_MJPEG_HOST="${CAMERA_MJPEG_HOST:-0.0.0.0}"
CAMERA_MJPEG_PORT="${CAMERA_MJPEG_PORT:-8091}"
CAMERA_MJPEG_PATH="${CAMERA_MJPEG_PATH:-/camera_1.mjpg}"
CAMERA_HLS_HTTP_HOST="${CAMERA_HLS_HTTP_HOST:-0.0.0.0}"
CAMERA_HLS_HTTP_PORT="${CAMERA_HLS_HTTP_PORT:-8092}"
CAMERA_HLS_DIR="${CAMERA_HLS_DIR:-/tmp/camera_preview_hls}"
CAMERA_HLS_SEGMENT_TIME="${CAMERA_HLS_SEGMENT_TIME:-1}"
CAMERA_HLS_LIST_SIZE="${CAMERA_HLS_LIST_SIZE:-3}"

need_cmd() {
  local cmd="$1"
  if ! command -v "${cmd}" >/dev/null 2>&1; then
    echo "Missing required command: ${cmd}" >&2
    exit 1
  fi
}

need_cmd ffmpeg

if [[ -n "${CAMERA_MJPEG_CMD}" ]]; then
  exec bash -lc "${CAMERA_MJPEG_CMD}"
fi

if [[ -z "${CAMERA_MJPEG_INPUT_DEVICE}" ]]; then
  echo "CAMERA_MJPEG_INPUT_DEVICE is empty. Set CAMERA_MJPEG_CMD or CAMERA_MJPEG_INPUT_DEVICE." >&2
  exit 1
fi

if [[ "${CAMERA_PREVIEW_TRANSPORT}" == "hls" ]]; then
  need_cmd python3
  mkdir -p "${CAMERA_HLS_DIR}"
  rm -f "${CAMERA_HLS_DIR}"/*.m3u8 "${CAMERA_HLS_DIR}"/*.ts 2>/dev/null || true
  (
    cd "${CAMERA_HLS_DIR}"
    python3 -m http.server "${CAMERA_HLS_HTTP_PORT}" --bind "${CAMERA_HLS_HTTP_HOST}" >/tmp/camera_hls_http.log 2>&1
  ) &
  HTTP_SERVER_PID=$!
  trap 'kill ${HTTP_SERVER_PID} 2>/dev/null || true' EXIT

  exec ffmpeg \
    -f v4l2 \
    -input_format "${CAMERA_MJPEG_INPUT_FORMAT}" \
    -framerate "${CAMERA_MJPEG_INPUT_FPS}" \
    -video_size "${CAMERA_MJPEG_INPUT_SIZE}" \
    -i "${CAMERA_MJPEG_INPUT_DEVICE}" \
    -vf "fps=${CAMERA_MJPEG_OUTPUT_FPS},scale=${CAMERA_MJPEG_OUTPUT_SIZE/:/x}" \
    -an \
    -c:v libx264 \
    -preset ultrafast \
    -tune zerolatency \
    -pix_fmt yuv420p \
    -g 20 \
    -sc_threshold 0 \
    -f hls \
    -hls_time "${CAMERA_HLS_SEGMENT_TIME}" \
    -hls_list_size "${CAMERA_HLS_LIST_SIZE}" \
    -hls_flags delete_segments+append_list+omit_endlist+independent_segments \
    -hls_segment_filename "${CAMERA_HLS_DIR}/segment_%05d.ts" \
    "${CAMERA_HLS_DIR}/index.m3u8"
fi

exec ffmpeg \
  -f v4l2 \
  -input_format "${CAMERA_MJPEG_INPUT_FORMAT}" \
  -framerate "${CAMERA_MJPEG_INPUT_FPS}" \
  -video_size "${CAMERA_MJPEG_INPUT_SIZE}" \
  -i "${CAMERA_MJPEG_INPUT_DEVICE}" \
  -vf "fps=${CAMERA_MJPEG_OUTPUT_FPS},scale=${CAMERA_MJPEG_OUTPUT_SIZE/:/x}" \
  -q:v "${CAMERA_MJPEG_QUALITY}" \
  -f mpjpeg \
  -listen 1 \
  "http://${CAMERA_MJPEG_HOST}:${CAMERA_MJPEG_PORT}${CAMERA_MJPEG_PATH}"

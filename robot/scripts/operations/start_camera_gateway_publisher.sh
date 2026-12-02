#!/usr/bin/env bash
set -euo pipefail

CAMERA_GATEWAY_PUBLISH_CMD="${CAMERA_GATEWAY_PUBLISH_CMD:-}"
FFMPEG_BIN="${FFMPEG_BIN:-ffmpeg}"
START_WEB_VIDEO_SERVER="${START_WEB_VIDEO_SERVER:-0}"
WEB_VIDEO_SERVER_PORT="${WEB_VIDEO_SERVER_PORT:-8080}"
CAMERA_GATEWAY_SOURCE_URL="${CAMERA_GATEWAY_SOURCE_URL:-}"
CAMERA_GATEWAY_ROS_COMPRESSED_TOPIC="${CAMERA_GATEWAY_ROS_COMPRESSED_TOPIC:-}"
CAMERA_GATEWAY_ROS_COMPRESSED_BRIDGE_SCRIPT="${CAMERA_GATEWAY_ROS_COMPRESSED_BRIDGE_SCRIPT:-${HOME}/robot/scripts/operations/ros_compressed_to_rtsp.py}"
ROS_PYTHON_BIN="${ROS_PYTHON_BIN:-/usr/bin/python}"
CAMERA_GATEWAY_SOURCE_FORMAT="${CAMERA_GATEWAY_SOURCE_FORMAT:-auto}"
CAMERA_GATEWAY_ROS_TOPIC="${CAMERA_GATEWAY_ROS_TOPIC:-/camera_01/rgb/image_raw}"
CAMERA_GATEWAY_ROS_TYPE="${CAMERA_GATEWAY_ROS_TYPE:-ros_compressed}"
CAMERA_GATEWAY_PROBE_SIZE="${CAMERA_GATEWAY_PROBE_SIZE:-10000000}"
CAMERA_GATEWAY_ANALYZE_DURATION="${CAMERA_GATEWAY_ANALYZE_DURATION:-5000000}"
CAMERA_GATEWAY_READ_WRITE_TIMEOUT_US="${CAMERA_GATEWAY_READ_WRITE_TIMEOUT_US:-10000000}"
CAMERA_GATEWAY_HTTP_RECONNECT="${CAMERA_GATEWAY_HTTP_RECONNECT:-1}"
CAMERA_GATEWAY_INPUT_FRAMERATE="${CAMERA_GATEWAY_INPUT_FRAMERATE:-}"
CAMERA_GATEWAY_SOURCE_WAIT_SECONDS="${CAMERA_GATEWAY_SOURCE_WAIT_SECONDS:-30}"
CAMERA_GATEWAY_OUTPUT_FPS="${CAMERA_GATEWAY_OUTPUT_FPS:-12}"
CAMERA_GATEWAY_OUTPUT_SIZE="${CAMERA_GATEWAY_OUTPUT_SIZE:-480x360}"
CAMERA_GATEWAY_X264_PRESET="${CAMERA_GATEWAY_X264_PRESET:-ultrafast}"
CAMERA_GATEWAY_X264_TUNE="${CAMERA_GATEWAY_X264_TUNE:-zerolatency}"
CAMERA_GATEWAY_X264_GOP="${CAMERA_GATEWAY_X264_GOP:-12}"
CAMERA_GATEWAY_X264_CRF="${CAMERA_GATEWAY_X264_CRF:-28}"
CAMERA_GATEWAY_X264_MAXRATE="${CAMERA_GATEWAY_X264_MAXRATE:-1500k}"
CAMERA_GATEWAY_X264_BUFSIZE="${CAMERA_GATEWAY_X264_BUFSIZE:-1500k}"
CAMERA_MJPEG_INPUT_DEVICE="${CAMERA_MJPEG_INPUT_DEVICE:-}"
CAMERA_MJPEG_INPUT_FORMAT="${CAMERA_MJPEG_INPUT_FORMAT:-mjpeg}"
CAMERA_MJPEG_INPUT_FPS="${CAMERA_MJPEG_INPUT_FPS:-10}"
CAMERA_MJPEG_INPUT_SIZE="${CAMERA_MJPEG_INPUT_SIZE:-640x480}"
CAMERA_MJPEG_OUTPUT_FPS="${CAMERA_MJPEG_OUTPUT_FPS:-10}"
CAMERA_MJPEG_OUTPUT_SIZE="${CAMERA_MJPEG_OUTPUT_SIZE:-320x240}"
MEDIAMTX_STREAM_PATH="${MEDIAMTX_STREAM_PATH:-camera_1}"
MEDIAMTX_RTSP_PUBLISH_HOST="${MEDIAMTX_RTSP_PUBLISH_HOST:-127.0.0.1}"
MEDIAMTX_RTSP_PUBLISH_PORT="${MEDIAMTX_RTSP_PUBLISH_PORT:-8554}"

need_cmd() {
  local cmd="$1"
  if ! command -v "${cmd}" >/dev/null 2>&1; then
    echo "Missing required command: ${cmd}" >&2
    exit 1
  fi
}

if [[ "${FFMPEG_BIN}" == */* ]]; then
  if [[ ! -x "${FFMPEG_BIN}" ]]; then
    echo "FFmpeg binary not found or not executable: ${FFMPEG_BIN}" >&2
    exit 1
  fi
else
  need_cmd "${FFMPEG_BIN}"
fi

resolve_source_format() {
  if [[ "${CAMERA_GATEWAY_SOURCE_FORMAT}" != "auto" ]]; then
    printf '%s\n' "${CAMERA_GATEWAY_SOURCE_FORMAT}"
    return 0
  fi

  if [[ "${CAMERA_GATEWAY_SOURCE_URL}" == http://* || "${CAMERA_GATEWAY_SOURCE_URL}" == https://* ]]; then
    printf '%s\n' "mpjpeg"
    return 0
  fi

  printf '%s\n' "mjpeg"
}

wait_for_http_source() {
  local url="$1"
  local timeout_seconds="$2"
  local host_port=""
  local host=""
  local port=""
  local waited=0

  if [[ "${url}" =~ ^https?://([^/]+) ]]; then
    host_port="${BASH_REMATCH[1]}"
  else
    return 0
  fi

  if [[ "${host_port}" == *:* ]]; then
    host="${host_port%%:*}"
    port="${host_port##*:}"
  else
    host="${host_port}"
    port="80"
  fi

  echo "Waiting for camera gateway source ${host}:${port} for up to ${timeout_seconds}s"
  while (( waited < timeout_seconds )); do
    if (echo >"/dev/tcp/${host}/${port}") >/dev/null 2>&1; then
      return 0
    fi
    sleep 1
    waited=$((waited + 1))
  done

  echo "Timed out waiting for camera gateway source ${host}:${port}" >&2
  return 1
}

build_video_filter() {
  if [[ -z "${CAMERA_GATEWAY_OUTPUT_FPS}" && -z "${CAMERA_GATEWAY_OUTPUT_SIZE}" ]]; then
    return 0
  fi

  local filters=()
  if [[ -n "${CAMERA_GATEWAY_OUTPUT_FPS}" ]]; then
    filters+=("fps=${CAMERA_GATEWAY_OUTPUT_FPS}")
  fi
  if [[ -n "${CAMERA_GATEWAY_OUTPUT_SIZE}" ]]; then
    filters+=("scale=${CAMERA_GATEWAY_OUTPUT_SIZE}:flags=fast_bilinear")
  fi

  local joined="${filters[*]}"
  printf '%s\n' "${joined// /,}"
}

if [[ -n "${CAMERA_GATEWAY_PUBLISH_CMD}" ]]; then
  echo "Camera gateway publisher mode: custom command"
  exec bash -lc "${CAMERA_GATEWAY_PUBLISH_CMD}"
fi

if [[ -n "${CAMERA_GATEWAY_ROS_COMPRESSED_TOPIC}" ]]; then
  if [[ ! -f "${CAMERA_GATEWAY_ROS_COMPRESSED_BRIDGE_SCRIPT}" ]]; then
    echo "Camera gateway ros_compressed bridge script not found: ${CAMERA_GATEWAY_ROS_COMPRESSED_BRIDGE_SCRIPT}" >&2
    exit 1
  fi
  if [[ ! -x "${ROS_PYTHON_BIN}" ]]; then
    echo "ROS Python binary not found or not executable: ${ROS_PYTHON_BIN}" >&2
    exit 1
  fi
  echo "Camera gateway publisher mode: ros_compressed_topic"
  echo "Camera gateway source topic: ${CAMERA_GATEWAY_ROS_COMPRESSED_TOPIC}"
  exec "${ROS_PYTHON_BIN}" "${CAMERA_GATEWAY_ROS_COMPRESSED_BRIDGE_SCRIPT}"
fi

if [[ -z "${CAMERA_GATEWAY_SOURCE_URL}" && "${START_WEB_VIDEO_SERVER}" == "1" ]]; then
  CAMERA_GATEWAY_SOURCE_URL="http://127.0.0.1:${WEB_VIDEO_SERVER_PORT}/stream?topic=${CAMERA_GATEWAY_ROS_TOPIC}&type=${CAMERA_GATEWAY_ROS_TYPE}"
fi

if [[ -n "${CAMERA_GATEWAY_SOURCE_URL}" ]]; then
  source_format="$(resolve_source_format)"
  video_filter="$(build_video_filter)"
  wait_for_http_source "${CAMERA_GATEWAY_SOURCE_URL}" "${CAMERA_GATEWAY_SOURCE_WAIT_SECONDS}"
  ffmpeg_args=(
    -hide_banner
    -loglevel warning
    -rw_timeout "${CAMERA_GATEWAY_READ_WRITE_TIMEOUT_US}"
    -probesize "${CAMERA_GATEWAY_PROBE_SIZE}"
    -analyzeduration "${CAMERA_GATEWAY_ANALYZE_DURATION}"
    -fflags nobuffer
    -flags low_delay
    -use_wallclock_as_timestamps 1
    -reconnect "${CAMERA_GATEWAY_HTTP_RECONNECT}"
    -reconnect_streamed "${CAMERA_GATEWAY_HTTP_RECONNECT}"
    -reconnect_on_network_error "${CAMERA_GATEWAY_HTTP_RECONNECT}"
    -reconnect_on_http_error 4xx,5xx
    -thread_queue_size 512
    -f "${source_format}"
  )
  if [[ -n "${CAMERA_GATEWAY_INPUT_FRAMERATE}" ]]; then
    ffmpeg_args+=(-framerate "${CAMERA_GATEWAY_INPUT_FRAMERATE}")
  fi
  ffmpeg_args+=(-i "${CAMERA_GATEWAY_SOURCE_URL}")
  if [[ -n "${video_filter}" ]]; then
    ffmpeg_args+=(-vf "${video_filter}")
  fi
  ffmpeg_args+=(
    -an
    -map 0:v:0
    -c:v libx264
    -preset "${CAMERA_GATEWAY_X264_PRESET}"
    -tune "${CAMERA_GATEWAY_X264_TUNE}"
    -pix_fmt yuv420p
    -g "${CAMERA_GATEWAY_X264_GOP}"
    -crf "${CAMERA_GATEWAY_X264_CRF}"
    -maxrate "${CAMERA_GATEWAY_X264_MAXRATE}"
    -bufsize "${CAMERA_GATEWAY_X264_BUFSIZE}"
    -sc_threshold 0
    -rtsp_transport tcp
    -f rtsp
    "rtsp://${MEDIAMTX_RTSP_PUBLISH_HOST}:${MEDIAMTX_RTSP_PUBLISH_PORT}/${MEDIAMTX_STREAM_PATH}"
  )
  echo "Camera gateway publisher mode: web_video_server"
  echo "Camera gateway source: ${CAMERA_GATEWAY_SOURCE_URL}"
  echo "Camera gateway source format: ${source_format}"
  echo "Camera gateway source wait seconds: ${CAMERA_GATEWAY_SOURCE_WAIT_SECONDS}"
  echo "Camera gateway probe size: ${CAMERA_GATEWAY_PROBE_SIZE}"
  echo "Camera gateway analyze duration: ${CAMERA_GATEWAY_ANALYZE_DURATION}"
  echo "Camera gateway output fps: ${CAMERA_GATEWAY_OUTPUT_FPS}"
  echo "Camera gateway output size: ${CAMERA_GATEWAY_OUTPUT_SIZE}"
  exec "${FFMPEG_BIN}" "${ffmpeg_args[@]}"
fi

if [[ -z "${CAMERA_MJPEG_INPUT_DEVICE}" ]]; then
  echo "CAMERA_MJPEG_INPUT_DEVICE is empty. Set CAMERA_GATEWAY_SOURCE_URL, enable START_WEB_VIDEO_SERVER, or provide CAMERA_MJPEG_INPUT_DEVICE." >&2
  exit 1
fi

echo "Camera gateway publisher mode: v4l2"
echo "Camera gateway source device: ${CAMERA_MJPEG_INPUT_DEVICE}"
video_filter="$(build_video_filter)"
ffmpeg_args=(
  -f v4l2
  -input_format "${CAMERA_MJPEG_INPUT_FORMAT}"
  -framerate "${CAMERA_MJPEG_INPUT_FPS}"
  -video_size "${CAMERA_MJPEG_INPUT_SIZE}"
  -i "${CAMERA_MJPEG_INPUT_DEVICE}"
)
if [[ -n "${video_filter}" ]]; then
  ffmpeg_args+=(-vf "${video_filter}")
fi
ffmpeg_args+=(
  -an
  -c:v libx264
  -preset "${CAMERA_GATEWAY_X264_PRESET}"
  -tune "${CAMERA_GATEWAY_X264_TUNE}"
  -pix_fmt yuv420p
  -g "${CAMERA_GATEWAY_X264_GOP}"
  -crf "${CAMERA_GATEWAY_X264_CRF}"
  -maxrate "${CAMERA_GATEWAY_X264_MAXRATE}"
  -bufsize "${CAMERA_GATEWAY_X264_BUFSIZE}"
  -sc_threshold 0
  -rtsp_transport tcp
  -f rtsp
  "rtsp://${MEDIAMTX_RTSP_PUBLISH_HOST}:${MEDIAMTX_RTSP_PUBLISH_PORT}/${MEDIAMTX_STREAM_PATH}"
)
exec "${FFMPEG_BIN}" "${ffmpeg_args[@]}"

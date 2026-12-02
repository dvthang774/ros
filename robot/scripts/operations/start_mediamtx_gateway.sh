#!/usr/bin/env bash
set -euo pipefail

MEDIAMTX_BIN="${MEDIAMTX_BIN:-${HOME}/bin/mediamtx}"
MEDIAMTX_CONFIG_PATH="${MEDIAMTX_CONFIG_PATH:-${HOME}/robot/runtime/mediamtx.yml}"
MEDIAMTX_RTSP_ADDRESS="${MEDIAMTX_RTSP_ADDRESS:-:8554}"
MEDIAMTX_WEBRTC_ADDRESS="${MEDIAMTX_WEBRTC_ADDRESS:-:8889}"
MEDIAMTX_WEBRTC_UDP_ADDRESS="${MEDIAMTX_WEBRTC_UDP_ADDRESS:-:8189}"
MEDIAMTX_WEBRTC_TCP_ADDRESS="${MEDIAMTX_WEBRTC_TCP_ADDRESS:-}"
MEDIAMTX_WEBRTC_ADDITIONAL_HOSTS="${MEDIAMTX_WEBRTC_ADDITIONAL_HOSTS:-}"
MEDIAMTX_STREAM_PATH="${MEDIAMTX_STREAM_PATH:-camera_1}"

if [[ ! -x "${MEDIAMTX_BIN}" ]]; then
  echo "MediaMTX binary not found or not executable: ${MEDIAMTX_BIN}" >&2
  exit 1
fi

mkdir -p "$(dirname "${MEDIAMTX_CONFIG_PATH}")"

additional_hosts_yaml="[]"
if [[ -n "${MEDIAMTX_WEBRTC_ADDITIONAL_HOSTS}" ]]; then
  additional_hosts_yaml="[\"${MEDIAMTX_WEBRTC_ADDITIONAL_HOSTS}\"]"
fi

cat > "${MEDIAMTX_CONFIG_PATH}" <<EOF
logLevel: info
rtsp: true
rtspAddress: ${MEDIAMTX_RTSP_ADDRESS}
webrtc: true
webrtcAddress: ${MEDIAMTX_WEBRTC_ADDRESS}
webrtcLocalUDPAddress: ${MEDIAMTX_WEBRTC_UDP_ADDRESS}
webrtcLocalTCPAddress: ${MEDIAMTX_WEBRTC_TCP_ADDRESS}
webrtcAdditionalHosts: ${additional_hosts_yaml}
paths:
  ${MEDIAMTX_STREAM_PATH}:
    source: publisher
EOF

exec "${MEDIAMTX_BIN}" "${MEDIAMTX_CONFIG_PATH}"

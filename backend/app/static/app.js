const form = document.getElementById("command-form");
const tabButtons = Array.from(document.querySelectorAll("[data-tab-target]"));
const tabPanels = Array.from(document.querySelectorAll("[data-tab-panel]"));
const textInput = document.getElementById("command-text");
const sendButton = document.getElementById("send-button");
const voiceButton = document.getElementById("voice-button");
const stopButton = document.getElementById("stop-button");
const armBadge = document.getElementById("arm-badge");
const armStatus = document.getElementById("arm-status");
const armStowButton = document.getElementById("arm-stow-button");
const armReadyButton = document.getElementById("arm-ready-button");
const armHoldButton = document.getElementById("arm-hold-button");
const armOpenButton = document.getElementById("arm-open-button");
const armCloseButton = document.getElementById("arm-close-button");
const followBadge = document.getElementById("follow-badge");
const followTargetObjectInput = document.getElementById("follow-target-object");
const followTargetColorInput = document.getElementById("follow-target-color");
const followDistanceInput = document.getElementById("follow-distance");
const followLinearSpeedInput = document.getElementById("follow-linear-speed");
const followAngularSpeedInput = document.getElementById("follow-angular-speed");
const followTimeoutInput = document.getElementById("follow-timeout");
const followStartButton = document.getElementById("follow-start-button");
const followStopButton = document.getElementById("follow-stop-button");
const followJson = document.getElementById("follow-json");
const runtimeBadge = document.getElementById("runtime-badge");
const runtimeJson = document.getElementById("runtime-json");
const runtimeButtons = Array.from(document.querySelectorAll("[data-runtime-action]"));
const runtimeFeatures = ["camera", "depth_scan", "mapping", "follow", "navigation"];
const parsedJson = document.getElementById("parsed-json");
const statusJson = document.getElementById("status-json");
const errorBanner = document.getElementById("error-banner");
const voiceBanner = document.getElementById("voice-banner");
const connectionBadge = document.getElementById("connection-badge");
const mapCanvas = document.getElementById("map-canvas");
const mapMeta = document.getElementById("map-meta");
const mapJson = document.getElementById("map-json");
const mapNameInput = document.getElementById("map-name-input");
const saveMapButton = document.getElementById("save-map-button");
const mapSaveStatus = document.getElementById("map-save-status");
const setInitialPoseButton = document.getElementById("set-initial-pose-button");
const goToPoseButton = document.getElementById("go-to-pose-button");
const setHomeCheckbox = document.getElementById("set-home-checkbox");
const returnHomeButton = document.getElementById("return-home-button");
const navigationModeBadge = document.getElementById("navigation-mode-badge");
const navigationStatus = document.getElementById("navigation-status");
const navigationJson = document.getElementById("navigation-json");
const mapContext = mapCanvas.getContext("2d");
const refreshCameraTopicsButton = document.getElementById("refresh-camera-topics");
const armJointBadge = document.getElementById("arm-joint-badge");
const armJointSendButton = document.getElementById("arm-joint-send-button");
const armJointSaveButton = document.getElementById("arm-joint-save-button");
const armJointRestoreButton = document.getElementById("arm-joint-restore-button");
const armJointStowButton = document.getElementById("arm-joint-stow-button");
const armJointReturnStowButton = document.getElementById("arm-joint-return-stow-button");
const armJointStatus = document.getElementById("arm-joint-status");
const armJointNames = ["waist", "shoulder", "elbow", "wrist", "hand"];
const armJointInputs = Object.fromEntries(armJointNames.map((name) => [name, document.getElementById(`arm-joint-${name}`)]));
const armJointOutputs = Object.fromEntries(armJointNames.map((name) => [name, document.getElementById(`arm-joint-value-${name}`)]));
const ARM_SAVED_POSE_STORAGE_KEY = "jupiter-arm-saved-pose";
const bodyData = document.body;
const cameraPreviewTransport = ((bodyData.dataset.cameraPreviewTransport || bodyData.getAttribute("data-camera-preview-transport")) || "mjpeg").toLowerCase();
const cameraMjpegUrls = {
  camera_1: bodyData.getAttribute("data-camera-1-mjpeg-url") || "",
  camera_2: bodyData.getAttribute("data-camera-2-mjpeg-url") || "",
};
const cameraWebrtcEmbedUrls = {
  camera_1: bodyData.getAttribute("data-camera-1-webrtc-embed-url") || "",
  camera_2: bodyData.getAttribute("data-camera-2-webrtc-embed-url") || "",
};
const cameraExternalPlayerUrls = {
  camera_1: bodyData.getAttribute("data-camera-1-external-player-url") || "",
  camera_2: bodyData.getAttribute("data-camera-2-external-player-url") || "",
};
const cameraPreviewMaxFps = Number.parseFloat(bodyData.dataset.cameraPreviewMaxFps || bodyData.getAttribute("data-camera-preview-max-fps") || "8") || 8;
const cameraPreviewPollSeconds = Number.parseFloat(bodyData.dataset.cameraPreviewPollSeconds || bodyData.getAttribute("data-camera-preview-poll-seconds") || "10") || 10;
const cameraSlots = {
  camera_1: {
    meta: document.getElementById("camera-meta-camera_1"),
    frame: document.getElementById("camera-frame-camera_1"),
    video: document.getElementById("camera-video-camera_1"),
    embed: document.getElementById("camera-embed-camera_1"),
    gestureOverlay: document.getElementById("camera-gesture-overlay-camera_1"),
    gestureLabel: document.getElementById("camera-gesture-label-camera_1"),
    json: document.getElementById("camera-json-camera_1"),
    input: document.getElementById("camera-topic-camera_1"),
    apply: document.getElementById("camera-apply-camera_1"),
    external: document.getElementById("camera-open-external-camera_1"),
  },
};
const teleopBadge = document.getElementById("teleop-badge");
const teleopStateLabel = document.getElementById("teleop-state-label");
const teleopPanel = document.getElementById("teleop-panel");
const gestureToggleButton = document.getElementById("gesture-toggle-button");
const gestureBehaviorSelect = document.getElementById("gesture-behavior-select");
const gestureBadge = document.getElementById("gesture-badge");
const gestureDetected = document.getElementById("gesture-detected");
const gestureStable = document.getElementById("gesture-stable");
const gestureConfidence = document.getElementById("gesture-confidence");
const gestureRoi = document.getElementById("gesture-roi");
const gestureMode = document.getElementById("gesture-mode");
const controlModeBadge = document.getElementById("control-mode-badge");
const gestureVideo = document.getElementById("gesture-webcam");
const gestureCanvas = document.getElementById("gesture-canvas");
const gestureContext = gestureCanvas.getContext("2d");
// MediaPipe receives the same mirrored frame as test_camera.py.
const gestureInputCanvas = document.createElement("canvas");
const gestureInputContext = gestureInputCanvas.getContext("2d");
const teleopButtons = {
  forward: document.getElementById("teleop-up"),
  left: document.getElementById("teleop-left"),
  stop: document.getElementById("teleop-stop"),
  right: document.getElementById("teleop-right"),
  backward: document.getElementById("teleop-down"),
};
const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
let recognition = null;
let isListening = false;
let latestMapRevision = "";
let latestMapSnapshot = null;
let latestNavigationState = null;
let latestFollowState = null;
let followActionInFlight = false;
let runtimeActionInFlight = false;
let mapViewport = null;
let navigationMode = null;
let mapPointerInteraction = null;
const latestCameraRevisions = {
  camera_1: "",
};
let mapSocket = null;
let teleopSocket = null;
let teleopTimer = null;
let teleopReconnectTimer = null;
let gestureLandmarker = null;
let drawingUtils = null;
let gestureVisionModule = null;
let gestureOnnxRuntime = null;
let gestureClassifierSession = null;
let gestureClassifierLabels = [];
let gestureClassifierInputName = "images";
let gestureClassifierOutputName = "output0";
let gestureSkeletonCanvas = null;
let gestureSkeletonContext = null;
let gestureCameraStream = null;
let gestureAnimationFrame = null;
let gestureRunning = false;
let gestureLastVideoTime = -1;
let gestureLastLabel = "none";
let gestureStableFrames = 0;
let gestureCooldownUntil = 0;
let gestureLastTeleopSentAt = 0;
let latestControlMode = null;
let latestGestureRuntimeStatus = null;
let activeTabName = "command";
let activeOperationsTabName = "follow";
let cameraPreviewReleaseTimer = null;
let cameraPreviewReleased = false;
const pressedKeys = new Set();
const keyboardTeleopState = {
  linear_x: 0.0,
  angular_z: 0.0,
};
const gestureTeleopState = {
  linear_x: 0.0,
  angular_z: 0.0,
};
const GESTURE_STABLE_FRAMES_REQUIRED = 12;
const GESTURE_COOLDOWN_MS = 1800;
const GESTURE_TELEOP_SEND_MS = 100;
const GESTURE_TELEOP_DEADBAND = 0.12;
const GESTURE_TELEOP_MAX_LINEAR = 0.18;
const GESTURE_TELEOP_MAX_ANGULAR = 1.0;
const GESTURE_LABEL_CONFIDENCE_MIN = 0.55;
const GESTURE_TURN_CONFIDENCE_MIN = 0.65;
const KEYBOARD_TELEOP_SEND_MS = 50;
const POLL_INTERVALS = {
  status: 5000,
  controlMode: 2000,
  navigation: 5000,
  follow: 5000,
  map: 15000,
  health: 10000,
  camera: Math.max(cameraPreviewPollSeconds * 1000, 15000),
  gestureRuntime: 250,
};
const HIDDEN_POLL_MULTIPLIER = 6;
const CAMERA_PREVIEW_RELEASE_MS = 90 * 1000;
const pollTimers = new Set();
const GESTURE_ROI = {
  x: 0.22,
  y: 0.16,
  width: 0.56,
  height: 0.68,
};
const GESTURE_HAND_MODEL_URL = "https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/latest/hand_landmarker.task";
const GESTURE_WASM_ROOT = "https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@latest/wasm";
const GESTURE_ONNX_RUNTIME_URL = "https://cdn.jsdelivr.net/npm/onnxruntime-web@1.20.1/dist/ort.min.mjs";
const GESTURE_ONNX_WASM_ROOT = "https://cdn.jsdelivr.net/npm/onnxruntime-web@1.20.1/dist/";
const GESTURE_MODEL_MANIFEST_URL = "/api/gesture-model";
const GESTURE_CLASSIFIER_SIZE = 224;
const markerPalette = {
  initial: "#176b5a",
  home: "#2957a4",
  goal: "#b7352d",
  preview: "#b77421",
};

function pretty(value) {
  return JSON.stringify(value, null, 2);
}

function readArmJointValues() {
  return Object.fromEntries(armJointNames.map((name) => [name, Number(armJointInputs[name].value)]));
}

function setArmJointValues(values) {
  for (const name of armJointNames) {
    if (values[name] === undefined) continue;
    armJointInputs[name].value = values[name];
    armJointOutputs[name].value = Number(values[name]).toFixed(2);
  }
}

function getSavedArmPose() {
  try {
    const saved = JSON.parse(window.localStorage.getItem(ARM_SAVED_POSE_STORAGE_KEY) || "null");
    if (saved && armJointNames.every((name) => Number.isFinite(Number(saved[name])))) return saved;
  } catch (error) {
    console.warn("Could not read saved arm pose", error);
  }
  return null;
}

function saveCurrentArmPose() {
  const pose = readArmJointValues();
  window.localStorage.setItem(ARM_SAVED_POSE_STORAGE_KEY, JSON.stringify(pose));
  armJointBadge.textContent = "Pose saved";
  armJointStatus.textContent = "Da nho pose hien tai tren trinh duyet.";
  return pose;
}

async function sendArmJointGoal() {
  armJointSendButton.disabled = true;
  armJointBadge.textContent = "Sending...";
  armJointStatus.textContent = "Dang gui joint goal...";
  try {
    const response = await fetch("/api/arm/joint-goal", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ joint_values: readArmJointValues(), source: "web-ui-arm-slider" }),
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || "Khong gui duoc joint goal");
    armJointBadge.textContent = "Sent";
    armJointStatus.textContent = "Da gui 5 joint toi manipulation_adapter.";
    statusJson.textContent = pretty(data);
  } catch (error) {
    armJointBadge.textContent = "Error";
    armJointStatus.textContent = error.message || "Khong gui duoc joint goal";
    setError(error.message || "Khong gui duoc joint goal");
  } finally {
    armJointSendButton.disabled = false;
  }
}

async function restoreSavedArmPose() {
  const savedPose = getSavedArmPose();
  if (!savedPose) {
    armJointStatus.textContent = "Chua co pose da luu. Hay bam Remember Current truoc.";
    armJointBadge.textContent = "No saved pose";
    return;
  }
  setArmJointValues(savedPose);
  await sendArmJointGoal();
  armJointStatus.textContent = "Da gui lenh quay ve pose da luu.";
}

function isPageVisible() {
  return document.visibilityState !== "hidden";
}

function shouldStreamCameraPreview() {
  // Camera is a shared monitor: keep it live while either tab group is visible.
  return isPageVisible();
}

function composeControlTabs() {
  const placements = [
    ["arm-tab-content", [document.querySelector(".arm-panel"), document.querySelector(".arm-slider-panel")]],
    ["follow-tab-content", [document.querySelector(".follow-panel")]],
    ["runtime-tab-content", [document.querySelector(".runtime-panel")]],
    ["map-tab-content", [document.querySelector(".map-panel")]],
  ];
  placements.forEach(([targetId, elements]) => {
    const target = document.getElementById(targetId);
    elements.filter(Boolean).forEach((element) => target?.appendChild(element));
  });
}

function schedulePoll(callback, intervalMs, options = {}) {
  const hiddenIntervalMs = options.hiddenIntervalMs || intervalMs * HIDDEN_POLL_MULTIPLIER;
  const shouldRun = options.shouldRun || (() => true);
  let timerId = null;

  const run = async () => {
    const visible = isPageVisible();
    const nextDelay = visible ? intervalMs : hiddenIntervalMs;
    if (timerId !== null) {
      pollTimers.delete(timerId);
    }
    try {
      if ((visible || options.runWhenHidden) && shouldRun()) {
        await callback();
      }
    } finally {
      timerId = window.setTimeout(run, nextDelay);
      pollTimers.add(timerId);
    }
  };

  timerId = window.setTimeout(run, intervalMs);
  pollTimers.add(timerId);
  return () => {
    if (timerId !== null) {
      window.clearTimeout(timerId);
      pollTimers.delete(timerId);
      timerId = null;
    }
  };
}

function clearPollTimers() {
  for (const timerId of pollTimers) {
    window.clearTimeout(timerId);
  }
  pollTimers.clear();
}

function activateTab(tabName) {
  const selectedButton = tabButtons.find((button) => button.dataset.tabTarget === tabName);
  const group = selectedButton?.dataset.tabGroup || "control";
  if (group === "operations") {
    activeOperationsTabName = tabName;
  } else {
    activeTabName = tabName;
  }
  for (const button of tabButtons) {
    if ((button.dataset.tabGroup || "control") !== group) continue;
    const isActive = button.dataset.tabTarget === tabName;
    button.classList.toggle("active", isActive);
    button.setAttribute("aria-selected", String(isActive));
  }

  for (const panel of tabPanels) {
    if ((panel.dataset.tabGroup || "control") !== group) continue;
    const isActive = panel.dataset.tabPanel === tabName;
    panel.classList.toggle("active", isActive);
    panel.hidden = !isActive;
  }

  if (group === "control" && tabName === "teleop") {
    textInput?.blur();
    connectTeleopWebSocket();
    window.setTimeout(() => {
      teleopPanel?.focus();
    }, 0);
    resumeCameraPreview();
  } else if (group === "control") {
    resetTeleopState();
  }

  if (group === "operations" && tabName === "perception") {
    connectMapWebSocket();
    fetchLatestMap();
    resumeCameraPreview();
  } else if (group === "operations") {
    disconnectMapWebSocket();
    if (shouldStreamCameraPreview()) {
      resumeCameraPreview();
    } else {
      disconnectCameraPreviews("Camera preview paused outside active operator tabs.");
    }
  }
}

function isTypingTarget(target) {
  if (!(target instanceof HTMLElement)) {
    return false;
  }
  if (target === textInput) {
    return true;
  }
  const tag = target.tagName.toLowerCase();
  return tag === "input" || tag === "textarea" || target.isContentEditable;
}

function setError(message) {
  if (!message) {
    errorBanner.classList.add("hidden");
    errorBanner.textContent = "";
    return;
  }

  errorBanner.textContent = message;
  errorBanner.classList.remove("hidden");
}

function setVoiceMessage(message) {
  if (!message) {
    voiceBanner.classList.add("hidden");
    voiceBanner.textContent = "";
    return;
  }

  voiceBanner.textContent = message;
  voiceBanner.classList.remove("hidden");
}

function setMapSaveStatus(message, tone = "") {
  mapSaveStatus.textContent = message;
  mapSaveStatus.classList.remove("success", "error");
  if (tone) {
    mapSaveStatus.classList.add(tone);
  }
}

function setNavigationStatus(message, tone = "") {
  navigationStatus.textContent = message;
  navigationStatus.classList.remove("success", "error");
  if (tone) {
    navigationStatus.classList.add(tone);
  }
}

function setNavigationMode(mode) {
  navigationMode = mode;
  const label = mode === "initial" ? "Mode: set initial pose" : mode === "goal" ? "Mode: go to pose" : "Mode: idle";
  navigationModeBadge.textContent = label;
  setInitialPoseButton.classList.toggle("active", mode === "initial");
  goToPoseButton.classList.toggle("active", mode === "goal");
}

function renderFollowState(snapshot) {
  latestFollowState = snapshot || null;
  followJson.textContent = pretty(
    snapshot || {
      message: "Follow state unavailable",
    },
  );
  if (!snapshot) {
    followBadge.textContent = "Follow unavailable";
    followBadge.classList.add("warn");
    followStartButton.disabled = false;
    followStopButton.disabled = true;
    return;
  }
  const active = Boolean(snapshot.active);
  followBadge.textContent = active
    ? `Following ${snapshot.target_object || "target"}`
    : "Follow idle";
  followBadge.classList.toggle("warn", !active);
  if (!followActionInFlight) {
    followStartButton.disabled = active;
    followStopButton.disabled = !active;
  }
}

function normalizeAngle(angle) {
  return Math.atan2(Math.sin(angle), Math.cos(angle));
}

function describePose(pose) {
  if (!pose) {
    return "none";
  }
  return `${pose.frame_id} | x=${pose.x.toFixed(2)} y=${pose.y.toFixed(2)} yaw=${(pose.yaw * 180 / Math.PI).toFixed(1)}deg`;
}

function worldToCanvas(pose) {
  if (!mapViewport || !pose) {
    return null;
  }
  const localX = (pose.x - mapViewport.originX) / mapViewport.resolution;
  const localY = mapViewport.height - ((pose.y - mapViewport.originY) / mapViewport.resolution);
  return {
    x: mapViewport.offsetX + (localX / mapViewport.width) * mapViewport.drawWidth,
    y: mapViewport.offsetY + (localY / mapViewport.height) * mapViewport.drawHeight,
  };
}

function canvasToWorld(canvasX, canvasY) {
  if (!mapViewport) {
    return null;
  }
  if (
    canvasX < mapViewport.offsetX ||
    canvasX > mapViewport.offsetX + mapViewport.drawWidth ||
    canvasY < mapViewport.offsetY ||
    canvasY > mapViewport.offsetY + mapViewport.drawHeight
  ) {
    return null;
  }

  const localX = ((canvasX - mapViewport.offsetX) / mapViewport.drawWidth) * mapViewport.width;
  const localY = ((canvasY - mapViewport.offsetY) / mapViewport.drawHeight) * mapViewport.height;
  return {
    x: mapViewport.originX + (localX + 0.5) * mapViewport.resolution,
    y: mapViewport.originY + (mapViewport.height - localY - 0.5) * mapViewport.resolution,
    frame_id: mapViewport.frameId || "map",
  };
}

function drawPoseMarker(pose, color, label) {
  const point = worldToCanvas(pose);
  if (!point) {
    return;
  }

  const arrowLength = 18;
  const tipX = point.x + Math.cos(pose.yaw) * arrowLength;
  const tipY = point.y - Math.sin(pose.yaw) * arrowLength;

  mapContext.save();
  mapContext.strokeStyle = color;
  mapContext.fillStyle = color;
  mapContext.lineWidth = 2;
  mapContext.beginPath();
  mapContext.arc(point.x, point.y, 6, 0, Math.PI * 2);
  mapContext.fill();
  mapContext.beginPath();
  mapContext.moveTo(point.x, point.y);
  mapContext.lineTo(tipX, tipY);
  mapContext.stroke();
  mapContext.font = '12px "IBM Plex Mono", monospace';
  mapContext.fillText(label, point.x + 10, point.y - 10);
  mapContext.restore();
}

function drawPreviewMarker() {
  if (!mapPointerInteraction?.previewPose) {
    return;
  }
  drawPoseMarker(mapPointerInteraction.previewPose, markerPalette.preview, navigationMode === "initial" ? "initial" : "goal");
}

function drawNavigationOverlay() {
  if (latestNavigationState?.initial_pose) {
    drawPoseMarker(latestNavigationState.initial_pose, markerPalette.initial, "initial");
  }
  if (latestNavigationState?.home_pose) {
    drawPoseMarker(latestNavigationState.home_pose, markerPalette.home, "home");
  }
  if (latestNavigationState?.last_goal_pose) {
    drawPoseMarker(latestNavigationState.last_goal_pose, markerPalette.goal, "goal");
  }
  drawPreviewMarker();
}

async function refreshHealth() {
  try {
    const response = await fetch("/api/health");
    const data = await response.json();
    connectionBadge.textContent = `${data.status} | ollama:${data.ollama} | ros:${data.rosbridge}`;
    setError("");
  } catch {
    connectionBadge.textContent = "backend unreachable";
    setError("Backend is unreachable.");
  }
}

async function fetchLatestStatus() {
  try {
    const response = await fetch("/api/status/latest");
    if (!response.ok) {
      return;
    }
    const data = await response.json();
    statusJson.textContent = pretty(data);
  } catch {
    // Intentionally silent to avoid UI noise during polling.
  }
}

function renderMap(snapshot) {
  latestMapSnapshot = snapshot || null;
  if (!snapshot?.available) {
    mapMeta.textContent = snapshot?.message || "Map not available";
    mapJson.textContent = pretty(snapshot || { available: false });
    saveMapButton.disabled = true;
    mapContext.clearRect(0, 0, mapCanvas.width, mapCanvas.height);
    mapViewport = null;
    return;
  }

  const { width, height, resolution, origin_x: originX, origin_y: originY, frame_id: frameId } = snapshot.info;
  const mapData = snapshot.data || [];
  const revision = `${snapshot.updated_at}:${width}:${height}:${mapData.length}`;

  mapMeta.textContent = `${width}x${height} | res ${resolution} m/cell | origin ${originX.toFixed(2)}, ${originY.toFixed(2)} | ${frameId || "unknown frame"}`;
  saveMapButton.disabled = !width || !height || mapData.length !== width * height;
  mapJson.textContent = pretty({
    available: snapshot.available,
    updated_at: snapshot.updated_at,
    message: snapshot.message,
    info: snapshot.info,
    cells: mapData.length,
  });

  latestMapRevision = revision;

  if (!width || !height || mapData.length !== width * height) {
    mapContext.clearRect(0, 0, mapCanvas.width, mapCanvas.height);
    return;
  }

  const offscreen = document.createElement("canvas");
  offscreen.width = width;
  offscreen.height = height;
  const offscreenContext = offscreen.getContext("2d");
  const imageData = offscreenContext.createImageData(width, height);

  for (let index = 0; index < mapData.length; index += 1) {
    const value = mapData[index];
    const x = index % width;
    const y = height - 1 - Math.floor(index / width);
    const pixelIndex = (y * width + x) * 4;

    let shade = 220;
    if (value === -1) {
      shade = 205;
    } else {
      shade = 255 - Math.round((Math.max(0, Math.min(100, value)) / 100) * 255);
    }

    imageData.data[pixelIndex] = shade;
    imageData.data[pixelIndex + 1] = shade;
    imageData.data[pixelIndex + 2] = shade;
    imageData.data[pixelIndex + 3] = 255;
  }

  offscreenContext.putImageData(imageData, 0, 0);

  const scale = Math.min(mapCanvas.width / width, mapCanvas.height / height);
  const drawWidth = Math.max(1, Math.floor(width * scale));
  const drawHeight = Math.max(1, Math.floor(height * scale));
  const offsetX = Math.floor((mapCanvas.width - drawWidth) / 2);
  const offsetY = Math.floor((mapCanvas.height - drawHeight) / 2);
  mapViewport = {
    width,
    height,
    resolution,
    originX,
    originY,
    frameId,
    drawWidth,
    drawHeight,
    offsetX,
    offsetY,
  };

  mapContext.clearRect(0, 0, mapCanvas.width, mapCanvas.height);
  mapContext.fillStyle = "#f8f4ed";
  mapContext.fillRect(0, 0, mapCanvas.width, mapCanvas.height);
  mapContext.drawImage(offscreen, offsetX, offsetY, drawWidth, drawHeight);
  drawNavigationOverlay();
}

async function fetchLatestMap() {
  try {
    const response = await fetch("/api/map/latest", {
      cache: "no-store",
    });
    if (!response.ok) {
      return;
    }
    const data = await response.json();
    renderMap(data);
  } catch {
    mapMeta.textContent = "Map API unreachable";
  }
}

function connectMapWebSocket() {
  if (activeOperationsTabName !== "perception" || !isPageVisible()) {
    return;
  }
  if (mapSocket && (mapSocket.readyState === WebSocket.OPEN || mapSocket.readyState === WebSocket.CONNECTING)) {
    return;
  }

  const protocol = window.location.protocol === "https:" ? "wss:" : "ws:";
  mapSocket = new WebSocket(`${protocol}//${window.location.host}/api/map/ws/map`);

  mapSocket.onmessage = (event) => {
    try {
      const payload = JSON.parse(event.data);
      renderMap(payload);
    } catch {
      mapMeta.textContent = "Map stream payload error";
    }
  };

  mapSocket.onerror = () => {
    mapMeta.textContent = "Map WebSocket error";
  };

  mapSocket.onclose = () => {
    if (activeOperationsTabName === "perception" && isPageVisible()) {
      setTimeout(connectMapWebSocket, 1500);
    }
  };
}

function disconnectMapWebSocket() {
  if (!mapSocket) {
    return;
  }
  mapSocket.onclose = null;
  mapSocket.close();
  mapSocket = null;
}

async function saveCurrentMap() {
  setMapSaveStatus("Dang luu map...");
  saveMapButton.disabled = true;

  try {
    const name = mapNameInput.value.trim();
    const response = await fetch("/api/map/save", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(name ? { name } : {}),
    });
    const data = await response.json();
    if (!response.ok) {
      throw new Error(data.detail || "Map save failed");
    }

    setMapSaveStatus(
      `Da luu ${data.name}.pgm va ${data.name}.yaml trong ${data.image_path.replace(/\\/g, "/").split("/").slice(0, -1).join("/")}`,
      "success",
    );
  } catch (error) {
    setMapSaveStatus(error.message || "Khong the luu map.", "error");
  } finally {
    const latestAvailable = latestMapRevision !== "";
    saveMapButton.disabled = !latestAvailable;
  }
}

function renderNavigationState(snapshot) {
  latestNavigationState = snapshot || null;
  navigationJson.textContent = pretty(
    snapshot || {
      message: "Navigation state unavailable",
    },
  );
  if (snapshot) {
    setNavigationStatus(
      `Initial: ${describePose(snapshot.initial_pose)} | Home: ${describePose(snapshot.home_pose)} | Goal: ${describePose(snapshot.last_goal_pose)}`,
    );
  }
  if (latestMapSnapshot?.available) {
    renderMap(latestMapSnapshot);
  }
}

async function fetchNavigationState() {
  try {
    const response = await fetch("/api/navigation/state", {
      cache: "no-store",
    });
    if (!response.ok) {
      return;
    }
    const data = await response.json();
    renderNavigationState(data);
  } catch {
    // Intentionally silent during polling.
  }
}

async function fetchFollowState() {
  try {
    const response = await fetch("/api/follow/state", {
      cache: "no-store",
    });
    if (!response.ok) {
      return;
    }
    const data = await response.json();
    renderFollowState(data);
  } catch {
    // Intentionally silent during polling.
  }
}

function renderRuntimeStatus(snapshot) {
  if (!snapshot) return;
  runtimeJson.textContent = pretty(snapshot);
  const states = runtimeFeatures.map((feature) => snapshot[feature]?.state || "unknown");
  const running = states.filter((state) => state === "running").length;
  runtimeBadge.textContent = `${running}/${runtimeFeatures.length} features running`;
  runtimeBadge.classList.toggle("warn", states.some((state) => state === "failed"));
  runtimeFeatures.forEach((feature) => {
    const status = document.getElementById(`runtime-status-${feature}`);
    if (!status) return;
    const entry = snapshot[feature] || {};
    status.textContent = `${entry.state || "unknown"}${entry.message ? ` · ${entry.message}` : ""}`;
    status.classList.toggle("running", entry.state === "running");
    status.classList.toggle("error", entry.state === "failed");
  });
}

async function fetchRuntimeStatus() {
  try {
    const response = await fetch("/api/runtime/status", { cache: "no-store" });
    if (response.ok) renderRuntimeStatus(await response.json());
  } catch {
    runtimeBadge.textContent = "Runtime unavailable";
  }
}

async function sendRuntimeAction(feature, action) {
  if (runtimeActionInFlight) return;
  runtimeActionInFlight = true;
  runtimeButtons.forEach((button) => { button.disabled = true; });
  try {
    const response = await fetch(`/api/runtime/features/${feature}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ action }),
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || "Runtime action failed");
    parsedJson.textContent = pretty(data);
    statusJson.textContent = pretty(data.status || data);
    await fetchRuntimeStatus();
    window.setTimeout(fetchRuntimeStatus, 700);
  } catch (error) {
    setError(error.message || "Runtime action failed.");
  } finally {
    runtimeActionInFlight = false;
    runtimeButtons.forEach((button) => { button.disabled = false; });
  }
}

async function startFollow() {
  if (followActionInFlight || latestFollowState?.active) {
    return;
  }
  followActionInFlight = true;
  followStartButton.disabled = true;
  followStopButton.disabled = true;
  setError("");
  try {
    // The detector/follower are separate ROS processes. Start them before publishing
    // follow_cmd so the command cannot be latched into an empty queue.
    const runtimeResponse = await fetch("/api/runtime/features/follow", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ action: "start" }),
    });
    const runtimeData = await runtimeResponse.json();
    if (!runtimeResponse.ok) {
      throw new Error(runtimeData.detail || "Follow runtime start failed");
    }
    await new Promise((resolve) => window.setTimeout(resolve, 900));
    const payload = {
      target_object: followTargetObjectInput.value.trim() || "ball",
      target_color: followTargetColorInput.value.trim() || null,
      desired_distance_m: Number.parseFloat(followDistanceInput.value || "0.8"),
      max_linear_speed: Number.parseFloat(followLinearSpeedInput.value || "0.15"),
      max_angular_speed: Number.parseFloat(followAngularSpeedInput.value || "0.8"),
      lost_timeout_sec: Number.parseFloat(followTimeoutInput.value || "2.0"),
    };
    const response = await fetch("/api/follow/start", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(payload),
    });
    const data = await response.json();
    if (!response.ok) {
      throw new Error(data.detail || "Follow start failed");
    }
    parsedJson.textContent = pretty(data);
    statusJson.textContent = pretty(data.status);
    renderFollowState(data.state);
  } catch (error) {
    setError(error.message || "Follow start failed.");
  } finally {
    followActionInFlight = false;
    renderFollowState(latestFollowState);
  }
}

async function stopFollow() {
  if (followActionInFlight) {
    return;
  }
  followActionInFlight = true;
  followStartButton.disabled = true;
  followStopButton.disabled = true;
  setError("");
  try {
    const response = await fetch("/api/follow/stop", {
      method: "POST",
    });
    const data = await response.json();
    if (!response.ok) {
      throw new Error(data.detail || "Follow stop failed");
    }
    parsedJson.textContent = pretty(data);
    statusJson.textContent = pretty(data.status);
    renderFollowState(data.state);
  } catch (error) {
    setError(error.message || "Follow stop failed.");
  } finally {
    followActionInFlight = false;
    renderFollowState(latestFollowState);
  }
}

async function submitNavigationPose(endpoint, pose, successMessage) {
  const response = await fetch(endpoint, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({
      x: pose.x,
      y: pose.y,
      yaw: pose.yaw,
      frame_id: pose.frame_id || "map",
      set_home: Boolean(setHomeCheckbox.checked),
    }),
  });
  const data = await response.json();
  if (!response.ok) {
    throw new Error(data.detail || "Navigation request failed");
  }
  parsedJson.textContent = pretty(data);
  statusJson.textContent = pretty(data.status);
  renderNavigationState(data.state);
    const navigationReady = data?.status?.state !== "failed";
    setNavigationStatus(
      navigationReady ? successMessage : (data?.status?.message || "Navigation stack unavailable."),
      navigationReady ? "success" : "error",
    );
}

async function submitReturnHome() {
  returnHomeButton.disabled = true;
  setError("");
  try {
    const response = await fetch("/api/navigation/return-home", {
      method: "POST",
    });
    const data = await response.json();
    if (!response.ok) {
      throw new Error(data.detail || "Return home failed");
    }
    parsedJson.textContent = pretty(data);
    statusJson.textContent = pretty(data.status);
    renderNavigationState(data.state);
    setNavigationStatus("Da gui lenh quay ve Home.", "success");
  } catch (error) {
    setNavigationStatus(error.message || "Khong the quay ve Home.", "error");
    setError(error.message || "Return home failed.");
  } finally {
    returnHomeButton.disabled = false;
  }
}

function getCanvasPoint(event) {
  const rect = mapCanvas.getBoundingClientRect();
  return {
    x: ((event.clientX - rect.left) / rect.width) * mapCanvas.width,
    y: ((event.clientY - rect.top) / rect.height) * mapCanvas.height,
  };
}

function updatePreviewPose(canvasPoint) {
  if (!mapPointerInteraction?.startPose) {
    return;
  }
  const target = canvasToWorld(canvasPoint.x, canvasPoint.y);
  if (!target) {
    return;
  }
  const dx = target.x - mapPointerInteraction.startPose.x;
  const dy = target.y - mapPointerInteraction.startPose.y;
  const yaw = Math.hypot(dx, dy) > 0.02 ? normalizeAngle(Math.atan2(dy, dx)) : mapPointerInteraction.startPose.yaw;
  mapPointerInteraction.previewPose = {
    ...mapPointerInteraction.startPose,
    yaw,
  };
  if (latestMapSnapshot?.available) {
    renderMap(latestMapSnapshot);
  }
}

async function completeMapPoseSelection() {
  if (!mapPointerInteraction?.previewPose || !navigationMode) {
    mapPointerInteraction = null;
    if (latestMapSnapshot?.available) {
      renderMap(latestMapSnapshot);
    }
    return;
  }

  const pose = mapPointerInteraction.previewPose;
  mapPointerInteraction = null;
  if (latestMapSnapshot?.available) {
    renderMap(latestMapSnapshot);
  }

  try {
    if (navigationMode === "initial") {
      await submitNavigationPose("/api/navigation/initial-pose", pose, "Da gui initial pose len ROS.");
    } else if (navigationMode === "goal") {
      await submitNavigationPose("/api/navigation/go-to-pose", pose, "Da gui goal pose toi navigator.");
    }
  } catch (error) {
    setNavigationStatus(error.message || "Khong the gui pose.", "error");
    setError(error.message || "Navigation request failed.");
  }
}

function renderCamera(slot, snapshot) {
  const camera = cameraSlots[slot];
  if (!camera) {
    return;
  }

  if (!snapshot?.available) {
    camera.meta.textContent = snapshot?.message || "Camera not available";
    camera.json.textContent = pretty(snapshot || { available: false });
    return;
  }

  const revision = `${snapshot.updated_at}:${snapshot.topic}:${snapshot.format}`;
  camera.meta.textContent = `${snapshot.topic} | ${snapshot.frame_id || "no frame"} | ${snapshot.format || "unknown format"}`;
  camera.json.textContent = pretty({
    available: snapshot.available,
    topic: snapshot.topic,
    frame_id: snapshot.frame_id,
    format: snapshot.format,
    updated_at: snapshot.updated_at,
    message: snapshot.message,
  });

  if (revision === latestCameraRevisions[slot]) {
    return;
  }
  latestCameraRevisions[slot] = revision;
  if (snapshot.topic) {
    const hasTopic = Array.from(camera.input.options).some((option) => option.value === snapshot.topic);
    if (!hasTopic) {
      const option = document.createElement("option");
      option.value = snapshot.topic;
      option.textContent = snapshot.topic;
      camera.input.appendChild(option);
    }
    camera.input.value = snapshot.topic;
  }
}

async function fetchLatestCamera(slot) {
  const camera = cameraSlots[slot];
  try {
    const response = await fetch(`/api/camera/latest?slot=${encodeURIComponent(slot)}&include_image=false`, {
      cache: "no-store",
    });
    if (!response.ok) {
      return;
    }
    const data = await response.json();
    renderCamera(slot, data);
  } catch {
    camera.meta.textContent = "Camera API unreachable";
  }
}

function renderCameraGestureOverlay(status) {
  const camera = cameraSlots.camera_1;
  if (!camera?.gestureOverlay || !camera?.gestureLabel) {
    return;
  }

  const isAvailable = Boolean(status?.available);
  const label = status?.label || "none";
  const state = status?.state || "idle";
  const confidence = Number(status?.confidence || 0);
  const linear = Number(status?.target_linear_x || 0);
  const angular = Number(status?.target_angular_z || 0);
  const isLocked = isAvailable && state === "stable" && label !== "none" && label !== "outside_roi" && label !== "unknown";
  const isWarn = isAvailable && (state === "outside_roi" || label === "outside_roi" || label === "unknown" || label === "none");

  camera.gestureOverlay.classList.toggle("locked", isLocked);
  camera.gestureOverlay.classList.toggle("warn", isWarn);
  camera.gestureLabel.textContent = isAvailable
    ? `Gesture: ${label} | ${state} | conf ${confidence.toFixed(2)} | vx ${linear.toFixed(2)} wz ${angular.toFixed(2)}`
    : "Gesture: waiting";
}

async function fetchGestureRuntimeStatus() {
  try {
    const response = await fetch("/api/gesture/status", { cache: "no-store" });
    if (!response.ok) {
      renderCameraGestureOverlay(null);
      return;
    }
    latestGestureRuntimeStatus = await response.json();
    renderCameraGestureOverlay(latestGestureRuntimeStatus);
  } catch {
    renderCameraGestureOverlay(null);
  }
}

async function refreshCameraTopics() {
  try {
    const response = await fetch("/api/camera/topics", {
      cache: "no-store",
    });
    if (!response.ok) {
      return;
    }
    const data = await response.json();
    const selectedTopics = {};
    for (const slot of Object.keys(cameraSlots)) {
      selectedTopics[slot] = cameraSlots[slot].input.value;
      cameraSlots[slot].input.innerHTML = "";
      for (const topic of data.topics || []) {
        const option = document.createElement("option");
        option.value = topic;
        option.textContent = topic;
        cameraSlots[slot].input.appendChild(option);
      }
    }

    for (const [slot, topic] of Object.entries(data.slots || {})) {
      if (cameraSlots[slot]) {
        const hasTopic = Array.from(cameraSlots[slot].input.options).some((option) => option.value === topic);
        if (!hasTopic && topic) {
          const option = document.createElement("option");
          option.value = topic;
          option.textContent = topic;
          cameraSlots[slot].input.appendChild(option);
        }
        cameraSlots[slot].input.value = topic;
      }
    }
    for (const [slot, topic] of Object.entries(selectedTopics)) {
      if (!cameraSlots[slot].input.value && topic) {
        cameraSlots[slot].input.value = topic;
      }
    }
  } catch {
    // Silent; the user can still enter a topic manually.
  }
}

async function applyCameraTopic(slot) {
  const camera = cameraSlots[slot];
  const topic = camera.input.value.trim();
  if (!topic) {
    setError("Please enter a camera topic.");
    return;
  }

  setError("");
  camera.apply.disabled = true;
  try {
    const response = await fetch(`/api/camera/slots/${encodeURIComponent(slot)}`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({ topic }),
    });
    const data = await response.json();
    if (!response.ok) {
      throw new Error(data.detail || "Camera topic update failed");
    }
    latestCameraRevisions[slot] = "";
    camera.meta.textContent = data.message;
    await refreshCameraTopics();
    connectCameraPreview(slot);
    await fetchLatestCamera(slot);
  } catch (error) {
    setError(error.message || "Camera topic update failed.");
  } finally {
    camera.apply.disabled = false;
  }
}

function hideAllCameraPreviewNodes(camera) {
  camera.frame.classList.add("hidden");
  camera.video.classList.add("hidden");
  camera.embed.classList.add("hidden");
}

function connectCameraMjpeg(slot) {
  const camera = cameraSlots[slot];
  if (!camera) {
    return;
  }
  hideAllCameraPreviewNodes(camera);
  const configuredUrl = cameraMjpegUrls[slot];
  const separator = configuredUrl.includes("?") ? "&" : "?";
  const streamUrl = configuredUrl
    ? `${configuredUrl}${separator}v=${Date.now()}`
    : `/api/camera/stream?slot=${encodeURIComponent(slot)}&max_fps=${encodeURIComponent(cameraPreviewMaxFps)}&v=${Date.now()}`;
  if (camera.frame.dataset.streamUrl === streamUrl) {
    camera.frame.classList.remove("hidden");
    return;
  }
  camera.frame.dataset.streamUrl = streamUrl;
  camera.frame.classList.remove("hidden");
  camera.frame.src = streamUrl;
  camera.frame.onerror = () => {
    window.setTimeout(() => {
      const retryUrl = configuredUrl
        ? `${configuredUrl}${separator}v=${Date.now()}`
        : `/api/camera/stream?slot=${encodeURIComponent(slot)}&max_fps=${encodeURIComponent(cameraPreviewMaxFps)}&v=${Date.now()}`;
      camera.frame.src = retryUrl;
    }, 1000);
  };
}

function connectCameraHls(slot) {
  const camera = cameraSlots[slot];
  if (!camera) {
    return;
  }
  hideAllCameraPreviewNodes(camera);
  camera.video.classList.remove("hidden");

  const playlistUrl = `/api/camera/hls/${encodeURIComponent(slot)}/index.m3u8?v=${Date.now()}`;
  if (window.Hls?.isSupported()) {
    if (camera.video._hlsInstance) {
      camera.video._hlsInstance.destroy();
    }
    const hls = new window.Hls({
      liveSyncDurationCount: 1,
      liveMaxLatencyDurationCount: 3,
      maxLiveSyncPlaybackRate: 1.2,
      enableWorker: true,
      lowLatencyMode: true,
    });
    hls.loadSource(playlistUrl);
    hls.attachMedia(camera.video);
    camera.video._hlsInstance = hls;
    camera.video.play().catch(() => {});
    return;
  }

  if (camera.video.canPlayType("application/vnd.apple.mpegurl")) {
    camera.video.src = playlistUrl;
    camera.video.play().catch(() => {});
    return;
  }

  camera.meta.textContent = "Browser does not support HLS playback";
}

function connectCameraWebrtcEmbed(slot) {
  const camera = cameraSlots[slot];
  if (!camera) {
    return;
  }
  hideAllCameraPreviewNodes(camera);
  const embedUrl = cameraWebrtcEmbedUrls[slot];
  if (!embedUrl) {
    camera.meta.textContent = "WebRTC embed URL is not configured";
    return;
  }
  camera.embed.classList.remove("hidden");
  camera.embed.src = embedUrl;
}

function connectCameraPreview(slot) {
  if (!shouldStreamCameraPreview()) {
    return;
  }
  cameraPreviewReleased = false;
  if (cameraPreviewTransport === "hls") {
    connectCameraHls(slot);
    armCameraPreviewRelease();
    return;
  }
  if (cameraPreviewTransport === "webrtc_embed") {
    connectCameraWebrtcEmbed(slot);
    armCameraPreviewRelease();
    return;
  }
  connectCameraMjpeg(slot);
  armCameraPreviewRelease();
}

function disconnectCameraPreview(slot) {
  const camera = cameraSlots[slot];
  if (!camera) {
    return;
  }
  if (camera.video?._hlsInstance) {
    camera.video._hlsInstance.destroy();
    camera.video._hlsInstance = null;
  }
  if (camera.frame) {
    camera.frame.removeAttribute("src");
    camera.frame.dataset.streamUrl = "";
  }
  if (camera.video) {
    camera.video.pause();
    camera.video.removeAttribute("src");
    camera.video.load();
  }
  if (camera.embed) {
    camera.embed.removeAttribute("src");
  }
  hideAllCameraPreviewNodes(camera);
}

function disconnectCameraPreviews(message = "") {
  for (const slot of Object.keys(cameraSlots)) {
    disconnectCameraPreview(slot);
    if (message && cameraSlots[slot]?.meta) {
      cameraSlots[slot].meta.textContent = message;
    }
  }
}

function clearCameraPreviewReleaseTimer() {
  if (cameraPreviewReleaseTimer !== null) {
    window.clearTimeout(cameraPreviewReleaseTimer);
    cameraPreviewReleaseTimer = null;
  }
}

function armCameraPreviewRelease() {
  clearCameraPreviewReleaseTimer();
  if (["command", "teleop"].includes(activeTabName)) {
    return;
  }
  cameraPreviewReleaseTimer = window.setTimeout(() => {
    cameraPreviewReleased = true;
    disconnectCameraPreviews("Camera preview paused to save data. Click the camera area to resume.");
  }, CAMERA_PREVIEW_RELEASE_MS);
}

function resumeCameraPreview() {
  if (!shouldStreamCameraPreview()) {
    return;
  }
  cameraPreviewReleased = false;
  for (const slot of Object.keys(cameraSlots)) {
    fetchLatestCamera(slot);
    connectCameraPreview(slot);
  }
}

function updateTeleopButtons() {
  teleopButtons.forward.classList.toggle("active", pressedKeys.has("w") || pressedKeys.has("arrowup"));
  teleopButtons.backward.classList.toggle("active", pressedKeys.has("s") || pressedKeys.has("arrowdown"));
  teleopButtons.left.classList.toggle("active", pressedKeys.has("a") || pressedKeys.has("arrowleft"));
  teleopButtons.right.classList.toggle("active", pressedKeys.has("d") || pressedKeys.has("arrowright"));
}

function updateTeleopStateLabel() {
  if (!teleopStateLabel) {
    return;
  }
  teleopStateLabel.textContent = `Teleop state: linear_x=${keyboardTeleopState.linear_x.toFixed(2)} angular_z=${keyboardTeleopState.angular_z.toFixed(2)}`;
}

function computeTeleopState() {
  let linearX = 0.0;
  let angularZ = 0.0;

  if (pressedKeys.has("w") || pressedKeys.has("arrowup")) {
    linearX += 0.10;
  }
  if (pressedKeys.has("s") || pressedKeys.has("arrowdown")) {
    linearX -= 0.10;
  }
  if (pressedKeys.has("a") || pressedKeys.has("arrowleft")) {
    angularZ += 0.45;
  }
  if (pressedKeys.has("d") || pressedKeys.has("arrowright")) {
    angularZ -= 0.45;
  }

  keyboardTeleopState.linear_x = linearX;
  keyboardTeleopState.angular_z = angularZ;
  updateTeleopButtons();
  updateTeleopStateLabel();
}

function sendTeleopState(payload) {
  if (!teleopSocket || teleopSocket.readyState !== WebSocket.OPEN) {
    if (teleopBadge) {
      teleopBadge.textContent = "Teleop disconnected";
      teleopBadge.classList.add("warn");
    }
    return false;
  }
  teleopSocket.send(JSON.stringify(payload));
  return true;
}

function hasActiveKeyboardTeleop() {
  return (
    activeTabName === "teleop" &&
    isPageVisible() &&
    (Math.abs(keyboardTeleopState.linear_x) > 0.0 || Math.abs(keyboardTeleopState.angular_z) > 0.0)
  );
}

function ensureTeleopLoop() {
  if (teleopTimer !== null) {
    return;
  }
  teleopTimer = window.setInterval(() => {
    if (!hasActiveKeyboardTeleop()) {
      return;
    }
    sendTeleopState({
      ...keyboardTeleopState,
      source: "keyboard",
    });
  }, KEYBOARD_TELEOP_SEND_MS);
}

function stopTeleopLoop() {
  if (teleopTimer !== null) {
    window.clearInterval(teleopTimer);
    teleopTimer = null;
  }
}

function resetTeleopState() {
  pressedKeys.clear();
  computeTeleopState();
  sendTeleopState({
    ...keyboardTeleopState,
    source: "keyboard",
  });
}

function connectTeleopWebSocket() {
  if (teleopSocket && (teleopSocket.readyState === WebSocket.OPEN || teleopSocket.readyState === WebSocket.CONNECTING)) {
    return;
  }
  if (teleopReconnectTimer !== null) {
    window.clearTimeout(teleopReconnectTimer);
    teleopReconnectTimer = null;
  }

  const protocol = window.location.protocol === "https:" ? "wss:" : "ws:";
  const socket = new WebSocket(`${protocol}//${window.location.host}/ws/teleop`);
  teleopSocket = socket;

  socket.onopen = () => {
    if (teleopSocket !== socket) {
      return;
    }
    teleopBadge.textContent = "Teleop ready";
    teleopBadge.classList.remove("warn");
    ensureTeleopLoop();
    // Advertise the ROS Twist topic and clear any stale velocity immediately.
    sendTeleopState({ linear_x: 0.0, angular_z: 0.0, source: "keyboard" });
  };

  socket.onmessage = (event) => {
    if (teleopSocket !== socket) return;
    try {
      const message = JSON.parse(event.data);
      if (message.type === "teleop_error") {
        teleopBadge.textContent = message.message || "ROS bridge unavailable";
        teleopBadge.classList.add("warn");
      }
    } catch {
      // Ignore non-JSON informational frames.
    }
  };

  socket.onerror = () => {
    if (teleopSocket !== socket) {
      return;
    }
    teleopBadge.textContent = "Teleop socket error";
    teleopBadge.classList.add("warn");
  };

  socket.onclose = () => {
    if (teleopSocket !== socket) {
      return;
    }
    teleopBadge.textContent = "Dang ket noi lai teleop...";
    teleopBadge.classList.add("warn");
    stopTeleopLoop();
    resetTeleopState();
    teleopReconnectTimer = window.setTimeout(connectTeleopWebSocket, isPageVisible() ? 1500 : 10000);
  };
}

async function submitCommand(text) {
  setError("");
  setVoiceMessage("");
  sendButton.disabled = true;
  voiceButton.disabled = true;

  try {
    const response = await fetch("/api/commands", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        text,
        source: "web-ui",
      }),
    });

    const data = await response.json();
    if (!response.ok) {
      throw new Error(data.detail || "Command failed");
    }

    parsedJson.textContent = pretty(data);
    statusJson.textContent = pretty(data.status);
    textInput.value = "";
  } catch (error) {
    setError(error.message || "Unexpected error");
  } finally {
    sendButton.disabled = false;
    voiceButton.disabled = false;
    await refreshHealth();
  }
}

async function submitArmCommand(text, label) {
  armBadge.textContent = `${label}...`;
  armStatus.textContent = `Dang gui: ${label}`;
  await submitCommand(text);
  armBadge.textContent = label;
  armStatus.textContent = `Da gui ${label}. Xem Execution Status de theo doi feedback.`;
}

function setGestureModeLabel(mode, warn = false) {
  gestureMode.textContent = `Mode: ${mode}`;
  gestureMode.classList.toggle("warn", warn);
}

function setGestureBadgeLabel(text, warn = false) {
  gestureBadge.textContent = text;
  gestureBadge.classList.toggle("warn", warn);
}

function getGestureRoiRect() {
  return {
    x: gestureCanvas.width * GESTURE_ROI.x,
    y: gestureCanvas.height * GESTURE_ROI.y,
    width: gestureCanvas.width * GESTURE_ROI.width,
    height: gestureCanvas.height * GESTURE_ROI.height,
  };
}

function getGestureConfidenceThreshold(label) {
  if (label === "left" || label === "right") {
    return GESTURE_TURN_CONFIDENCE_MIN;
  }
  return GESTURE_LABEL_CONFIDENCE_MIN;
}

function isGestureMoveLabel(label) {
  return label === "forward" || label === "backward" || label === "left" || label === "right";
}

function isGestureCommandLabel(label) {
  return label === "stop" || label === "grasp" || label === "gasp" || label === "release" || label === "autonomous";
}

function softmax(values) {
  const maxValue = Math.max(...values);
  const exps = values.map((value) => Math.exp(value - maxValue));
  const total = exps.reduce((sum, value) => sum + value, 0);
  return exps.map((value) => value / total);
}

function getClassifierScores(outputData) {
  const rawScores = Array.from(outputData || []);
  if (!rawScores.length) {
    return [];
  }

  const minScore = Math.min(...rawScores);
  const maxScore = Math.max(...rawScores);
  const sumScore = rawScores.reduce((sum, value) => sum + value, 0);
  if (minScore >= 0 && maxScore <= 1.0001 && Math.abs(sumScore - 1) < 0.05) {
    return rawScores;
  }
  return softmax(rawScores);
}

function ensureGestureSkeletonCanvas() {
  if (gestureSkeletonCanvas && gestureSkeletonContext) {
    return;
  }

  if (typeof OffscreenCanvas !== "undefined") {
    gestureSkeletonCanvas = new OffscreenCanvas(GESTURE_CLASSIFIER_SIZE, GESTURE_CLASSIFIER_SIZE);
  } else {
    gestureSkeletonCanvas = document.createElement("canvas");
    gestureSkeletonCanvas.width = GESTURE_CLASSIFIER_SIZE;
    gestureSkeletonCanvas.height = GESTURE_CLASSIFIER_SIZE;
  }
  gestureSkeletonContext = gestureSkeletonCanvas.getContext("2d", { willReadFrequently: true });
}

function renderGestureSkeletonForClassifier(landmarks) {
  ensureGestureSkeletonCanvas();
  const ctx = gestureSkeletonContext;
  const size = GESTURE_CLASSIFIER_SIZE;
  ctx.clearRect(0, 0, size, size);
  ctx.fillStyle = "#000000";
  ctx.fillRect(0, 0, size, size);

  if (!landmarks?.length) {
    return null;
  }

  const wrist = landmarks[0];
  const normalized = landmarks.map((landmark) => ({
    x: landmark.x - wrist.x,
    y: landmark.y - wrist.y,
    z: (landmark.z || 0) - (wrist.z || 0),
  }));
  const scale = Math.max(
    ...normalized.map((point) => Math.hypot(point.x, point.y)),
    1e-6,
  );
  const drawingScale = size * 0.35;

  const toCanvasPoint = (index) => ({
    x: Math.max(0, Math.min(size - 1, Math.trunc(size / 2 + (normalized[index].x / scale) * drawingScale))),
    y: Math.max(0, Math.min(size - 1, Math.trunc(size / 2 + (normalized[index].y / scale) * drawingScale))),
  });

  const connections = gestureVisionModule?.HandLandmarker?.HAND_CONNECTIONS || [];
  ctx.strokeStyle = "#ffffff";
  ctx.fillStyle = "#ffffff";
  ctx.lineWidth = 2;
  ctx.lineCap = "round";
  ctx.lineJoin = "round";

  for (const connection of connections) {
    const start = toCanvasPoint(connection.start);
    const end = toCanvasPoint(connection.end);
    ctx.beginPath();
    ctx.moveTo(start.x, start.y);
    ctx.lineTo(end.x, end.y);
    ctx.stroke();
  }

  for (let index = 0; index < normalized.length; index += 1) {
    const point = toCanvasPoint(index);
    ctx.beginPath();
    ctx.arc(point.x, point.y, 3, 0, Math.PI * 2);
    ctx.fill();
  }

  return ctx.getImageData(0, 0, size, size);
}

function imageDataToBchwFloat(imageData) {
  const pixels = imageData.data;
  const size = GESTURE_CLASSIFIER_SIZE;
  const planeSize = size * size;
  const tensorData = new Float32Array(3 * planeSize);

  for (let index = 0; index < planeSize; index += 1) {
    const pixelIndex = index * 4;
    tensorData[index] = pixels[pixelIndex] / 255;
    tensorData[planeSize + index] = pixels[pixelIndex + 1] / 255;
    tensorData[planeSize * 2 + index] = pixels[pixelIndex + 2] / 255;
  }

  return tensorData;
}

async function classifyGestureLandmarks(landmarks) {
  if (!gestureClassifierSession || !gestureOnnxRuntime || !gestureClassifierLabels.length) {
    return { label: "unknown", confidence: 0.0 };
  }

  const imageData = renderGestureSkeletonForClassifier(landmarks);
  if (!imageData) {
    return { label: "none", confidence: 0.0 };
  }

  const inputTensor = new gestureOnnxRuntime.Tensor(
    "float32",
    imageDataToBchwFloat(imageData),
    [1, 3, GESTURE_CLASSIFIER_SIZE, GESTURE_CLASSIFIER_SIZE],
  );
  const outputs = await gestureClassifierSession.run({ [gestureClassifierInputName]: inputTensor });
  const outputTensor = outputs[gestureClassifierOutputName] || Object.values(outputs)[0];
  const scores = getClassifierScores(outputTensor?.data);
  if (!scores.length) {
    return { label: "unknown", confidence: 0.0 };
  }

  let bestIndex = 0;
  for (let index = 1; index < scores.length; index += 1) {
    if (scores[index] > scores[bestIndex]) {
      bestIndex = index;
    }
  }

  const label = gestureClassifierLabels[bestIndex] || "unknown";
  const confidence = Number(scores[bestIndex] || 0.0);
  if (confidence < getGestureConfidenceThreshold(label)) {
    return { label: "unknown", confidence };
  }
  return { label, confidence };
}

function getPalmCenter(landmarks) {
  if (!landmarks?.length) {
    return null;
  }

  const wrist = landmarks[0];
  const indexMcp = landmarks[5];
  const pinkyMcp = landmarks[17];
  return {
    x: (wrist.x + indexMcp.x + pinkyMcp.x) / 3,
    y: (wrist.y + indexMcp.y + pinkyMcp.y) / 3,
  };
}

function isGestureInsideRoi(landmarks) {
  const palmCenter = getPalmCenter(landmarks);
  if (!palmCenter) {
    return false;
  }

  return (
    palmCenter.x >= GESTURE_ROI.x &&
    palmCenter.x <= GESTURE_ROI.x + GESTURE_ROI.width &&
    palmCenter.y >= GESTURE_ROI.y &&
    palmCenter.y <= GESTURE_ROI.y + GESTURE_ROI.height
  );
}

function updateGestureRoiLabel(hasHand, insideRoi) {
  if (!hasHand) {
    gestureRoi.textContent = "ROI: waiting";
    gestureRoi.classList.remove("warn");
    return;
  }

  gestureRoi.textContent = insideRoi ? "ROI: locked" : "ROI: move hand into box";
  gestureRoi.classList.toggle("warn", !insideRoi);
}

function drawGestureFrame(result, hasHand, insideRoi) {
  gestureContext.clearRect(0, 0, gestureCanvas.width, gestureCanvas.height);
  gestureContext.save();
  gestureContext.translate(gestureCanvas.width, 0);
  gestureContext.scale(-1, 1);
  gestureContext.drawImage(gestureVideo, 0, 0, gestureCanvas.width, gestureCanvas.height);
  gestureContext.restore();

  const roiRect = getGestureRoiRect();
  gestureContext.strokeStyle = hasHand ? (insideRoi ? "#29e3a2" : "#ffb347") : "rgba(255, 255, 255, 0.7)";
  gestureContext.lineWidth = 3;
  gestureContext.setLineDash([12, 10]);
  gestureContext.strokeRect(roiRect.x, roiRect.y, roiRect.width, roiRect.height);
  gestureContext.setLineDash([]);
  gestureContext.fillStyle = "rgba(255, 255, 255, 0.9)";
  gestureContext.font = "600 15px IBM Plex Sans";
  gestureContext.fillText("Gesture ROI", roiRect.x + 12, roiRect.y + 24);

  if (result?.landmarks?.length) {
    for (const landmarks of result.landmarks) {
      drawingUtils.drawConnectors(landmarks, gestureVisionModule.HandLandmarker.HAND_CONNECTIONS, {
        color: "#29e3a2",
        lineWidth: 3,
      });
      drawingUtils.drawLandmarks(landmarks, {
        color: "#ff7f50",
        lineWidth: 1.5,
        radius: 3,
      });
    }
  }

}

function clamp(value, min, max) {
  return Math.min(max, Math.max(min, value));
}

function applyDeadband(value, threshold) {
  if (Math.abs(value) <= threshold) {
    return 0.0;
  }
  const scaled = (Math.abs(value) - threshold) / (1 - threshold);
  return Math.sign(value) * scaled;
}

function getGestureBehavior() {
  return gestureBehaviorSelect?.value === "teleop" ? "teleop" : "command";
}

function setControlModeBadge(snapshot) {
  latestControlMode = snapshot || null;
  const mode = snapshot?.mode || "idle";
  const source = snapshot?.source || "system";
  controlModeBadge.textContent = `Control: ${mode} (${source})`;
  const warn = mode !== "idle";
  controlModeBadge.classList.toggle("warn", warn);
}

async function fetchControlMode() {
  try {
    const response = await fetch("/api/control-mode", {
      cache: "no-store",
    });
    if (!response.ok) {
      return;
    }
    const data = await response.json();
    setControlModeBadge(data);
  } catch {
    // Intentionally silent to avoid noisy polling failures.
  }
}

function isGestureDispatchLocked() {
  return (
    Math.abs(keyboardTeleopState.linear_x) > 0.0 ||
    Math.abs(keyboardTeleopState.angular_z) > 0.0 ||
    latestControlMode?.mode === "teleop_keyboard" ||
    latestControlMode?.mode === "teleop_gesture"
  );
}

async function submitGestureCommand(gesture, confidence) {
  const response = await fetch("/api/gesture-commands", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({
      gesture,
      confidence,
      source: "web-ui-gesture",
    }),
  });
  const data = await response.json();
  if (!response.ok) {
    throw new Error(data.detail || "Gesture command failed");
  }
  parsedJson.textContent = pretty(data);
  statusJson.textContent = pretty(data.status);
  return data;
}

function updateGestureTracking(label, confidence) {
  if (label !== gestureLastLabel) {
    gestureLastLabel = label;
    gestureStableFrames = 0;
  }

  if (label !== "unknown" && label !== "none" && label !== "outside_roi") {
    gestureStableFrames += 1;
  } else {
    gestureStableFrames = 0;
  }

  gestureDetected.textContent = `Detected: ${label}`;
  gestureStable.textContent = `Stable: ${gestureStableFrames}/${GESTURE_STABLE_FRAMES_REQUIRED}`;
  gestureConfidence.textContent = `Confidence: ${confidence.toFixed(2)}`;
}

function computeGestureTeleopState(landmarks) {
  const palmCenter = getPalmCenter(landmarks);
  if (!landmarks?.length || !palmCenter) {
    return { linear_x: 0.0, angular_z: 0.0 };
  }

  const roiCenterX = GESTURE_ROI.x + GESTURE_ROI.width / 2;
  const roiCenterY = GESTURE_ROI.y + GESTURE_ROI.height / 2;
  const horizontal = applyDeadband((palmCenter.x - roiCenterX) / (GESTURE_ROI.width / 2), GESTURE_TELEOP_DEADBAND);
  const vertical = applyDeadband((roiCenterY - palmCenter.y) / (GESTURE_ROI.height / 2), GESTURE_TELEOP_DEADBAND);

  return {
    linear_x: clamp(vertical * GESTURE_TELEOP_MAX_LINEAR, -GESTURE_TELEOP_MAX_LINEAR, GESTURE_TELEOP_MAX_LINEAR),
    angular_z: clamp(-horizontal * GESTURE_TELEOP_MAX_ANGULAR, -GESTURE_TELEOP_MAX_ANGULAR, GESTURE_TELEOP_MAX_ANGULAR),
  };
}

function computeGestureTeleopStateFromLabel(label) {
  if (label === "forward") {
    return { linear_x: GESTURE_TELEOP_MAX_LINEAR * 0.65, angular_z: 0.0 };
  }
  if (label === "backward") {
    return { linear_x: -GESTURE_TELEOP_MAX_LINEAR * 0.45, angular_z: 0.0 };
  }
  if (label === "left") {
    return { linear_x: 0.0, angular_z: GESTURE_TELEOP_MAX_ANGULAR * 0.35 };
  }
  if (label === "right") {
    return { linear_x: 0.0, angular_z: -GESTURE_TELEOP_MAX_ANGULAR * 0.35 };
  }
  return { linear_x: 0.0, angular_z: 0.0 };
}

function updateGestureTeleopState(state) {
  gestureTeleopState.linear_x = state.linear_x;
  gestureTeleopState.angular_z = state.angular_z;
}

function stopGestureTeleop(reason = "gesture teleop idle") {
  const shouldSendStop =
    Math.abs(gestureTeleopState.linear_x) > 0.0 ||
    Math.abs(gestureTeleopState.angular_z) > 0.0 ||
    latestControlMode?.mode === "teleop_gesture";
  updateGestureTeleopState({ linear_x: 0.0, angular_z: 0.0 });
  if (shouldSendStop) {
    sendTeleopState({
      ...gestureTeleopState,
      source: "gesture",
    });
  }
  setGestureModeLabel(reason);
}

function maybeSendGestureTeleop() {
  const now = Date.now();
  if (now - gestureLastTeleopSentAt < GESTURE_TELEOP_SEND_MS) {
    return;
  }
  gestureLastTeleopSentAt = now;
  sendTeleopState({
    ...gestureTeleopState,
    source: "gesture",
  });
}

async function maybeDispatchGesture(label, confidence) {
  if (Date.now() < gestureCooldownUntil) {
    setGestureModeLabel("cooldown");
    return;
  }
  if (gestureStableFrames < GESTURE_STABLE_FRAMES_REQUIRED) {
    setGestureModeLabel("tracking");
    return;
  }
  if (isGestureDispatchLocked()) {
    setGestureModeLabel("locked", true);
    setGestureBadgeLabel("Gesture locked by teleop", true);
    return;
  }

  gestureCooldownUntil = Date.now() + GESTURE_COOLDOWN_MS;
  setGestureModeLabel("dispatching");
  setGestureBadgeLabel(`Dispatching ${label}`);
  try {
    await submitGestureCommand(label, confidence);
    setGestureBadgeLabel(`Sent ${label}`);
  } catch (error) {
    setGestureBadgeLabel("Gesture send failed", true);
    setError(error.message || "Gesture command failed.");
  }
}

async function processGestureFrame() {
  if (!gestureRunning || !gestureLandmarker || !gestureClassifierSession || gestureVideo.readyState < 2) {
    if (gestureRunning) {
      gestureAnimationFrame = window.requestAnimationFrame(processGestureFrame);
    }
    return;
  }

  if (gestureVideo.currentTime === gestureLastVideoTime) {
    gestureAnimationFrame = window.requestAnimationFrame(processGestureFrame);
    return;
  }
  gestureLastVideoTime = gestureVideo.currentTime;

  const inputWidth = gestureVideo.videoWidth || gestureCanvas.width;
  const inputHeight = gestureVideo.videoHeight || gestureCanvas.height;
  if (gestureInputCanvas.width !== inputWidth || gestureInputCanvas.height !== inputHeight) {
    gestureInputCanvas.width = inputWidth;
    gestureInputCanvas.height = inputHeight;
  }
  gestureInputContext.save();
  gestureInputContext.clearRect(0, 0, inputWidth, inputHeight);
  gestureInputContext.translate(inputWidth, 0);
  gestureInputContext.scale(-1, 1);
  gestureInputContext.drawImage(gestureVideo, 0, 0, inputWidth, inputHeight);
  gestureInputContext.restore();

  const result = gestureLandmarker.detectForVideo(gestureInputCanvas, performance.now());
  const primaryLandmarks = result?.landmarks?.[0] || null;
  const hasHand = Boolean(primaryLandmarks?.length);
  const insideRoi = hasHand && isGestureInsideRoi(primaryLandmarks);
  drawGestureFrame(result, hasHand, insideRoi);
  updateGestureRoiLabel(hasHand, insideRoi);

  let label = "none";
  let confidence = 0.0;
  if (hasHand && insideRoi) {
    const classification = await classifyGestureLandmarks(primaryLandmarks);
    label = classification.label;
    confidence = classification.confidence;
  }
  if (hasHand && !insideRoi) {
    label = "outside_roi";
    confidence = 0.0;
  }
  updateGestureTracking(label, confidence);
  const behavior = getGestureBehavior();

  if (behavior === "teleop") {
    if (isGestureMoveLabel(label)) {
      updateGestureTeleopState(computeGestureTeleopStateFromLabel(label));
      maybeSendGestureTeleop();
      setGestureBadgeLabel(`Gesture teleop ${label}`);
      setGestureModeLabel("teleop");
    } else if (label === "stop" || label === "none" || label === "unknown" || label === "outside_roi") {
      stopGestureTeleop(label === "stop" ? "teleop stop" : "teleop hold");
      setGestureBadgeLabel(label === "outside_roi" ? "Move hand into ROI box" : label === "stop" ? "Gesture teleop stop" : "Gesture teleop waiting");
    } else if (label === "grasp" || label === "gasp" || label === "release") {
      // Arm gestures remain available while the base is under teleop control.
      stopGestureTeleop("arm gesture");
      await maybeDispatchGesture(label, confidence);
    } else {
      stopGestureTeleop("teleop hold");
      setGestureBadgeLabel(`Ignored ${label} in teleop mode`);
    }
  } else if (isGestureCommandLabel(label)) {
    await maybeDispatchGesture(label, confidence);
  } else if (isGestureMoveLabel(label)) {
    setGestureModeLabel("command hold");
    setGestureBadgeLabel(`Ignored ${label} in command mode`);
  } else if (label === "outside_roi") {
    setGestureModeLabel("roi");
    setGestureBadgeLabel("Move hand into ROI box", true);
  } else if (Date.now() >= gestureCooldownUntil) {
    setGestureModeLabel("active");
  }

  gestureAnimationFrame = window.requestAnimationFrame(processGestureFrame);
}

async function initGestureRecognizer() {
  if (gestureLandmarker && gestureClassifierSession) {
    return;
  }

  const visionBundle = await import("https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision/vision_bundle.mjs");
  const vision = await visionBundle.FilesetResolver.forVisionTasks(GESTURE_WASM_ROOT);
  gestureLandmarker = await visionBundle.HandLandmarker.createFromOptions(vision, {
    baseOptions: { modelAssetPath: GESTURE_HAND_MODEL_URL },
    numHands: 1,
    minHandDetectionConfidence: 0.5,
    minHandPresenceConfidence: 0.5,
    minTrackingConfidence: 0.5,
    runningMode: "VIDEO",
  });
  drawingUtils = new visionBundle.DrawingUtils(gestureContext);
  gestureVisionModule = visionBundle;

  if (!gestureClassifierSession) {
    const manifestResponse = await fetch(GESTURE_MODEL_MANIFEST_URL, { cache: "no-store" });
    if (!manifestResponse.ok) {
      throw new Error("Unable to load gesture model manifest.");
    }
    const manifest = await manifestResponse.json();
    gestureClassifierLabels = Array.isArray(manifest.labels) ? manifest.labels : manifest.output?.class_order || [];
    gestureClassifierInputName = manifest.input?.name || "images";
    gestureClassifierOutputName = manifest.output?.name || "output0";
    if (!gestureClassifierLabels.length) {
      throw new Error("Gesture model labels are missing.");
    }

    gestureOnnxRuntime = await import(GESTURE_ONNX_RUNTIME_URL);
    gestureOnnxRuntime.env.wasm.wasmPaths = GESTURE_ONNX_WASM_ROOT;
    gestureClassifierSession = await gestureOnnxRuntime.InferenceSession.create(manifest.model_url, {
      executionProviders: ["wasm"],
      graphOptimizationLevel: "all",
    });
  }
}

async function startGestureCamera() {
  if (!navigator.mediaDevices?.getUserMedia) {
    throw new Error("Browser does not support webcam access.");
  }
  await initGestureRecognizer();
  gestureCameraStream = await navigator.mediaDevices.getUserMedia({
    video: {
      width: { ideal: 640 },
      height: { ideal: 480 },
      facingMode: "user",
    },
    audio: false,
  });
  gestureVideo.srcObject = gestureCameraStream;
  await gestureVideo.play();
  gestureRunning = true;
  gestureLastLabel = "none";
  gestureStableFrames = 0;
  gestureCooldownUntil = 0;
  gestureLastTeleopSentAt = 0;
  setGestureBadgeLabel("Gesture active");
  setGestureModeLabel(getGestureBehavior() === "teleop" ? "teleop" : "active");
  gestureAnimationFrame = window.requestAnimationFrame(processGestureFrame);
}

function stopGestureCamera() {
  gestureRunning = false;
  if (gestureAnimationFrame !== null) {
    window.cancelAnimationFrame(gestureAnimationFrame);
    gestureAnimationFrame = null;
  }
  if (gestureCameraStream) {
    for (const track of gestureCameraStream.getTracks()) {
      track.stop();
    }
    gestureCameraStream = null;
  }
  stopGestureTeleop("idle");
  gestureVideo.pause();
  gestureVideo.srcObject = null;
  gestureContext.clearRect(0, 0, gestureCanvas.width, gestureCanvas.height);
  gestureDetected.textContent = "Detected: none";
  gestureStable.textContent = "Stable: 0";
  gestureConfidence.textContent = "Confidence: 0.00";
  gestureRoi.textContent = "ROI: waiting";
  gestureRoi.classList.remove("warn");
  setGestureBadgeLabel("Gesture idle");
  setGestureModeLabel("idle");
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const text = textInput.value.trim();
  if (!text) {
    setError("Please enter a command.");
    return;
  }
  await submitCommand(text);
});

for (const button of tabButtons) {
  button.addEventListener("click", () => {
    activateTab(button.dataset.tabTarget || "command");
  });
}

stopButton.addEventListener("click", async () => {
  await submitCommand("Dung lai ngay");
});

armStowButton.addEventListener("click", () => submitArmCommand("Thu tay ve", "Stow"));
armReadyButton.addEventListener("click", () => submitArmCommand("Dua tay ra san sang", "Ready"));
armHoldButton.addEventListener("click", () => submitArmCommand("Dung canh tay", "Hold"));
armOpenButton.addEventListener("click", () => {
  setArmJointValues({ hand: 0.0 });
  submitArmCommand("Mo kep", "Open Gripper");
});
armCloseButton.addEventListener("click", () => {
  setArmJointValues({ hand: 0.72 });
  submitArmCommand("Dong kep", "Close Gripper");
});
for (const name of armJointNames) {
  armJointInputs[name].addEventListener("input", () => {
    armJointOutputs[name].value = Number(armJointInputs[name].value).toFixed(2);
    armJointBadge.textContent = "Modified";
  });
}
armJointStowButton.addEventListener("click", () => {
  setArmJointValues({ waist: 0.0, shoulder: -1.20, elbow: 1.70, wrist: 0.45, hand: 0.0 });
  armJointBadge.textContent = "Stow loaded";
  armJointStatus.textContent = "Da nap pose Stow vao slider. Bam Send Joint Goal de gui.";
});
armJointSaveButton.addEventListener("click", saveCurrentArmPose);
armJointRestoreButton.addEventListener("click", restoreSavedArmPose);
armJointReturnStowButton.addEventListener("click", () => {
  setArmJointValues({ waist: 0.0, shoulder: -1.20, elbow: 1.70, wrist: 0.45, hand: 0.0 });
  sendArmJointGoal();
});
armJointSendButton.addEventListener("click", sendArmJointGoal);

saveMapButton.addEventListener("click", async () => {
  await saveCurrentMap();
});

setInitialPoseButton.addEventListener("click", () => {
  setError("");
  const nextMode = navigationMode === "initial" ? null : "initial";
  setNavigationMode(nextMode);
  setNavigationStatus(
    nextMode === "initial"
      ? "Click-keo tren map de dat initial pose va huong robot."
      : "Da huy che do dat initial pose.",
  );
});

goToPoseButton.addEventListener("click", () => {
  setError("");
  const nextMode = navigationMode === "goal" ? null : "goal";
  setNavigationMode(nextMode);
  setNavigationStatus(
    nextMode === "goal"
      ? "Click-keo tren map de dat goal pose va huong di chuyen."
      : "Da huy che do dat goal pose.",
  );
});

returnHomeButton.addEventListener("click", async () => {
  await submitReturnHome();
});

refreshCameraTopicsButton.addEventListener("click", async () => {
  await refreshCameraTopics();
});

for (const slot of Object.keys(cameraSlots)) {
  cameraSlots[slot].apply.addEventListener("click", async () => {
    await applyCameraTopic(slot);
  });
  cameraSlots[slot].input.addEventListener("change", async () => {
    await applyCameraTopic(slot);
  });
  cameraSlots[slot].external?.addEventListener("click", () => {
    const externalUrl = cameraExternalPlayerUrls[slot];
    if (!externalUrl) {
      setError("External low-latency player URL is not configured.");
      return;
    }
    window.open(externalUrl, "_blank", "noopener,noreferrer");
  });
  cameraSlots[slot].frame?.parentElement?.addEventListener("click", () => {
    resumeCameraPreview();
  });
}

function ensureRecognition() {
  if (!SpeechRecognition) {
    setError("This browser does not support speech recognition.");
    return null;
  }

  if (recognition) {
    return recognition;
  }

  recognition = new SpeechRecognition();
  recognition.lang = "vi-VN";
  recognition.interimResults = false;
  recognition.continuous = false;
  recognition.maxAlternatives = 1;

  recognition.onstart = () => {
    isListening = true;
    voiceButton.textContent = "Listening...";
    setVoiceMessage("Listening for a Vietnamese command.");
    setError("");
  };

  recognition.onend = () => {
    isListening = false;
    voiceButton.textContent = "Voice Command";
  };

  recognition.onerror = (event) => {
    setVoiceMessage("");
    setError(`Speech recognition error: ${event.error}`);
  };

  recognition.onresult = async (event) => {
    const transcript = event.results?.[0]?.[0]?.transcript?.trim();
    if (!transcript) {
      setVoiceMessage("");
      setError("No transcript was detected.");
      return;
    }

    textInput.value = transcript;
    setVoiceMessage(`Transcript: ${transcript}`);
    await submitCommand(transcript);
  };

  return recognition;
}

voiceButton.addEventListener("click", () => {
  const stt = ensureRecognition();
  if (!stt) {
    return;
  }

  if (isListening) {
    stt.stop();
    return;
  }

  try {
    stt.start();
  } catch {
    setError("Unable to start speech recognition.");
  }
});

function handleTeleopKeyChange(key, isPressed) {
  if (activeTabName !== "teleop") {
    return false;
  }
  const normalized = key.toLowerCase();
  const allowed = ["w", "a", "s", "d", "arrowup", "arrowdown", "arrowleft", "arrowright"];
  if (!allowed.includes(normalized)) {
    return false;
  }

  const wasActive =
    Math.abs(keyboardTeleopState.linear_x) > 0.0 ||
    Math.abs(keyboardTeleopState.angular_z) > 0.0;
  const wasPressed = pressedKeys.has(normalized);
  if (isPressed === wasPressed) {
    return true;
  }

  if (isPressed) {
    pressedKeys.add(normalized);
  } else {
    pressedKeys.delete(normalized);
  }

  computeTeleopState();
  if (hasActiveKeyboardTeleop() || wasActive) {
    sendTeleopState({
      ...keyboardTeleopState,
      source: "keyboard",
    });
  }
  return true;
}

window.addEventListener("keydown", (event) => {
  if (activeTabName !== "teleop" || isTypingTarget(event.target)) {
    return;
  }

  if (event.key === " ") {
    resetTeleopState();
    event.preventDefault();
    return;
  }

  if (handleTeleopKeyChange(event.key, true)) {
    event.preventDefault();
  }
});

window.addEventListener("keyup", (event) => {
  if (activeTabName !== "teleop" || isTypingTarget(event.target)) {
    return;
  }
  if (handleTeleopKeyChange(event.key, false)) {
    event.preventDefault();
  }
});

window.addEventListener("blur", () => {
  resetTeleopState();
});

mapCanvas.addEventListener("pointerdown", (event) => {
  if (!navigationMode || !latestMapSnapshot?.available) {
    return;
  }
  const point = getCanvasPoint(event);
  const pose = canvasToWorld(point.x, point.y);
  if (!pose) {
    return;
  }
  mapPointerInteraction = {
    startPose: {
      ...pose,
      yaw: 0.0,
    },
    previewPose: {
      ...pose,
      yaw: 0.0,
    },
  };
  setNavigationStatus(
    navigationMode === "initial"
      ? "Dang preview initial pose, tha chuot de gui."
      : "Dang preview goal pose, tha chuot de gui.",
  );
  mapCanvas.setPointerCapture(event.pointerId);
  renderMap(latestMapSnapshot);
});

mapCanvas.addEventListener("pointermove", (event) => {
  if (!mapPointerInteraction) {
    return;
  }
  updatePreviewPose(getCanvasPoint(event));
});

mapCanvas.addEventListener("pointerup", async (event) => {
  if (!mapPointerInteraction) {
    return;
  }
  updatePreviewPose(getCanvasPoint(event));
  mapCanvas.releasePointerCapture(event.pointerId);
  await completeMapPoseSelection();
});

mapCanvas.addEventListener("pointercancel", () => {
  mapPointerInteraction = null;
  if (latestMapSnapshot?.available) {
    renderMap(latestMapSnapshot);
  }
});

gestureToggleButton.addEventListener("click", async () => {
  setError("");
  if (gestureRunning) {
    stopGestureCamera();
    gestureToggleButton.textContent = "Start Camera";
    return;
  }

  gestureToggleButton.disabled = true;
  try {
    await startGestureCamera();
    gestureToggleButton.textContent = "Stop Camera";
  } catch (error) {
    stopGestureCamera();
    setGestureBadgeLabel("Gesture unavailable", true);
    setError(error.message || "Unable to start gesture recognition.");
  } finally {
    gestureToggleButton.disabled = false;
  }
});

gestureBehaviorSelect.addEventListener("change", () => {
  if (getGestureBehavior() === "teleop") {
    setGestureBadgeLabel("Gesture teleop armed");
    setGestureModeLabel(gestureRunning ? "teleop" : "idle");
  } else {
    stopGestureTeleop("command");
    setGestureBadgeLabel(gestureRunning ? "Gesture command active" : "Gesture idle");
    setGestureModeLabel(gestureRunning ? "active" : "idle");
  }
});

function bindTeleopPointer(button, key) {
  const press = (event) => {
    if (event) {
      event.preventDefault();
    }
    teleopPanel?.focus();
    handleTeleopKeyChange(key, true);
  };
  const release = (event) => {
    if (event) {
      event.preventDefault();
    }
    handleTeleopKeyChange(key, false);
  };

  button.addEventListener("pointerdown", press);
  button.addEventListener("pointerup", release);
  button.addEventListener("pointercancel", release);
  button.addEventListener("pointerleave", release);
  button.addEventListener("mousedown", () => handleTeleopKeyChange(key, true));
  button.addEventListener("mouseup", () => handleTeleopKeyChange(key, false));
  button.addEventListener("mouseleave", () => handleTeleopKeyChange(key, false));
  button.addEventListener(
    "touchstart",
    (event) => {
      event.preventDefault();
      handleTeleopKeyChange(key, true);
    },
    { passive: false },
  );
  button.addEventListener("touchend", (event) => {
    event.preventDefault();
    handleTeleopKeyChange(key, false);
  });
  button.addEventListener("touchcancel", () => handleTeleopKeyChange(key, false));
}

bindTeleopPointer(teleopButtons.forward, "w");
bindTeleopPointer(teleopButtons.backward, "s");
bindTeleopPointer(teleopButtons.left, "a");
bindTeleopPointer(teleopButtons.right, "d");
teleopButtons.stop.addEventListener("click", () => {
  teleopPanel?.focus();
  resetTeleopState();
});
updateTeleopStateLabel();

followStartButton.addEventListener("click", () => {
  startFollow();
});
followStopButton.addEventListener("click", () => {
  stopFollow();
});
runtimeButtons.forEach((button) => {
  button.addEventListener("click", () => {
    sendRuntimeAction(button.dataset.runtimeFeature, button.dataset.runtimeAction);
  });
});

composeControlTabs();
saveMapButton.disabled = true;
activateTab("command");
activateTab("follow");
setNavigationMode(null);
setNavigationStatus("Chua co lenh dieu huong tu map.");
gestureDetected.textContent = "Detected: none";
gestureStable.textContent = "Stable: 0";
gestureConfidence.textContent = "Confidence: 0.00";
gestureRoi.textContent = "ROI: waiting";
setGestureBadgeLabel("Gesture idle");
setGestureModeLabel("idle");
setControlModeBadge(null);
refreshHealth();
fetchLatestStatus();
fetchControlMode();
fetchLatestMap();
fetchNavigationState();
fetchFollowState();
fetchRuntimeStatus();
refreshCameraTopics();
connectMapWebSocket();
for (const slot of Object.keys(cameraSlots)) {
  fetchLatestCamera(slot);
}
connectTeleopWebSocket();
schedulePoll(fetchLatestStatus, POLL_INTERVALS.status, {
  shouldRun: () => activeTabName === "command" || activeTabName === "teleop",
});
schedulePoll(fetchControlMode, POLL_INTERVALS.controlMode, {
  shouldRun: () => activeTabName === "teleop" || activeTabName === "gesture",
});
schedulePoll(fetchNavigationState, POLL_INTERVALS.navigation, {
  shouldRun: () => activeOperationsTabName === "perception" || activeTabName === "command",
});
schedulePoll(fetchFollowState, POLL_INTERVALS.follow, {
  shouldRun: () => ["follow", "perception"].includes(activeOperationsTabName) || activeTabName === "command",
});
schedulePoll(fetchRuntimeStatus, POLL_INTERVALS.health, {
  shouldRun: () => ["runtime", "follow", "perception"].includes(activeOperationsTabName) || activeTabName === "command",
});
schedulePoll(fetchLatestMap, POLL_INTERVALS.map, {
  shouldRun: () => activeOperationsTabName === "perception",
});
schedulePoll(() => {
  for (const slot of Object.keys(cameraSlots)) {
    fetchLatestCamera(slot);
  }
}, POLL_INTERVALS.camera, {
  shouldRun: () => shouldStreamCameraPreview(),
});
schedulePoll(fetchGestureRuntimeStatus, POLL_INTERVALS.gestureRuntime, {
  shouldRun: () => shouldStreamCameraPreview(),
});
schedulePoll(refreshHealth, POLL_INTERVALS.health);

document.addEventListener("visibilitychange", () => {
  if (!isPageVisible()) {
    resetTeleopState();
    disconnectMapWebSocket();
    clearCameraPreviewReleaseTimer();
    disconnectCameraPreviews();
  } else {
    refreshHealth();
    fetchControlMode();
    if (activeOperationsTabName === "perception") {
      connectMapWebSocket();
      fetchLatestMap();
    }
    if (shouldStreamCameraPreview()) {
      resumeCameraPreview();
    }
  }
});

window.addEventListener("beforeunload", () => {
  clearPollTimers();
  clearCameraPreviewReleaseTimer();
  resetTeleopState();
  disconnectMapWebSocket();
  disconnectCameraPreviews();
});
